"""Lightweight stdlib-only weekly NFL stats auto-refresher & freshness tracker.

Streams nflverse weekly/season CSV.gz archives line-by-line into atomic JSON
packs under `$RAZZLE_DATA_DIR/nfl_live/` (keeping RAM well under Render
Starter's 512 MB ceiling), calls `gc.collect()`, and invalidates valuation
caches whenever a new regular-season week publishes.
"""

from __future__ import annotations

import csv
import gc
import gzip
import io
import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("RAZZLE_DATA_DIR") or (ROOT / "data"))
LIVE_NFL_DIR = DATA_DIR / "nfl_live"
BUNDLED_NFL_DIR = ROOT / "screener" / "data" / "nfl"
FRESHNESS_PATH = LIVE_NFL_DIR / "freshness.json"

DEFAULT_SEASON = 2026
SKILL_POS = ("QB", "RB", "WR", "TE")

NFL_REG_URL = "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_reg_{year}.csv.gz"
NFL_WEEK_URL = "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{year}.csv.gz"
NFL_ROSTER_URL = "https://github.com/nflverse/nflverse-data/releases/download/rosters/roster_{year}.csv"
SLEEPER_STATE_URL = "https://api.sleeper.app/v1/state/nfl"

COUNT_FIELDS = (
    ("py", "passing_yards"),
    ("ptd", "passing_tds"),
    ("att", "attempts"),
    ("int", "passing_interceptions"),
    ("ry", "rushing_yards"),
    ("rtd", "rushing_tds"),
    ("car", "carries"),
    ("rec", "receptions"),
    ("rey", "receiving_yards"),
    ("retd", "receiving_tds"),
    ("tgt", "targets"),
)

_LOCK = threading.RLock()
_STARTED = False
_FRESHNESS_CACHE: dict[str, Any] | None = None
_LAST_CHECK_ISO: str = ""
_LAST_ERROR: str = ""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _num(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _n0(val: Any) -> float:
    v = _num(val)
    return 0.0 if v is None else v


def _whole(val: Any) -> int | None:
    v = _num(val)
    return None if v is None else int(round(v))


def _age_on(birth: str, on: date) -> int | None:
    try:
        y, m, d = (int(p) for p in birth.split("-"))
        born = date(y, m, d)
        return on.year - born.year - ((on.month, on.day) < (born.month, born.day))
    except Exception:
        return None


def _ppr_from(stats: dict[str, Any]) -> float:
    fumbles = (
        _n0(stats.get("sack_fumbles_lost"))
        + _n0(stats.get("rushing_fumbles_lost"))
        + _n0(stats.get("receiving_fumbles_lost"))
    )
    pts = (
        _n0(stats.get("passing_yards")) * 0.04
        + _n0(stats.get("passing_tds")) * 4.0
        + _n0(stats.get("passing_interceptions")) * -2.0
        + _n0(stats.get("rushing_yards")) * 0.1
        + _n0(stats.get("rushing_tds")) * 6.0
        + _n0(stats.get("receptions")) * 1.0
        + _n0(stats.get("receiving_yards")) * 0.1
        + _n0(stats.get("receiving_tds")) * 6.0
        + _n0(stats.get("special_teams_tds")) * 6.0
        + _n0(stats.get("passing_2pt_conversions")) * 2.0
        + _n0(stats.get("rushing_2pt_conversions")) * 2.0
        + _n0(stats.get("receiving_2pt_conversions")) * 2.0
        + fumbles * -2.0
    )
    return round(pts + 1e-9, 1)


def _counting(row: dict[str, Any]) -> dict[str, int]:
    out: dict[str, int] = {}
    for key, src in COUNT_FIELDS:
        if src in row:
            v = _whole(row.get(src))
            if v is not None:
                out[key] = v
    tds = [out[k] for k in ("ptd", "rtd", "retd") if k in out]
    if tds:
        out["td"] = sum(tds)
    return out


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _read_weeks_max(path: Path) -> int:
    if not path.is_file():
        return 0
    try:
        pack = json.loads(path.read_text(encoding="utf-8"))
        wks = pack.get("weeks") or {}
        if isinstance(wks, dict) and wks:
            return max(int(w) for w in wks.keys() if str(w).isdigit())
    except Exception:
        pass
    return 0


def resolve_nfl_data_file(filename: str) -> Path:
    """Return `$RAZZLE_DATA_DIR/nfl_live/<filename>` if present and valid, else bundled screener path."""
    live = LIVE_NFL_DIR / filename
    bundled = BUNDLED_NFL_DIR / filename
    if live.is_file() and live.stat().st_size > 128:
        if not bundled.is_file() or live.stat().st_mtime >= bundled.stat().st_mtime:
            return live
    return bundled


def get_stats_freshness(season: int = DEFAULT_SEASON) -> dict[str, Any]:
    """Return cached freshness metadata `{maxWeek, lastSyncIso, source, season}` for `/api/health` & footer."""
    global _FRESHNESS_CACHE
    with _LOCK:
        if _FRESHNESS_CACHE is not None and _FRESHNESS_CACHE.get("season") == season:
            return dict(_FRESHNESS_CACHE)

        live_wk = LIVE_NFL_DIR / f"{season}-weeks.json"
        bundled_wk = BUNDLED_NFL_DIR / f"{season}-weeks.json"
        live_max = _read_weeks_max(live_wk)
        bundled_max = _read_weeks_max(bundled_wk)

        use_live = live_max > 0 and live_max >= bundled_max
        active_path = live_wk if use_live else bundled_wk
        max_week = live_max if use_live else bundled_max
        source = "nflverse-live" if use_live else "nflverse-bundled"
        last_sync_iso = ""

        if use_live and FRESHNESS_PATH.is_file():
            try:
                meta = json.loads(FRESHNESS_PATH.read_text(encoding="utf-8"))
                last_sync_iso = str(meta.get("lastSyncIso") or "")
                source = str(meta.get("source") or source)
            except Exception:
                pass
        if not last_sync_iso and active_path.is_file():
            mtime = active_path.stat().st_mtime
            last_sync_iso = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat(timespec="seconds")

        info = {
            "maxWeek": int(max_week),
            "lastSyncIso": last_sync_iso or _now_iso(),
            "source": source,
            "season": int(season),
            "liveDirActive": bool(use_live),
            "checkedAt": _LAST_CHECK_ISO or last_sync_iso,
            "lastError": _LAST_ERROR,
        }
        _FRESHNESS_CACHE = info
        return dict(info)


def _fetch_sleeper_nfl_state(timeout: int = 8) -> dict[str, Any]:
    req = urllib.request.Request(SLEEPER_STATE_URL, headers={"User-Agent": "razzle-instrument/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data if isinstance(data, dict) else {}


def _stream_csv_rows(url: str, *, gzipped: bool, timeout: int = 45):
    """Yield dict rows from a remote CSV or CSV.gz stream without buffering full decompressed bytes."""
    req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if gzipped:
            with gzip.GzipFile(fileobj=resp) as gz:
                text_stream = io.TextIOWrapper(gz, encoding="utf-8", newline="")
                for row in csv.DictReader(text_stream):
                    yield row
        else:
            text_stream = io.TextIOWrapper(resp, encoding="utf-8", newline="")
            for row in csv.DictReader(text_stream):
                yield row


def _fetch_births_stream(season: int) -> dict[str, str]:
    births: dict[str, str] = {}
    try:
        for row in _stream_csv_rows(NFL_ROSTER_URL.format(year=season), gzipped=False, timeout=25):
            gsis = (row.get("gsis_id") or "").strip()
            born = (row.get("birth_date") or "").strip()
            if gsis and born and gsis not in births:
                births[gsis] = born
    except Exception:
        pass
    return births


def sync_weekly_stats_if_needed(*, season: int = DEFAULT_SEASON, force: bool = False) -> dict[str, Any]:
    """Check Sleeper NFL state and stream fresh nflverse stats into `$RAZZLE_DATA_DIR/nfl_live/` if a new week exists."""
    global _FRESHNESS_CACHE, _LAST_CHECK_ISO, _LAST_ERROR
    now_iso = _now_iso()
    with _LOCK:
        _LAST_CHECK_ISO = now_iso
        current = get_stats_freshness(season)
        local_max = int(current.get("maxWeek") or 0)

    if not force:
        try:
            st = _fetch_sleeper_nfl_state(timeout=8)
            st_season = int(st.get("season") or season)
            st_week = int(st.get("display_week") or st.get("week") or st.get("leg") or 0)
            st_type = str(st.get("season_type") or "").lower()
            # Only fetch if Sleeper reports the same season and a potentially completed week ahead of local_max
            if st_season != season or (st_type == "regular" and st_week <= local_max):
                return {"updated": False, "reason": "up_to_date", "maxWeek": local_max, "sleeperWeek": st_week}
        except Exception as exc:
            with _LOCK:
                _LAST_ERROR = f"sleeper_state: {exc}"[:200]
            return {"updated": False, "reason": "state_check_failed", "maxWeek": local_max}

    reg_url = NFL_REG_URL.format(year=season)
    week_url = NFL_WEEK_URL.format(year=season)

    try:
        births = _fetch_births_stream(season)

        # 1. Stream regular-season totals
        players: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for row in _stream_csv_rows(reg_url, gzipped=True, timeout=60):
            pos = (row.get("position") or "").upper()
            if pos not in SKILL_POS:
                continue
            pid = (row.get("player_id") or row.get("player_display_name") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            name = (row.get("player_display_name") or row.get("player_name") or "").strip()
            if not name:
                continue
            games = _whole(row.get("games")) if "games" in row else None
            points = _ppr_from(row)
            entry: dict[str, Any] = {
                "name": name,
                "pos": pos,
                "ppr": points,
                "gsisId": (row.get("player_id") or "").strip(),
            }
            tm = (row.get("recent_team") or "").strip()
            if tm:
                entry["team"] = tm
            if games is not None:
                entry["gp"] = games
            entry.update(_counting(row))
            if games:
                entry["ppg"] = round(points / games + 1e-9, 1)
            born = births.get(entry["gsisId"])
            if born:
                age = _age_on(born, date(season, 9, 1))
                if age is not None:
                    entry["age"] = age
            players.append(entry)
        players.sort(key=lambda p: (-p["ppr"], p["name"]))

        # 2. Stream weekly regular-season box scores
        grouped: dict[int, dict[str, list[dict[str, Any]]]] = {}
        for row in _stream_csv_rows(week_url, gzipped=True, timeout=60):
            pos = (row.get("position") or "").upper()
            if pos not in SKILL_POS:
                continue
            if (row.get("season_type") or "") != "REG":
                continue
            wk = _whole(row.get("week"))
            if wk is None or wk < 1 or wk > 18:
                continue
            pid = (row.get("player_id") or row.get("player_display_name") or "").strip()
            if not pid:
                continue
            grouped.setdefault(wk, {}).setdefault(pid, []).append(row)

        weeks_out: dict[str, list[dict[str, Any]]] = {}
        stat_keys = [src for _, src in COUNT_FIELDS] + [
            "sack_fumbles_lost",
            "rushing_fumbles_lost",
            "receiving_fumbles_lost",
            "special_teams_tds",
            "passing_2pt_conversions",
            "rushing_2pt_conversions",
            "receiving_2pt_conversions",
        ]
        for wk in sorted(grouped.keys()):
            wk_players: list[dict[str, Any]] = []
            for _pid, rows in grouped[wk].items():
                base = rows[0]
                tot: dict[str, float] = {}
                for r in rows:
                    for k in stat_keys:
                        if k in r:
                            v = _num(r.get(k))
                            if v is not None:
                                tot[k] = tot.get(k, 0.0) + v
                name = (base.get("player_display_name") or base.get("player_name") or "").strip()
                if not name:
                    continue
                pts = _ppr_from(tot)
                gsis = (base.get("player_id") or "").strip()
                item: dict[str, Any] = {
                    "name": name,
                    "pos": (base.get("position") or "").upper(),
                    "ppr": pts,
                    "gsisId": gsis,
                }
                if base.get("team"):
                    item["team"] = base["team"]
                if base.get("opponent_team"):
                    item["opp"] = base["opponent_team"]
                if base.get("game_id"):
                    item["gameId"] = str(base["game_id"])
                if base.get("home_away") in ("home", "away"):
                    item["home"] = base["home_away"]
                item.update(_counting({src: tot[src] for _, src in COUNT_FIELDS if src in tot}))
                born = births.get(gsis)
                if born:
                    age = _age_on(born, date(season, 9, 1))
                    if age is not None:
                        item["age"] = age
                wk_players.append(item)
            wk_players.sort(key=lambda p: (-p["ppr"], p["name"]))
            weeks_out[str(wk)] = wk_players

        new_max = max((int(w) for w in weeks_out.keys()), default=0)
        if not players or new_max == 0 or (not force and new_max <= local_max):
            del grouped, players, weeks_out, births
            gc.collect()
            return {"updated": False, "reason": "no_newer_week", "maxWeek": local_max, "remoteMaxWeek": new_max}

        _atomic_write_json(
            LIVE_NFL_DIR / f"{season}.json",
            {
                "universe": "nfl",
                "season": season,
                "seasonType": "REG",
                "source": reg_url,
                "players": players,
            },
        )
        _atomic_write_json(
            LIVE_NFL_DIR / f"{season}-weeks.json",
            {
                "universe": "nfl",
                "season": season,
                "seasonType": "REG",
                "source": week_url,
                "weeks": weeks_out,
            },
        )
        sync_iso = _now_iso()
        _atomic_write_json(
            FRESHNESS_PATH,
            {
                "season": season,
                "maxWeek": new_max,
                "lastSyncIso": sync_iso,
                "source": "nflverse-live",
                "players": len(players),
            },
        )

        # Free temporary structures promptly for 512MB Render Starter safety
        del grouped, players, weeks_out, births
        gc.collect()

        with _LOCK:
            _LAST_ERROR = ""
            _FRESHNESS_CACHE = None

        try:
            from razzle.valuation import reload_base_accounting

            reload_base_accounting()
        except Exception:
            pass

        return {"updated": True, "maxWeek": new_max, "lastSyncIso": sync_iso}
    except Exception as exc:
        gc.collect()
        with _LOCK:
            _LAST_ERROR = str(exc)[:240]
        return {"updated": False, "reason": "sync_error", "error": str(exc)[:240], "maxWeek": local_max}


def start_stats_refresher(interval_seconds: int = 21600) -> None:
    """Start daemon thread checking for newly published NFL weekly stats without blocking boot."""
    global _STARTED
    with _LOCK:
        if _STARTED:
            return
        _STARTED = True

    def _loop() -> None:
        # Defer first remote check briefly so boot latency stays instant
        time.sleep(45)
        while True:
            try:
                sync_weekly_stats_if_needed(season=DEFAULT_SEASON, force=False)
            except Exception:
                pass
            time.sleep(max(1800, int(interval_seconds)))

    t = threading.Thread(target=_loop, name="razzle-stats-refresher", daemon=True)
    t.start()
