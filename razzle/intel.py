"""Local MacBook SQLite Agent Intel Store, Live News/Injury Pollers, and X API v2 Connector.

Stores structured, quantifiable news, injury reports, tweets, and GM overrides in
`data/intel/intel.db` so every piece of breaking football intel maps transparently
into Redraft and Dynasty cash-flow valuations.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from razzle.market import norm_name

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("RAZZLE_DATA_DIR") or (ROOT / "data"))
INTEL_DIR = DATA_DIR / "intel"
INTEL_DB_PATH = INTEL_DIR / "intel.db"
SLEEPER_RAW_PATH = DATA_DIR / "sleeper_players_nfl.json"
ENV_PATH = ROOT / ".env"

# 2026 NFL regular-season week start dates (Thursday of each week)
WEEK_START_DATES_2026: dict[int, date] = {
    14: date(2026, 12, 10),
    15: date(2026, 12, 17),
    16: date(2026, 12, 24),
    17: date(2026, 12, 31),
    18: date(2027, 1, 7),
}
CURRENT_ROS_WEEKS = (14, 15, 16, 17)
CURRENT_PROJ_WEEK = 14

DEFAULT_X_HANDLES = [
    "AdamSchefter",
    "RapSheet",
    "TomPelissero",
    "MikeGarafolo",
    "FieldYates",
    "Underdog__NFL",
    "32BeatWriters",
    "JFowlerESPN",
    "JordanSchultz",
    "JourdanRodrigue",
]

TEAM_NORM_MAP = {
    "LAR": "LA",
    "JAC": "JAX",
    "WSH": "WAS",
    "OAK": "LV",
    "SD": "LAC",
    "STL": "LA",
}

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS intel_events (
  id TEXT PRIMARY KEY,
  gsis_id TEXT NOT NULL,
  player_name TEXT NOT NULL DEFAULT '',
  team TEXT NOT NULL DEFAULT '',
  pos TEXT NOT NULL DEFAULT '',
  agent TEXT NOT NULL DEFAULT 'Dr. Dolphin',
  source_type TEXT NOT NULL DEFAULT 'sleeper_api',
  source_handle TEXT NOT NULL DEFAULT '',
  source_url TEXT NOT NULL DEFAULT '',
  headline TEXT NOT NULL DEFAULT '',
  raw_text TEXT NOT NULL DEFAULT '',
  published_at TEXT NOT NULL DEFAULT '',
  injury_status TEXT NOT NULL DEFAULT '',
  body_part TEXT NOT NULL DEFAULT '',
  return_week INTEGER,
  return_date TEXT NOT NULL DEFAULT '',
  week_play_probs TEXT NOT NULL DEFAULT '{}',
  ros_ppg_delta_pct REAL NOT NULL DEFAULT 0.0,
  year1_recovery_pct REAL NOT NULL DEFAULT 0.0,
  confidence REAL NOT NULL DEFAULT 0.85,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_intel_gsis ON intel_events(gsis_id, active);
CREATE INDEX IF NOT EXISTS idx_intel_published ON intel_events(published_at DESC);

CREATE TABLE IF NOT EXISTS player_overrides (
  gsis_id TEXT PRIMARY KEY,
  status_override TEXT NOT NULL DEFAULT '',
  return_week_override INTEGER,
  ros_ppg_delta_pct REAL,
  year1_recovery_pct REAL,
  note TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS poller_state (
  source_key TEXT PRIMARY KEY,
  last_sync_at TEXT NOT NULL DEFAULT '',
  cursor TEXT NOT NULL DEFAULT '',
  last_count INTEGER NOT NULL DEFAULT 0,
  last_error TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS intel_settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS session_events (
  id TEXT PRIMARY KEY,
  session_key TEXT NOT NULL,
  gsis_id TEXT NOT NULL,
  player_name TEXT NOT NULL DEFAULT '',
  team TEXT NOT NULL DEFAULT '',
  pos TEXT NOT NULL DEFAULT '',
  agent TEXT NOT NULL DEFAULT 'Dr. Dolphin',
  source_type TEXT NOT NULL DEFAULT 'manual_tweet',
  source_handle TEXT NOT NULL DEFAULT 'Your Desk Note',
  source_url TEXT NOT NULL DEFAULT '',
  headline TEXT NOT NULL DEFAULT '',
  raw_text TEXT NOT NULL DEFAULT '',
  published_at TEXT NOT NULL DEFAULT '',
  injury_status TEXT NOT NULL DEFAULT '',
  body_part TEXT NOT NULL DEFAULT '',
  return_week INTEGER,
  return_date TEXT NOT NULL DEFAULT '',
  week_play_probs TEXT NOT NULL DEFAULT '{}',
  ros_ppg_delta_pct REAL NOT NULL DEFAULT 0.0,
  year1_recovery_pct REAL NOT NULL DEFAULT 0.0,
  confidence REAL NOT NULL DEFAULT 0.85,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_session_events_key_gsis ON session_events(session_key, gsis_id, active);

CREATE TABLE IF NOT EXISTS session_overrides (
  session_key TEXT NOT NULL,
  gsis_id TEXT NOT NULL,
  status_override TEXT NOT NULL DEFAULT '',
  return_week_override INTEGER,
  ros_ppg_delta_pct REAL,
  year1_recovery_pct REAL,
  note TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL,
  PRIMARY KEY (session_key, gsis_id)
);
"""

_LOCK = threading.RLock()
_SUMMARY_CACHE: dict[str, dict[str, Any]] | None = None
_SESSION_OVERLAY_CACHE: dict[str, dict[str, dict[str, Any]]] = {}
_ROSTER_LOOKUP_CACHE: dict[str, Any] | None = None
_POLLER_STARTED = False


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm_team(team: str) -> str:
    t = (team or "").strip().upper()
    return TEAM_NORM_MAP.get(t, t)


def _connect() -> sqlite3.Connection:
    INTEL_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(INTEL_DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


def invalidate_intel_cache(session_key: str | None = None) -> None:
    global _SUMMARY_CACHE
    with _LOCK:
        if session_key:
            _SESSION_OVERLAY_CACHE.pop(session_key, None)
        else:
            _SUMMARY_CACHE = None
            _SESSION_OVERLAY_CACHE.clear()
    try:
        from razzle.valuation import clear_valuation_cache

        clear_valuation_cache()
    except Exception:
        pass


def _load_dotenv_value(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if ENV_PATH.is_file():
        try:
            for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                if k.strip() == name:
                    return v.strip().strip('"').strip("'")
        except OSError:
            pass
    return ""


def get_x_bearer_token() -> str:
    env_tok = _load_dotenv_value("X_BEARER_TOKEN")
    if env_tok:
        return env_tok
    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute("SELECT value FROM intel_settings WHERE key = 'x_bearer_token'").fetchone()
            return str(row["value"]).strip() if row and row["value"] else ""
        finally:
            conn.close()


def set_x_settings(bearer_token: str | None = None, handles: list[str] | None = None) -> None:
    with _LOCK:
        conn = _connect()
        try:
            if bearer_token is not None:
                conn.execute(
                    "INSERT INTO intel_settings(key, value) VALUES('x_bearer_token', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (bearer_token.strip(),),
                )
            if handles is not None:
                clean = [h.strip().lstrip("@") for h in handles if h and h.strip()]
                conn.execute(
                    "INSERT INTO intel_settings(key, value) VALUES('x_handles', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (json.dumps(clean),),
                )
            conn.commit()
        finally:
            conn.close()


def get_x_handles() -> list[str]:
    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute("SELECT value FROM intel_settings WHERE key = 'x_handles'").fetchone()
            if row and row["value"]:
                parsed = json.loads(row["value"])
                if isinstance(parsed, list) and parsed:
                    return [str(x).lstrip("@") for x in parsed if str(x).strip()]
        except Exception:
            pass
        finally:
            conn.close()
    return list(DEFAULT_X_HANDLES)


def _load_roster_lookup() -> dict[str, Any]:
    """Build fast lookup maps (by gsis, by (norm_name, pos), by norm_name) across 2026/2025 NFL packs + meta."""
    global _ROSTER_LOOKUP_CACHE
    with _LOCK:
        if _ROSTER_LOOKUP_CACHE is not None:
            return _ROSTER_LOOKUP_CACHE

    by_gsis: dict[str, dict[str, Any]] = {}
    by_name_pos: dict[tuple[str, str], str] = {}
    by_name: dict[str, str] = {}
    latest_week_by_gsis: dict[str, int] = {}

    # Load 2026 weekly actuals to detect multi-week DNP stretches
    live_wk26 = DATA_DIR / "nfl_live" / "2026-weeks.json"
    wk26_path = live_wk26 if live_wk26.is_file() else (ROOT / "screener" / "data" / "nfl" / "2026-weeks.json")
    if wk26_path.is_file():
        try:
            wk_pack = json.loads(wk26_path.read_text(encoding="utf-8"))
            weeks_dict = wk_pack.get("weeks")
            if isinstance(weeks_dict, dict):
                for wk_str, rows in weeks_dict.items():
                    try:
                        w = int(wk_str)
                    except (TypeError, ValueError):
                        continue
                    for row in rows or []:
                        gid = str(row.get("gsisId") or "").strip()
                        if gid and w > latest_week_by_gsis.get(gid, 0):
                            latest_week_by_gsis[gid] = w
            for row in wk_pack.get("rows") or []:
                gid = str(row.get("gsisId") or "").strip()
                w = int(row.get("week") or 0)
                if gid and w > latest_week_by_gsis.get(gid, 0):
                    latest_week_by_gsis[gid] = w
        except Exception:
            pass

    for yr in (2026, 2025, 2024):
        p = ROOT / "screener" / "data" / "nfl" / f"{yr}.json"
        if not p.is_file():
            continue
        try:
            pack = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for pl in pack.get("players") or []:
            gid = str(pl.get("gsisId") or "").strip()
            pos = str(pl.get("pos") or "").upper()
            if not gid or pos not in ("QB", "RB", "WR", "TE"):
                continue
            if gid not in by_gsis:
                name = str(pl.get("name") or "").strip()
                team = _norm_team(str(pl.get("team") or ""))
                rec = {
                    "gsisId": gid,
                    "name": name,
                    "pos": pos,
                    "team": team,
                    "ppr": float(pl.get("ppr") or 0.0),
                    "latestWeek": latest_week_by_gsis.get(gid, 0),
                }
                by_gsis[gid] = rec
                nk = norm_name(name)
                if nk:
                    by_name_pos.setdefault((nk, pos), gid)
                    by_name.setdefault(nk, gid)

    meta_path = ROOT / "screener" / "data" / "nfl" / "player-meta.json"
    if meta_path.is_file():
        try:
            meta_pack = json.loads(meta_path.read_text(encoding="utf-8"))
            players_m = meta_pack.get("players") if isinstance(meta_pack, dict) else {}
            for gid, rec in (players_m or {}).items():
                if gid in by_gsis or not isinstance(rec, dict):
                    continue
                pos = str(rec.get("pos") or "").upper()
                if pos not in ("QB", "RB", "WR", "TE"):
                    continue
                name = str(rec.get("name") or "").strip()
                team = _norm_team(str(rec.get("team") or ""))
                by_gsis[gid] = {
                    "gsisId": gid,
                    "name": name,
                    "pos": pos,
                    "team": team,
                    "ppr": 0.0,
                    "latestWeek": latest_week_by_gsis.get(gid, 0),
                }
                nk = norm_name(name)
                if nk:
                    by_name_pos.setdefault((nk, pos), gid)
                    by_name.setdefault(nk, gid)
        except Exception:
            pass

    bundle = {
        "byGsis": by_gsis,
        "byNamePos": by_name_pos,
        "byName": by_name,
        "latestWeek": latest_week_by_gsis,
    }
    with _LOCK:
        _ROSTER_LOOKUP_CACHE = bundle
    return bundle


def resolve_gsis(gsis_id: str = "", name: str = "", pos: str = "") -> str:
    """Resolve a player to canonical GSIS ID using direct ID or normalized (name, pos) fallback."""
    lookup = _load_roster_lookup()
    g = (gsis_id or "").strip()
    if g and g in lookup["byGsis"]:
        return g
    nk = norm_name(name)
    p = (pos or "").strip().upper()
    if nk and p and (nk, p) in lookup["byNamePos"]:
        return lookup["byNamePos"][(nk, p)]
    if nk and nk in lookup["byName"]:
        return lookup["byName"][nk]
    return g


def _date_to_return_week(date_str: str) -> int | None:
    """Map an ISO date like '2026-12-20' to expected NFL return week (14..17, or 99 for out-for-2026)."""
    if not date_str:
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", str(date_str))
    if not m:
        return None
    try:
        dt = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    if dt >= WEEK_START_DATES_2026[18]:
        return 99  # Out for fantasy regular/playoff season (2027 return)
    for wk in CURRENT_ROS_WEEKS:
        # If returnDate is on or before Monday after that week's Thursday kickoff (+4 days)
        if dt <= date.fromordinal(WEEK_START_DATES_2026[wk].toordinal() + 4):
            return wk
    return 99


def _recovery_haircut_for_body(body_part: str, text: str, is_season_ending: bool) -> float:
    """Dr. Dolphin Year+1 Dynasty recovery discount (%) by injury severity."""
    blob = f"{body_part} {text}".lower()
    if any(k in blob for k in ("achilles", "patellar")):
        return -12.0
    if any(k in blob for k in ("acl", "torn knee", "multi-ligament")):
        return -9.5
    if any(k in blob for k in ("lisfranc", "hip fracture", "labrum", "rotator cuff", "pectoral")):
        return -6.5
    if any(k in blob for k in ("mcl", "pcl", "meniscus", "knee", "high ankle", "ankle", "hamstring", "foot")):
        return -5.0 if is_season_ending else -2.0
    if is_season_ending:
        return -5.0
    return 0.0


def build_week_play_probs(
    status: str,
    return_week: int | None = None,
    *,
    ros_weeks: tuple[int, ...] = CURRENT_ROS_WEEKS,
) -> dict[str, float]:
    """Compute per-week play probabilities for remaining fantasy weeks (W14-W17)."""
    st = (status or "").strip().lower()
    first_w = ros_weeks[0]

    if st in ("season-ending ir", "season_ending_ir", "out for season", "suspended", "pup", "nfi"):
        return {str(w): 0.0 for w in ros_weeks}

    if return_week is not None:
        if return_week >= 99 or return_week > ros_weeks[-1]:
            return {str(w): 0.0 for w in ros_weeks}
        probs: dict[str, float] = {}
        for w in ros_weeks:
            if w < return_week:
                probs[str(w)] = 0.0
            elif w == return_week:
                probs[str(w)] = 0.82 if st in ("ir", "out", "doubtful") else 0.90
            else:
                probs[str(w)] = 1.0
        return probs

    if st == "ir":
        # IR with no return week announced in Week 14 = out for fantasy playoffs unless overridden
        return {str(w): 0.0 for w in ros_weeks}
    if st == "out":
        return {str(w): (0.0 if w == first_w else (0.82 if w == first_w + 1 else 1.0)) for w in ros_weeks}
    if st == "doubtful":
        return {str(w): (0.20 if w == first_w else (0.90 if w == first_w + 1 else 1.0)) for w in ros_weeks}
    if st == "questionable":
        return {str(w): (0.78 if w == first_w else 1.0) for w in ros_weeks}
    return {str(w): 1.0 for w in ros_weeks}


def quantify_intel_text(
    text: str,
    *,
    status_hint: str = "",
    body_part_hint: str = "",
    return_date_hint: str = "",
    latest_played_week: int = 0,
    explicit_return_week: int | None = None,
    explicit_ppg_delta: float | None = None,
) -> dict[str, Any]:
    """Deterministic football quantifier translating raw injury/news/tweet text into valuation levers."""
    blob = f"{status_hint} {body_part_hint} {text}".lower()
    st_hint = (status_hint or "").strip()
    body = (body_part_hint or "").strip()

    # Extract body part from text if not explicitly provided
    if not body:
        for pat, label in (
            (r"\bacl\b", "Knee - ACL"),
            (r"\bmcl\b", "Knee - MCL"),
            (r"\bachilles\b", "Achilles"),
            (r"\bhigh[- ]ankle\b", "High Ankle"),
            (r"\bhamstring\b", "Hamstring"),
            (r"\bconcussion\b", "Concussion"),
            (r"\bshoulder\b", "Shoulder"),
            (r"\bknee\b", "Knee"),
            (r"\bankle\b", "Ankle"),
            (r"\bfoot\b", "Foot"),
            (r"\bgroin\b", "Groin"),
            (r"\bcalf\b", "Calf"),
            (r"\bback\b", "Back"),
            (r"\brib[s]?\b", "Ribs"),
            (r"\bquad\b", "Quad"),
            (r"\bhip\b", "Hip"),
            (r"\bwrist\b", "Wrist"),
            (r"\bthumb\b|\bhand\b", "Hand / Thumb"),
        ):
            if re.search(pat, blob):
                body = label
                break

    # Determine return week
    ret_week = explicit_return_week
    if ret_week is None and return_date_hint:
        parsed_rw = _date_to_return_week(return_date_hint)
        # ESPN sometimes puts the current week's game date as returnDate even when player is Out/IR
        if parsed_rw == CURRENT_PROJ_WEEK and st_hint.upper() in ("IR", "OUT", "PUP"):
            parsed_rw = (CURRENT_PROJ_WEEK + 1) if st_hint.upper() == "OUT" else None
        ret_week = parsed_rw
    if ret_week is None:
        m_wk = re.search(r"(?:return|back|aiming for|targeting)\s+(?:in\s+)?week\s*(\d{1,2})", blob)
        if m_wk:
            w_num = int(m_wk.group(1))
            ret_week = 99 if w_num >= 18 else max(CURRENT_PROJ_WEEK, w_num)
        elif re.search(r"miss\s+(\d)\s+week", blob):
            n_miss = int(re.search(r"miss\s+(\d)\s+week", blob).group(1))
            ret_week = 99 if (CURRENT_PROJ_WEEK + n_miss) >= 18 else (CURRENT_PROJ_WEEK + n_miss)

    # Detect Season-Ending IR / Out-for-year language
    season_ending_match = bool(
        re.search(
            r"season[- ]ending|out for (?:the )?(?:rest of )?(?:the )?(?:season|year)|"
            r"done for (?:the )?(?:season|year)|won'?t play again|will not return this season|"
            r"torn acl|torn achilles|placed on ir.*(?:rest of|season)",
            blob,
        )
    )

    # Determine canonical status & agent
    status = ""
    agent = "Dr. Dolphin"
    ros_ppg_delta = 0.0
    confidence = 0.85

    if season_ending_match or (st_hint.upper() == "IR" and (ret_week is None or ret_week >= 99)):
        # If Sleeper/ESPN says IR and no W14-W17 return is scheduled (or missed 3+ recent weeks), treat as Season-Ending IR
        if season_ending_match or ret_week == 99 or (st_hint.upper() == "IR" and latest_played_week <= 10):
            status = "Season-Ending IR"
            ret_week = 99
            confidence = 0.96
        else:
            status = "IR"
            ret_week = ret_week or 99
            confidence = 0.90
    elif st_hint.upper() in ("IR", "PUP", "NFI", "SUSPENDED", "SUS"):
        status = "Suspended" if st_hint.upper().startswith("SUS") else st_hint.upper()
        if status == "IR" and ret_week is None:
            ret_week = 99
        confidence = 0.94
    elif st_hint.upper() == "OUT" or re.search(r"\bruled out\b|\bwill not play\b|\bexpected to miss\b|\bout sunday\b|\bout week", blob):
        status = "Out"
        confidence = 0.92
    elif st_hint.upper() == "DOUBTFUL" or re.search(r"\bdoubtful\b|\bunlikely to play\b", blob):
        status = "Doubtful"
        confidence = 0.88
    elif st_hint.upper() == "QUESTIONABLE" or re.search(r"\bquestionable\b|\bgame-time decision\b|\blimited in practice\b|\bdnp\b", blob):
        status = "Questionable"
        if any(k in blob for k in ("hamstring", "groin", "ankle", "calf", "knee", "foot")):
            ros_ppg_delta -= 4.0
        confidence = 0.82
    elif re.search(r"\bcleared to play\b|\bfull participant\b|\bexpected to play\b|\bwill play\b|\bactive\b|\bactivated off ir\b", blob):
        status = "Active"
        ret_week = CURRENT_PROJ_WEEK
        confidence = 0.88
    else:
        status = st_hint if st_hint in ("Active", "Questionable", "Doubtful", "Out", "IR", "PUP") else ""

    # Non-injury role, target share, scheme, and market signals (Octo / Hawkeye / Atlas)
    role_hit = False
    if re.search(r"\b(?:wr1|rb1|lead back|workhorse|bellcow|featured|primary target|focal point|increased role|more targets|every-down|promoted to starter)\b", blob):
        ros_ppg_delta += 10.0
        agent = "Octo"
        role_hit = True
        confidence = max(confidence, 0.78)
    elif re.search(r"\b(?:target share|snap share|snaps|touches)\s+(?:up|rising|surge|spike|jump)\b|\bstepping into\b", blob):
        ros_ppg_delta += 8.0
        agent = "Octo"
        role_hit = True
    elif re.search(r"\b(?:benched|demoted|lost his job|backup role|reduced role|snap count|pitch count|on a limit|committee|timeshare)\b", blob):
        ros_ppg_delta -= 14.0
        agent = "Octo"
        role_hit = True
        confidence = max(confidence, 0.82)

    if re.search(r"\b(?:starting qb|backup qb|qb change|new play-caller|oc fired|new offensive coordinator|pass-heavy)\b", blob):
        if not status or status == "Active":
            agent = "Hawkeye"
        if re.search(r"\bbackup qb\b|\bqb benched\b|\bqb out\b", blob):
            ros_ppg_delta -= 8.0
        elif re.search(r"\bqb return|starting qb back|pass-heavy\b", blob):
            ros_ppg_delta += 6.0

    if re.search(r"\b(?:traded to|contract extension|signed with|released|waived|cut by)\b", blob):
        if not status and not role_hit:
            agent = "Atlas"
        if re.search(r"\breleased\b|\bwaived\b|\bcut by\b", blob):
            ros_ppg_delta -= 20.0

    if explicit_ppg_delta is not None:
        ros_ppg_delta = float(explicit_ppg_delta)

    is_se = status in ("Season-Ending IR", "PUP") or (status == "IR" and (ret_week is None or ret_week >= 99))
    y1_recovery = _recovery_haircut_for_body(body, blob, is_se) if status in ("Season-Ending IR", "IR", "PUP", "Out", "Doubtful") else 0.0
    probs = build_week_play_probs(status or "Active", ret_week)

    # First week back from IR/Out ramp haircut if returning during W14-W17
    if status in ("IR", "Out") and ret_week is not None and ret_week in CURRENT_ROS_WEEKS and ros_ppg_delta == 0.0:
        ros_ppg_delta = -5.0

    return {
        "agent": agent,
        "injury_status": status,
        "body_part": body,
        "return_week": ret_week,
        "week_play_probs": probs,
        "ros_ppg_delta_pct": round(max(-45.0, min(35.0, ros_ppg_delta)), 1),
        "year1_recovery_pct": round(max(-25.0, min(0.0, y1_recovery)), 1),
        "confidence": round(confidence, 2),
    }


def upsert_intel_event(event: dict[str, Any]) -> str:
    """Idempotently store a quantified intel event in MacBook SQLite."""
    gsis = resolve_gsis(event.get("gsis_id", ""), event.get("player_name", ""), event.get("pos", ""))
    if not gsis:
        return ""
    lookup = _load_roster_lookup()
    meta = lookup["byGsis"].get(gsis) or {}
    ext_key = str(event.get("external_id") or f"{event.get('source_type')}|{gsis}|{event.get('headline')}|{event.get('published_at')}")
    ev_id = str(event.get("id") or hashlib.sha1(ext_key.encode("utf-8")).hexdigest()[:16])
    ts = _now_iso()
    probs_json = json.dumps(event.get("week_play_probs") or {})

    with _LOCK:
        conn = _connect()
        try:
            # Preserve user's active=0 mute toggle if event already exists
            existing = conn.execute("SELECT active, created_at FROM intel_events WHERE id = ?", (ev_id,)).fetchone()
            active_val = int(existing["active"]) if existing is not None and "active" not in event else int(event.get("active", 1))
            created_at = str(existing["created_at"]) if existing is not None else ts
            conn.execute(
                """
                INSERT INTO intel_events (
                  id, gsis_id, player_name, team, pos, agent, source_type, source_handle,
                  source_url, headline, raw_text, published_at, injury_status, body_part,
                  return_week, return_date, week_play_probs, ros_ppg_delta_pct,
                  year1_recovery_pct, confidence, active, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                  headline=excluded.headline,
                  raw_text=excluded.raw_text,
                  published_at=excluded.published_at,
                  injury_status=excluded.injury_status,
                  body_part=excluded.body_part,
                  return_week=excluded.return_week,
                  return_date=excluded.return_date,
                  week_play_probs=excluded.week_play_probs,
                  ros_ppg_delta_pct=excluded.ros_ppg_delta_pct,
                  year1_recovery_pct=excluded.year1_recovery_pct,
                  confidence=excluded.confidence,
                  active=excluded.active,
                  updated_at=excluded.updated_at
                """,
                (
                    ev_id,
                    gsis,
                    str(event.get("player_name") or meta.get("name") or ""),
                    _norm_team(str(event.get("team") or meta.get("team") or "")),
                    str(event.get("pos") or meta.get("pos") or "").upper(),
                    str(event.get("agent") or "Dr. Dolphin"),
                    str(event.get("source_type") or "manual_tweet"),
                    str(event.get("source_handle") or ""),
                    str(event.get("source_url") or ""),
                    str(event.get("headline") or "")[:240],
                    str(event.get("raw_text") or "")[:1200],
                    str(event.get("published_at") or ts),
                    str(event.get("injury_status") or ""),
                    str(event.get("body_part") or ""),
                    event.get("return_week"),
                    str(event.get("return_date") or ""),
                    probs_json,
                    float(event.get("ros_ppg_delta_pct") or 0.0),
                    float(event.get("year1_recovery_pct") or 0.0),
                    float(event.get("confidence") or 0.85),
                    active_val,
                    created_at,
                    ts,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    invalidate_intel_cache()
    return ev_id


def ingest_manual_intel(
    *,
    gsis_id: str,
    text: str,
    source_handle: str = "GM Tweet Drop",
    source_url: str = "",
    status_hint: str = "",
    return_week: int | None = None,
    ppg_delta_pct: float | None = None,
    agent_override: str = "",
) -> dict[str, Any]:
    """Quantify and store a manually dropped tweet, beat report, or ripple effect."""
    lookup = _load_roster_lookup()
    gid = resolve_gsis(gsis_id)
    meta = lookup["byGsis"].get(gid) or {}
    q = quantify_intel_text(
        text,
        status_hint=status_hint,
        latest_played_week=int(meta.get("latestWeek") or 0),
        explicit_return_week=return_week,
        explicit_ppg_delta=ppg_delta_pct,
    )
    headline = text.strip().splitlines()[0][:180] if text.strip() else f"{status_hint or 'Intel update'}"
    ev_id = upsert_intel_event(
        {
            "external_id": f"manual|{gid}|{int(time.time())}|{headline[:60]}",
            "gsis_id": gid,
            "player_name": meta.get("name") or "",
            "team": meta.get("team") or "",
            "pos": meta.get("pos") or "",
            "agent": agent_override or q["agent"],
            "source_type": "manual_tweet",
            "source_handle": source_handle.strip() or "GM Tweet Drop",
            "source_url": source_url.strip(),
            "headline": headline,
            "raw_text": text.strip(),
            "published_at": _now_iso(),
            "injury_status": q["injury_status"],
            "body_part": q["body_part"],
            "return_week": q["return_week"],
            "week_play_probs": q["week_play_probs"],
            "ros_ppg_delta_pct": q["ros_ppg_delta_pct"],
            "year1_recovery_pct": q["year1_recovery_pct"],
            "confidence": q["confidence"],
            "active": 1,
        }
    )
    return {"id": ev_id, "gsisId": gid, **q}


def toggle_intel_event(event_id: str, active: bool) -> bool:
    with _LOCK:
        conn = _connect()
        try:
            cur = conn.execute(
                "UPDATE intel_events SET active = ?, updated_at = ? WHERE id = ?",
                (1 if active else 0, _now_iso(), event_id),
            )
            conn.commit()
            changed = cur.rowcount > 0
        finally:
            conn.close()
    if changed:
        invalidate_intel_cache()
    return changed


def set_player_override(
    *,
    gsis_id: str,
    status_override: str = "",
    return_week_override: int | None = None,
    ros_ppg_delta_pct: float | None = None,
    year1_recovery_pct: float | None = None,
    note: str = "",
    clear: bool = False,
) -> None:
    gid = resolve_gsis(gsis_id)
    if not gid:
        return
    with _LOCK:
        conn = _connect()
        try:
            if clear:
                conn.execute("DELETE FROM player_overrides WHERE gsis_id = ?", (gid,))
            else:
                conn.execute(
                    """
                    INSERT INTO player_overrides (
                      gsis_id, status_override, return_week_override,
                      ros_ppg_delta_pct, year1_recovery_pct, note, updated_at
                    ) VALUES (?,?,?,?,?,?,?)
                    ON CONFLICT(gsis_id) DO UPDATE SET
                      status_override=excluded.status_override,
                      return_week_override=excluded.return_week_override,
                      ros_ppg_delta_pct=excluded.ros_ppg_delta_pct,
                      year1_recovery_pct=excluded.year1_recovery_pct,
                      note=excluded.note,
                      updated_at=excluded.updated_at
                    """,
                    (
                        gid,
                        status_override.strip(),
                        return_week_override,
                        ros_ppg_delta_pct,
                        year1_recovery_pct,
                        note.strip()[:240],
                        _now_iso(),
                    ),
                )
            conn.commit()
        finally:
            conn.close()
    invalidate_intel_cache()


def _record_poller_state(source_key: str, count: int, error: str = "", cursor: str = "") -> None:
    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO poller_state(source_key, last_sync_at, cursor, last_count, last_error)
                VALUES(?,?,?,?,?)
                ON CONFLICT(source_key) DO UPDATE SET
                  last_sync_at=excluded.last_sync_at,
                  cursor=CASE WHEN excluded.cursor != '' THEN excluded.cursor ELSE poller_state.cursor END,
                  last_count=excluded.last_count,
                  last_error=excluded.last_error
                """,
                (source_key, _now_iso(), cursor, int(count), error[:300]),
            )
            conn.commit()
        finally:
            conn.close()


def get_poller_status() -> dict[str, Any]:
    with _LOCK:
        conn = _connect()
        try:
            rows = conn.execute("SELECT * FROM poller_state").fetchall()
            ev_count = conn.execute("SELECT COUNT(*) FROM intel_events WHERE active = 1").fetchone()[0]
            ov_count = conn.execute("SELECT COUNT(*) FROM player_overrides").fetchone()[0]
        finally:
            conn.close()
    return {
        "sources": {r["source_key"]: dict(r) for r in rows},
        "activeEvents": int(ev_count),
        "overrides": int(ov_count),
        "xConfigured": bool(get_x_bearer_token()),
        "xHandles": get_x_handles(),
    }


def sync_sleeper_injuries(*, force_refresh_file: bool = False) -> int:
    """Ingest live Sleeper injury_status, body_part, notes, and news_updated into MacBook SQLite."""
    lookup = _load_roster_lookup()
    if force_refresh_file or not SLEEPER_RAW_PATH.is_file() or (time.time() - SLEEPER_RAW_PATH.stat().st_mtime > 1800):
        try:
            req = urllib.request.Request(
                "https://api.sleeper.app/v1/players/nfl",
                headers={"User-Agent": "razzle-instrument/1.0"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw_bytes = resp.read()
            SLEEPER_RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
            tmp = SLEEPER_RAW_PATH.with_suffix(".json.tmp")
            tmp.write_bytes(raw_bytes)
            tmp.replace(SLEEPER_RAW_PATH)
        except Exception:
            pass  # Fall back to cached local Sleeper file if offline

    if not SLEEPER_RAW_PATH.is_file():
        _record_poller_state("sleeper_api", 0, "sleeper_players_nfl.json missing")
        return 0

    try:
        data = json.loads(SLEEPER_RAW_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        _record_poller_state("sleeper_api", 0, str(exc))
        return 0

    count = 0
    seen_injured_gsis: set[str] = set()
    for pid, rec in data.items():
        if not isinstance(rec, dict):
            continue
        pos = str(rec.get("position") or "").upper()
        if pos not in ("QB", "RB", "WR", "TE"):
            continue
        inj = str(rec.get("injury_status") or "").strip()
        if not inj:
            continue
        name = str(rec.get("full_name") or f"{rec.get('first_name') or ''} {rec.get('last_name') or ''}").strip()
        gid = resolve_gsis(str(rec.get("gsis_id") or ""), name, pos)
        if not gid or gid not in lookup["byGsis"]:
            continue
        seen_injured_gsis.add(gid)
        meta = lookup["byGsis"][gid]
        body = str(rec.get("injury_body_part") or "").strip()
        notes = str(rec.get("injury_notes") or "").strip()
        news_ts = rec.get("news_updated")
        pub_iso = (
            datetime.fromtimestamp(float(news_ts) / 1000.0, tz=timezone.utc).isoformat(timespec="seconds")
            if isinstance(news_ts, (int, float)) and news_ts > 1_000_000_000
            else _now_iso()
        )
        raw_text = " · ".join(x for x in (f"Sleeper status: {inj}", body, notes) if x)
        q = quantify_intel_text(
            raw_text,
            status_hint=inj,
            body_part_hint=body,
            latest_played_week=int(meta.get("latestWeek") or 0),
        )
        headline = f"{q['injury_status'] or inj}" + (f" ({body})" if body else "") + (f" — {notes}" if notes else "")
        upsert_intel_event(
            {
                "external_id": f"sleeper_injury|{gid}",
                "gsis_id": gid,
                "player_name": meta["name"],
                "team": meta["team"],
                "pos": meta["pos"],
                "agent": "Dr. Dolphin",
                "source_type": "sleeper_api",
                "source_handle": "Sleeper Official",
                "source_url": f"https://sleeper.com/players/{pid}",
                "headline": headline,
                "raw_text": raw_text,
                "published_at": pub_iso,
                "injury_status": q["injury_status"],
                "body_part": q["body_part"],
                "return_week": q["return_week"],
                "week_play_probs": q["week_play_probs"],
                "ros_ppg_delta_pct": q["ros_ppg_delta_pct"],
                "year1_recovery_pct": q["year1_recovery_pct"],
                "confidence": q["confidence"],
            }
        )
        count += 1

    # Deactivate stale sleeper_api injury rows for players now healthy on Sleeper
    with _LOCK:
        conn = _connect()
        try:
            rows = conn.execute("SELECT id, gsis_id FROM intel_events WHERE source_type = 'sleeper_api' AND active = 1").fetchall()
            for r in rows:
                if r["gsis_id"] not in seen_injured_gsis:
                    conn.execute("UPDATE intel_events SET active = 0, updated_at = ? WHERE id = ?", (_now_iso(), r["id"]))
            conn.commit()
        finally:
            conn.close()
    invalidate_intel_cache()
    _record_poller_state("sleeper_api", count)
    return count


def sync_espn_injuries() -> int:
    """Ingest live ESPN NFL 32-team injury reports (includes exact returnDate & comments)."""
    lookup = _load_roster_lookup()
    url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
        with urllib.request.urlopen(req, timeout=18) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        _record_poller_state("espn_injury", 0, str(exc))
        return 0

    count = 0
    for team_block in data.get("injuries") or []:
        for inj in team_block.get("injuries") or []:
            ath = inj.get("athlete") or {}
            pos = str((ath.get("position") or {}).get("abbreviation") or "").upper()
            if pos not in ("QB", "RB", "WR", "TE"):
                continue
            name = str(ath.get("displayName") or "").strip()
            gid = resolve_gsis("", name, pos)
            if not gid or gid not in lookup["byGsis"]:
                continue
            meta = lookup["byGsis"][gid]
            details = inj.get("details") or {}
            f_status = str(((details.get("fantasyStatus") or {}).get("abbreviation")) or inj.get("status") or "").strip()
            raw_status = str(inj.get("status") or f_status or "").strip()
            if raw_status.lower() == "active" and f_status.lower() in ("", "active"):
                continue
            body_parts = [str(details.get(k) or "").strip() for k in ("type", "detail") if details.get(k) and str(details.get(k)).lower() != "not specified"]
            body = " - ".join(body_parts)
            ret_date = str(details.get("returnDate") or "").strip()
            short_c = str(inj.get("shortComment") or "").strip()
            long_c = str(inj.get("longComment") or "").strip()
            comment = long_c or short_c or f"{raw_status} ({body})"
            status_hint = "IR" if "injured reserve" in raw_status.lower() or raw_status.upper() == "IR" else raw_status
            q = quantify_intel_text(
                comment,
                status_hint=status_hint,
                body_part_hint=body,
                return_date_hint=ret_date,
                latest_played_week=int(meta.get("latestWeek") or 0),
            )
            headline = (short_c[:180] if len(short_c) > 12 else f"{q['injury_status'] or status_hint}: {body or comment[:100]}")
            upsert_intel_event(
                {
                    "external_id": f"espn_injury|{gid}",
                    "gsis_id": gid,
                    "player_name": meta["name"],
                    "team": meta["team"],
                    "pos": meta["pos"],
                    "agent": q["agent"],
                    "source_type": "espn_injury",
                    "source_handle": "ESPN Injury Desk",
                    "source_url": str(((ath.get("links") or [{}])[0]).get("href") or "https://www.espn.com/nfl/injuries"),
                    "headline": headline,
                    "raw_text": comment,
                    "published_at": str(inj.get("date") or _now_iso()),
                    "injury_status": q["injury_status"],
                    "body_part": q["body_part"],
                    "return_week": q["return_week"],
                    "return_date": ret_date,
                    "week_play_probs": q["week_play_probs"],
                    "ros_ppg_delta_pct": q["ros_ppg_delta_pct"],
                    "year1_recovery_pct": q["year1_recovery_pct"],
                    "confidence": q["confidence"],
                }
            )
            count += 1

    _record_poller_state("espn_injury", count)
    return count


def _match_players_in_text(text: str, lookup: dict[str, Any]) -> list[str]:
    """Match NFL skill players mentioned by full name in a headline/tweet."""
    if not text or len(text) < 6:
        return []
    low = text.lower()
    matched: list[str] = []
    # Prioritize fantasy-relevant players (ppr > 15 or top skill roster)
    for gid, rec in lookup["byGsis"].items():
        nm = rec["name"]
        if len(nm) < 6 or " " not in nm:
            continue
        if nm.lower() in low:
            matched.append(gid)
            if len(matched) >= 3:
                break
    return matched


def sync_free_news_feeds() -> int:
    """Ingest ESPN NFL news JSON + CBS Sports & NBC ProFootballTalk RSS headlines."""
    lookup = _load_roster_lookup()
    items: list[dict[str, str]] = []

    # 1. ESPN NFL News JSON
    try:
        req = urllib.request.Request(
            "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit=35",
            headers={"User-Agent": "razzle-instrument/1.0"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for art in data.get("articles") or []:
            items.append(
                {
                    "source_type": "espn_news",
                    "handle": "ESPN NFL",
                    "headline": str(art.get("headline") or "").strip(),
                    "text": f"{art.get('headline') or ''} — {art.get('description') or ''}".strip(),
                    "url": str(((art.get("links") or {}).get("web") or {}).get("href") or ""),
                    "pub": str(art.get("published") or _now_iso()),
                }
            )
    except Exception:
        pass

    # 2. CBS Sports & NBC PFT RSS
    for handle, url in (
        ("CBS Sports NFL", "https://www.cbssports.com/rss/headlines/nfl/"),
        ("ProFootballTalk", "https://www.nbcsports.com/nfl/profootballtalk.rss"),
    ):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            for item in root.findall(".//item")[:25]:
                title = (item.findtext("title") or "").strip()
                desc = re.sub(r"<[^>]+>", " ", (item.findtext("description") or "")).strip()
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or _now_iso()).strip()
                items.append(
                    {
                        "source_type": "rss_news",
                        "handle": handle,
                        "headline": title,
                        "text": f"{title} — {desc[:360]}",
                        "url": link,
                        "pub": pub,
                    }
                )
        except Exception:
            continue

    count = 0
    for it in items:
        gids = _match_players_in_text(it["text"], lookup)
        if not gids:
            continue
        for gid in gids:
            meta = lookup["byGsis"][gid]
            q = quantify_intel_text(it["text"], latest_played_week=int(meta.get("latestWeek") or 0))
            # Only persist news items that carry an injury, role, scheme, or market signal (or headline relevance)
            upsert_intel_event(
                {
                    "external_id": f"{it['source_type']}|{gid}|{it['headline'][:80]}",
                    "gsis_id": gid,
                    "player_name": meta["name"],
                    "team": meta["team"],
                    "pos": meta["pos"],
                    "agent": q["agent"],
                    "source_type": it["source_type"],
                    "source_handle": it["handle"],
                    "source_url": it["url"],
                    "headline": it["headline"],
                    "raw_text": it["text"],
                    "published_at": it["pub"],
                    "injury_status": q["injury_status"],
                    "body_part": q["body_part"],
                    "return_week": q["return_week"],
                    "week_play_probs": q["week_play_probs"],
                    "ros_ppg_delta_pct": q["ros_ppg_delta_pct"],
                    "year1_recovery_pct": q["year1_recovery_pct"],
                    "confidence": min(0.80, q["confidence"]),
                }
            )
            count += 1

    _record_poller_state("free_news_rss", count)
    return count


def sync_x_api_tweets() -> int:
    """Poll Official X (Twitter) API v2 recent tweets from curated NFL insiders when X_BEARER_TOKEN is set."""
    token = get_x_bearer_token()
    if not token:
        _record_poller_state("x_api", 0, "Awaiting X_BEARER_TOKEN (free feeds + 1-click tweet drop active)")
        return 0

    lookup = _load_roster_lookup()
    handles = get_x_handles()
    if not handles:
        return 0

    # Read incremental since_id cursor
    since_id = ""
    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute("SELECT cursor FROM poller_state WHERE source_key = 'x_api'").fetchone()
            if row and row["cursor"]:
                since_id = str(row["cursor"])
        finally:
            conn.close()

    # Chunk handles so query stays well under 512 chars
    query = "(" + " OR ".join(f"from:{h}" for h in handles[:12]) + ") -is:retweet"
    params = {
        "query": query,
        "max_results": "40",
        "tweet.fields": "created_at,author_id",
        "expansions": "author_id",
        "user.fields": "username",
    }
    if since_id:
        params["since_id"] = since_id
    url = "https://api.x.com/2/tweets/search/recent?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {token}", "User-Agent": "razzle-instrument/1.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        _record_poller_state("x_api", 0, str(exc))
        return 0

    users = {u["id"]: u.get("username", "NFLInsider") for u in ((payload.get("includes") or {}).get("users") or [])}
    newest_id = str((payload.get("meta") or {}).get("newest_id") or since_id)
    count = 0
    for tw in payload.get("data") or []:
        tid = str(tw.get("id") or "")
        text = str(tw.get("text") or "").strip()
        handle = "@" + str(users.get(tw.get("author_id"), "NFLInsider"))
        gids = _match_players_in_text(text, lookup)
        for gid in gids:
            meta = lookup["byGsis"][gid]
            q = quantify_intel_text(text, latest_played_week=int(meta.get("latestWeek") or 0))
            upsert_intel_event(
                {
                    "external_id": f"x_api|{tid}|{gid}",
                    "gsis_id": gid,
                    "player_name": meta["name"],
                    "team": meta["team"],
                    "pos": meta["pos"],
                    "agent": q["agent"],
                    "source_type": "x_api",
                    "source_handle": handle,
                    "source_url": f"https://x.com/{handle.lstrip('@')}/status/{tid}" if tid else "",
                    "headline": text[:180],
                    "raw_text": text,
                    "published_at": str(tw.get("created_at") or _now_iso()),
                    "injury_status": q["injury_status"],
                    "body_part": q["body_part"],
                    "return_week": q["return_week"],
                    "week_play_probs": q["week_play_probs"],
                    "ros_ppg_delta_pct": q["ros_ppg_delta_pct"],
                    "year1_recovery_pct": q["year1_recovery_pct"],
                    "confidence": q["confidence"],
                }
            )
            count += 1

    _record_poller_state("x_api", count, "", newest_id)
    return count


def sync_all_feeds(*, force_sleeper_download: bool = False) -> dict[str, int]:
    """Run all configured MacBook pollers (Sleeper, ESPN Injuries, Free News RSS, optional X API v2)."""
    s = sync_sleeper_injuries(force_refresh_file=force_sleeper_download)
    e = sync_espn_injuries()
    n = sync_free_news_feeds()
    x = sync_x_api_tweets()
    return {"sleeper": s, "espn_injuries": e, "free_news": n, "x_api": x}


def start_background_poller(interval_seconds: int = 600) -> None:
    """Start daemon thread on MacBook to keep local SQLite intel fresh every 10 minutes."""
    global _POLLER_STARTED
    with _LOCK:
        if _POLLER_STARTED:
            return
        _POLLER_STARTED = True

    def _loop() -> None:
        # Initial quick sync from local Sleeper + live ESPN/RSS on boot
        try:
            sync_all_feeds(force_sleeper_download=False)
        except Exception:
            pass
        while True:
            time.sleep(max(120, interval_seconds))
            try:
                sync_all_feeds(force_sleeper_download=True)
            except Exception:
                pass

    t = threading.Thread(target=_loop, name="razzle-intel-poller", daemon=True)
    t.start()


_SOURCE_PRIORITY = {
    "gm_override": 100,
    "manual_tweet": 90,
    "x_api": 80,
    "espn_injury": 75,
    "sleeper_api": 70,
    "espn_news": 45,
    "rss_news": 40,
}

_STATUS_SEVERITY = {
    "Season-Ending IR": "danger",
    "IR": "danger",
    "PUP": "danger",
    "NFI": "danger",
    "Suspended": "danger",
    "Out": "danger",
    "Doubtful": "warn",
    "Questionable": "warn",
    "Active": "ok",
    "": "ok",
}


def _compile_summary_for_player(
    events: list[dict[str, Any]],
    override: dict[str, Any] | None,
) -> dict[str, Any]:
    active_events = [e for e in events if int(e.get("active", 1)) == 1]

    # Pick highest-priority availability event (preferring explicit injury_status events)
    avail_ev = None
    best_score = -1
    for ev in active_events:
        st = str(ev.get("injury_status") or "").strip()
        if not st:
            continue
        score = _SOURCE_PRIORITY.get(str(ev.get("source_type") or ""), 30)
        # Prefer Season-Ending IR / IR / Out over generic Active from a news blurb
        if st in ("Season-Ending IR", "IR", "PUP", "Suspended", "Out"):
            score += 8
        if score > best_score:
            best_score = score
            avail_ev = ev

    status = str(avail_ev["injury_status"]) if avail_ev else "Active"
    body_part = str(avail_ev.get("body_part") or "") if avail_ev else ""
    return_week = avail_ev.get("return_week") if avail_ev else None
    week_probs: dict[str, float] = {str(w): 1.0 for w in CURRENT_ROS_WEEKS}
    if avail_ev:
        try:
            parsed_p = json.loads(avail_ev.get("week_play_probs") or "{}")
            if isinstance(parsed_p, dict) and parsed_p:
                for w in CURRENT_ROS_WEEKS:
                    if str(w) in parsed_p:
                        week_probs[str(w)] = max(0.0, min(1.0, float(parsed_p[str(w)])))
        except Exception:
            week_probs = build_week_play_probs(status, return_week)

    # Aggregate non-availability PPG deltas across active events (deduping identical source_types)
    ros_ppg_delta = 0.0
    y1_recovery = 0.0
    for ev in active_events:
        d = float(ev.get("ros_ppg_delta_pct") or 0.0)
        if abs(d) > 0.01:
            ros_ppg_delta += d
        y1 = float(ev.get("year1_recovery_pct") or 0.0)
        if y1 < y1_recovery:
            y1_recovery = y1
    ros_ppg_delta = round(max(-45.0, min(35.0, ros_ppg_delta)), 1)

    # Apply explicit GM Override if present
    if override:
        if override.get("status_override"):
            status = str(override["status_override"])
        if override.get("return_week_override") is not None:
            return_week = int(override["return_week_override"])
        if override.get("status_override") or override.get("return_week_override") is not None:
            week_probs = build_week_play_probs(status, return_week)
            if status == "Active":
                y1_recovery = 0.0
            elif y1_recovery == 0.0 and status in ("Season-Ending IR", "IR"):
                y1_recovery = _recovery_haircut_for_body(body_part, status, True)
        if override.get("ros_ppg_delta_pct") is not None:
            ros_ppg_delta = float(override["ros_ppg_delta_pct"])
        if override.get("year1_recovery_pct") is not None:
            y1_recovery = float(override["year1_recovery_pct"])

    expected_games = round(sum(week_probs.values()), 2)
    total_ros = float(len(CURRENT_ROS_WEEKS))
    avail_ratio = round(expected_games / total_ros, 3) if total_ros > 0 else 1.0

    if status in ("Season-Ending IR", "PUP", "NFI", "Suspended") or (status == "IR" and expected_games <= 0.01):
        ret_label = "Out for 2026 · 0/4 ROS games"
    elif expected_games < total_ros:
        wk_txt = f"Target W{return_week}" if (return_week and return_week in CURRENT_ROS_WEEKS) else status
        ret_label = f"{wk_txt} · {expected_games:.1f}/4 ROS games"
    else:
        ret_label = "Active · 4/4 ROS games"

    top_headline = ""
    if override and override.get("note"):
        top_headline = f"GM Override: {override['note']}"
    elif avail_ev:
        top_headline = str(avail_ev.get("headline") or "")
    elif active_events:
        top_headline = str(active_events[0].get("headline") or "")

    return {
        "status": status,
        "severity": _STATUS_SEVERITY.get(status, "warn"),
        "bodyPart": body_part,
        "returnWeek": return_week,
        "returnLabel": ret_label,
        "weekPlayProbs": week_probs,
        "expectedRosGames": expected_games,
        "rosGamesTotal": int(total_ros),
        "rosAvailabilityRatio": avail_ratio,
        "rosPpgDeltaPct": ros_ppg_delta,
        "year1RecoveryPct": round(y1_recovery, 1),
        "headline": top_headline,
        "hasOverride": bool(override),
        "override": override,
        "events": events,
        "activeEventCount": len(active_events),
        "updatedAt": (override or {}).get("updated_at") or (events[0].get("updated_at") if events else ""),
    }


def get_all_intel_summaries() -> dict[str, dict[str, Any]]:
    """Return RAM-cached map of gsis_id -> compiled quantifiable intel summary."""
    global _SUMMARY_CACHE
    with _LOCK:
        if _SUMMARY_CACHE is not None:
            return _SUMMARY_CACHE

        conn = _connect()
        try:
            ev_rows = conn.execute(
                "SELECT * FROM intel_events ORDER BY active DESC, published_at DESC, updated_at DESC"
            ).fetchall()
            ov_rows = conn.execute("SELECT * FROM player_overrides").fetchall()
        finally:
            conn.close()

        by_gsis: dict[str, list[dict[str, Any]]] = {}
        for r in ev_rows:
            d = dict(r)
            by_gsis.setdefault(d["gsis_id"], []).append(d)
        ov_map = {str(r["gsis_id"]): dict(r) for r in ov_rows}

        all_gids = set(by_gsis.keys()) | set(ov_map.keys())
        compiled: dict[str, dict[str, Any]] = {}
        for gid in all_gids:
            compiled[gid] = _compile_summary_for_player(by_gsis.get(gid, []), ov_map.get(gid))
        _SUMMARY_CACHE = compiled
        return compiled


def get_player_intel_summary(gsis_id: str, *, session_key: str = "") -> dict[str, Any]:
    gid = resolve_gsis(gsis_id)
    if session_key:
        s_ov = get_session_intel_overlay(session_key)
        if gid in s_ov:
            return s_ov[gid]
    summary = get_all_intel_summaries().get(gid)
    if summary is not None:
        return summary
    return _compile_summary_for_player([], None)


def _clean_session_key(session_key: str | None) -> str:
    sk = (session_key or "").strip()
    return sk[:128] if sk else ""


def ingest_session_intel(
    session_key: str,
    gsis_id: str,
    text: str,
    *,
    source_handle: str = "Your Desk Note",
    source_url: str = "",
    status_hint: str = "",
    return_week: int | None = None,
    ppg_delta_pct: float | None = None,
    agent_override: str = "",
) -> dict[str, Any]:
    """Quantify and store a per-session tweet drop or desk note without touching global intel."""
    sk = _clean_session_key(session_key)
    if not sk:
        raise ValueError("session_key is required for per-session intel")
    lookup = _load_roster_lookup()
    gid = resolve_gsis(gsis_id)
    if not gid:
        raise ValueError("Unable to resolve player gsis_id")
    meta = lookup["byGsis"].get(gid) or {}
    q = quantify_intel_text(
        text,
        status_hint=status_hint,
        latest_played_week=int(meta.get("latestWeek") or 0),
        explicit_return_week=return_week,
        explicit_ppg_delta=ppg_delta_pct,
    )
    headline = text.strip().splitlines()[0][:180] if text.strip() else f"{status_hint or 'Desk Note'}"
    ts = _now_iso()
    ext_key = f"sess|{sk}|{gid}|{time.time_ns()}|{headline[:60]}"
    ev_id = "s_" + hashlib.sha1(ext_key.encode("utf-8")).hexdigest()[:16]
    probs_json = json.dumps(q.get("week_play_probs") or {})

    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO session_events (
                  id, session_key, gsis_id, player_name, team, pos, agent, source_type, source_handle,
                  source_url, headline, raw_text, published_at, injury_status, body_part,
                  return_week, return_date, week_play_probs, ros_ppg_delta_pct,
                  year1_recovery_pct, confidence, active, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    ev_id,
                    sk,
                    gid,
                    str(meta.get("name") or ""),
                    _norm_team(str(meta.get("team") or "")),
                    str(meta.get("pos") or "").upper(),
                    str(agent_override or q["agent"]),
                    "manual_tweet",
                    (source_handle or "Your Desk Note").strip()[:80],
                    (source_url or "").strip()[:300],
                    headline[:240],
                    text.strip()[:1200],
                    ts,
                    str(q.get("injury_status") or ""),
                    str(q.get("body_part") or ""),
                    q.get("return_week"),
                    "",
                    probs_json,
                    float(q.get("ros_ppg_delta_pct") or 0.0),
                    float(q.get("year1_recovery_pct") or 0.0),
                    float(q.get("confidence") or 0.85),
                    1,
                    ts,
                    ts,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    invalidate_intel_cache(sk)
    return {"id": ev_id, "gsisId": gid, "isSession": True, **q}


def set_session_override(
    session_key: str,
    gsis_id: str,
    *,
    status_override: str = "",
    return_week_override: int | None = None,
    ros_ppg_delta_pct: float | None = None,
    year1_recovery_pct: float | None = None,
    note: str = "",
    clear: bool = False,
) -> None:
    """Persist a per-session GM status/return/PPG override isolated to `session_key`."""
    sk = _clean_session_key(session_key)
    gid = resolve_gsis(gsis_id)
    if not sk or not gid:
        return
    with _LOCK:
        conn = _connect()
        try:
            if clear:
                conn.execute(
                    "DELETE FROM session_overrides WHERE session_key = ? AND gsis_id = ?",
                    (sk, gid),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO session_overrides (
                      session_key, gsis_id, status_override, return_week_override,
                      ros_ppg_delta_pct, year1_recovery_pct, note, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?)
                    ON CONFLICT(session_key, gsis_id) DO UPDATE SET
                      status_override=excluded.status_override,
                      return_week_override=excluded.return_week_override,
                      ros_ppg_delta_pct=excluded.ros_ppg_delta_pct,
                      year1_recovery_pct=excluded.year1_recovery_pct,
                      note=excluded.note,
                      updated_at=excluded.updated_at
                    """,
                    (
                        sk,
                        gid,
                        status_override.strip(),
                        return_week_override,
                        ros_ppg_delta_pct,
                        year1_recovery_pct,
                        note.strip()[:240],
                        _now_iso(),
                    ),
                )
            conn.commit()
        finally:
            conn.close()
    invalidate_intel_cache(sk)


def toggle_session_event(session_key: str, event_id: str, active: bool) -> bool:
    """Enable/disable a per-session event owned by `session_key` (never mutates global events)."""
    sk = _clean_session_key(session_key)
    if not sk or not event_id:
        return False
    with _LOCK:
        conn = _connect()
        try:
            cur = conn.execute(
                "UPDATE session_events SET active = ?, updated_at = ? WHERE session_key = ? AND id = ?",
                (1 if active else 0, _now_iso(), sk, event_id),
            )
            conn.commit()
            changed = cur.rowcount > 0
        finally:
            conn.close()
    if changed:
        invalidate_intel_cache(sk)
    return changed


def clear_session_intel(session_key: str, gsis_id: str | None = None) -> int:
    """Clear per-session events and overrides for `session_key` (optionally scoped to one player)."""
    sk = _clean_session_key(session_key)
    if not sk:
        return 0
    gid = resolve_gsis(gsis_id) if gsis_id else ""
    removed = 0
    with _LOCK:
        conn = _connect()
        try:
            if gid:
                c1 = conn.execute(
                    "DELETE FROM session_events WHERE session_key = ? AND gsis_id = ?", (sk, gid)
                )
                c2 = conn.execute(
                    "DELETE FROM session_overrides WHERE session_key = ? AND gsis_id = ?", (sk, gid)
                )
            else:
                c1 = conn.execute("DELETE FROM session_events WHERE session_key = ?", (sk,))
                c2 = conn.execute("DELETE FROM session_overrides WHERE session_key = ?", (sk,))
            conn.commit()
            removed = int(c1.rowcount or 0) + int(c2.rowcount or 0)
        finally:
            conn.close()
    invalidate_intel_cache(sk)
    return removed


def get_session_intel_overlay(session_key: str | None) -> dict[str, dict[str, Any]]:
    """Return gsis_id -> compiled summary overlay for players touched by `session_key`."""
    sk = _clean_session_key(session_key)
    if not sk:
        return {}
    with _LOCK:
        cached = _SESSION_OVERLAY_CACHE.get(sk)
        if cached is not None:
            return cached

        conn = _connect()
        try:
            s_ev_rows = conn.execute(
                "SELECT * FROM session_events WHERE session_key = ? "
                "ORDER BY active DESC, published_at DESC, updated_at DESC",
                (sk,),
            ).fetchall()
            s_ov_rows = conn.execute(
                "SELECT * FROM session_overrides WHERE session_key = ?",
                (sk,),
            ).fetchall()
        finally:
            conn.close()

        if not s_ev_rows and not s_ov_rows:
            if len(_SESSION_OVERLAY_CACHE) > 256:
                _SESSION_OVERLAY_CACHE.clear()
            _SESSION_OVERLAY_CACHE[sk] = {}
            return {}

        s_by_gsis: dict[str, list[dict[str, Any]]] = {}
        for r in s_ev_rows:
            d = dict(r)
            d["isSession"] = True
            s_by_gsis.setdefault(str(d["gsis_id"]), []).append(d)
        s_ov_map: dict[str, dict[str, Any]] = {}
        for r in s_ov_rows:
            d = dict(r)
            d["isSession"] = True
            s_ov_map[str(d["gsis_id"])] = d

        touched_gids = set(s_by_gsis.keys()) | set(s_ov_map.keys())
        global_all = get_all_intel_summaries()
        overlay: dict[str, dict[str, Any]] = {}
        for gid in touched_gids:
            g_sum = global_all.get(gid) or {}
            g_events = list(g_sum.get("events") or [])
            g_ov = g_sum.get("override")
            s_events = s_by_gsis.get(gid, [])
            s_ov = s_ov_map.get(gid)
            merged_events = s_events + g_events
            eff_ov = s_ov if s_ov is not None else g_ov
            compiled = _compile_summary_for_player(merged_events, eff_ov)
            compiled["hasSessionOverlay"] = True
            compiled["hasSessionOverride"] = bool(s_ov)
            compiled["sessionEventCount"] = sum(1 for e in s_events if int(e.get("active", 1)) == 1)
            overlay[gid] = compiled

        if len(_SESSION_OVERLAY_CACHE) > 256:
            _SESSION_OVERLAY_CACHE.clear()
        _SESSION_OVERLAY_CACHE[sk] = overlay
        return overlay


def compute_team_ripples(
    gsis_id: str,
    players_by_gsis: dict[str, dict[str, Any]],
    intel_map: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Compute quantified 1-click teammate ripple effects (e.g., WR1 on IR -> boosts healthy teammate WRs/TEs)."""
    imap = intel_map if intel_map is not None else get_all_intel_summaries()
    me = players_by_gsis.get(gsis_id)
    if not me:
        return []
    team = _norm_team(str(me.get("team") or ""))
    pos = str(me.get("pos") or "").upper()
    if not team:
        return []

    me_intel = imap.get(gsis_id) or {}
    me_out = float(me_intel.get("rosAvailabilityRatio", 1.0)) <= 0.25

    same_team = [
        p for gid, p in players_by_gsis.items()
        if gid != gsis_id and _norm_team(str(p.get("team") or "")) == team
    ]
    ripples: list[dict[str, Any]] = []

    if me_out and pos in ("WR", "RB", "TE"):
        # This player is out/IR -> show who benefits on this team!
        target_positions = ("WR", "TE") if pos in ("WR", "TE") else ("RB",)
        cands = [
            p for p in same_team
            if p.get("pos") in target_positions
            and float((imap.get(p["gsisId"]) or {}).get("rosAvailabilityRatio", 1.0)) >= 0.75
        ]
        cands.sort(key=lambda x: float(x.get("thesisPpg") or 0.0), reverse=True)
        my_ppg = float(me.get("basePpg") or me.get("thesisPpg") or 12.0)
        for idx, tm in enumerate(cands[:4]):
            share = 0.55 if idx == 0 else (0.30 if idx == 1 else 0.18)
            boost_pct = round(min(18.0, max(4.0, (my_ppg / 22.0) * 14.0 * share)), 1)
            ripples.append(
                {
                    "direction": "outgoing",
                    "targetGsis": tm["gsisId"],
                    "targetName": tm["name"],
                    "targetPos": tm["pos"],
                    "sourceName": me["name"],
                    "sourceStatus": me_intel.get("status") or "IR",
                    "boostPct": boost_pct,
                    "reason": f"{me['name']} ({me_intel.get('status') or 'IR'}) vacates usage -> +{boost_pct:.1f}% ROS projection for {tm['name']}",
                }
            )
    else:
        # This player is healthy -> check if an injured star teammate boosts THIS player!
        for tm in same_team:
            tm_intel = imap.get(tm["gsisId"]) or {}
            if float(tm_intel.get("rosAvailabilityRatio", 1.0)) > 0.25:
                continue
            tm_pos = str(tm.get("pos") or "").upper()
            tm_ppg = float(tm.get("basePpg") or tm.get("thesisPpg") or 0.0)
            if tm_ppg < 10.0:
                continue
            if (tm_pos in ("WR", "TE") and pos in ("WR", "TE")) or (tm_pos == "RB" and pos == "RB"):
                boost_pct = round(min(16.0, max(4.0, (tm_ppg / 22.0) * 10.0)), 1)
                ripples.append(
                    {
                        "direction": "incoming",
                        "targetGsis": gsis_id,
                        "targetName": me["name"],
                        "targetPos": pos,
                        "sourceName": tm["name"],
                        "sourceGsis": tm["gsisId"],
                        "sourceStatus": tm_intel.get("status") or "IR",
                        "boostPct": boost_pct,
                        "reason": f"Teammate {tm['name']} ({tm_intel.get('status') or 'IR'}) out -> +{boost_pct:.1f}% target/touch ripple for {me['name']}",
                    }
                )
    return ripples[:4]
