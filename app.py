#!/usr/bin/env python3
"""Razzle shell. Stdlib only. python3 app.py serves port 8080."""

import gzip
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import sqlite3
import statistics
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("RAZZLE_DATA_DIR") or (ROOT / "data"))
DB_PATH = DATA / "razzle.db"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8080"))
PBKDF2_ROUNDS = 200_000
STATIC_EXT = {".html", ".css", ".js", ".json", ".md", ".txt", ".svg", ".png"}
PLAYER_CSS = ROOT / "player.css"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".png": "image/png",
}
FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
    '<rect width="48" height="48" rx="12" fill="#ede0cf"/>'
    '<path d="M10 15L14 6l8 5c3-.8 6-.8 9 0l8-5 4 9c1.8 3.6 2 7.5 1.2 11.4C42.8 35.8 34.4 42 24 42S5.2 35.8 3.8 26.4C3 22.5 3.2 18.6 5 15z" '
    'fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>'
    '<path d="M24 10v7M17 12l2.2 5.5M31 12l-2.2 5.5" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M7 24h5.5M8 29h4.5M41 24h-5.5M40 29h-4.5" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>'
    '<ellipse cx="24" cy="31" rx="9.5" ry="6.5" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>'
    '<path d="M13.5 22.5h7.5M27 22.5h7.5" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>'
    '<circle cx="17.2" cy="24.3" r="1.7" fill="#2d1f14"/><circle cx="30.8" cy="24.3" r="1.7" fill="#2d1f14"/>'
    '<path d="M21 28.5h6l-3 3.4z" fill="#2d1f14"/>'
    '<path d="M20.5 34.2c1.6 1.5 5.4 1.5 7 0" fill="none" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>'
    '</svg>'
).encode("utf-8")
KEY_MISSING = "The key is not set."
POS_NFL_STATS = {
    "QB": ("gp", "ppr", "ppg", "py", "ptd", "ry", "rtd", "td"),
    "RB": ("gp", "ppr", "ppg", "ry", "rtd", "rec", "rey", "retd", "tgt"),
    "WR": ("gp", "ppr", "ppg", "rec", "rey", "retd", "tgt", "td"),
    "TE": ("gp", "ppr", "ppg", "rec", "rey", "retd", "tgt", "td"),
}
SAMPLE_VERDICT = {
    "QB": "Start him if the rushing floor is still there — passing volume carries the week.",
    "RB": "Start him. Touch share is sitting on the starter line.",
    "WR": "Start him. Targets are the whole story until the box adjusts.",
    "TE": "Flex him. Red-zone looks are the edge; everything else is noise.",
}
SAMPLE_LEVERAGE = (
    "Leverage read (sample): rostered in most leagues, "
    "but the trade market still sleeps on this usage curve."
)
ODDS_MISSING = "Championship odds are not computed yet."
ENGINE_NOTE = (
    "Four-team playoff sandbox from the valuation engine (fixed bracket assumptions). "
    "Not your Sleeper league bracket yet."
)
NFL_SKILL = frozenset({"QB", "RB", "WR", "TE"})
MODEL_URL_DEFAULT = "https://api.openai.com/v1/chat/completions"
MODEL_NAME_DEFAULT = "gpt-4o-mini"
SYSTEM = (
    "You are the Razzle War Room, film-room staff that already has this league. "
    "Use only the league context given. If it is not in the context, say you do not have it. "
    "Do not invent records, scores, injuries, or roster spots. "
    "Speak in short, confident football language. "
    "Do not describe how you are implemented."
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  salt TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sleeper_links (
  user_id INTEGER PRIMARY KEY,
  username TEXT,
  sleeper_user_id TEXT,
  league_id TEXT,
  league_name TEXT
);
CREATE TABLE IF NOT EXISTS league_choices (
  user_id INTEGER NOT NULL,
  league_id TEXT NOT NULL,
  name TEXT NOT NULL,
  PRIMARY KEY (user_id, league_id)
);
CREATE TABLE IF NOT EXISTS war_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  role TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_theses (
  user_id INTEGER PRIMARY KEY,
  thesis_json TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""

_DB_LOCK = threading.Lock()
_PLAYERS_LOCK = threading.Lock()
_SLEEPER = None
_CATALOG = None
_NFL_PACKS = {}
_NFL_WEEK_PACKS = {}
_NFL_GSIS = {}
_COLLEGE_PACKS = {}
_SNAP_CACHE = {}
_SNAP_TTL = 300
_ENGINE_SNAPSHOT = None
_ENGINE_LOCK = threading.Lock()


class SleeperError(Exception):
    def __init__(self, code):
        super().__init__(f"sleeper {code}")
        self.code = code


def h(value):
    return html.escape("" if value is None else str(value), quote=True)


def sample_badge():
    return '<span class="badge sample">Sample</span>'


def roster_entry_parts(entry):
    if isinstance(entry, tuple):
        return entry[0], str(entry[1])
    return None, str(entry)


def pos_for_roster_entry(pid, name):
    if pid:
        try:
            rec = (load_sleeper_index() or {}).get(str(pid))
        except SleeperError:
            rec = None
        if rec and rec.get("position"):
            return str(rec["position"])
    if name and not str(name).startswith("id "):
        stats_season, on_disk = nfl_stats_season()
        if on_disk:
            found, _ = find_players_by_name(name, stats_season)
            if found:
                return str(found[0].get("pos") or "")
    return ""


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    with _DB_LOCK:
        conn.executescript(SCHEMA)
    return conn


class DB:
    def __enter__(self):
        self.conn = connect()
        return self.conn

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.conn.rollback()
        else:
            self.conn.commit()
        self.conn.close()


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ROUNDS
    ).hex()
    return salt, digest


def verify_password(password, salt, hashed):
    _, digest = hash_password(password, salt)
    return hmac.compare_digest(digest, hashed)


def clean_email(raw):
    email = (raw or "").strip().lower()
    if not email or len(email) > 200 or " " in email or "/" in email:
        return None
    local, sep, domain = email.partition("@")
    if not sep or not local or "." not in domain:
        return None
    return email


def clean_username(raw):
    name = (raw or "").strip()
    if not name or len(name) > 50:
        return None
    if not re.fullmatch(r"[A-Za-z0-9_.\-]+", name):
        return None
    return name


def clean_league_id(raw):
    league_id = (raw or "").strip()
    if not re.fullmatch(r"\d{1,20}", league_id):
        return None
    return league_id


def sleeper_bytes(path, timeout):
    url = "https://api.sleeper.app/v1" + path
    req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise SleeperError(exc.code) from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SleeperError(0) from exc


def sleeper_json(path, timeout=20):
    try:
        from razzle.portfolio import cached_sleeper_json
        return cached_sleeper_json(path, timeout=timeout)
    except urllib.error.HTTPError as exc:
        raise SleeperError(exc.code) from exc
    except Exception as exc:
        if isinstance(exc, SleeperError):
            raise
        raise SleeperError(0) from exc


def normalize_gsis(value):
    return (value or "").strip()


def load_engine_snapshot():
    global _ENGINE_SNAPSHOT
    with _ENGINE_LOCK:
        if _ENGINE_SNAPSHOT is not None:
            return _ENGINE_SNAPSHOT
        path = ROOT / "screener" / "data" / "engine" / "screener.json"
        if not path.is_file():
            _ENGINE_SNAPSHOT = {}
            return _ENGINE_SNAPSHOT
        try:
            _ENGINE_SNAPSHOT = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            _ENGINE_SNAPSHOT = {}
        return _ENGINE_SNAPSHOT


def engine_players_index():
    snap = load_engine_snapshot()
    return (snap.get("players") or {}) if isinstance(snap, dict) else {}


def run_engine_for_form(form):
    try:
        from razzle.engine.service import config_from_form, run_with_config
    except ImportError:
        return None
    try:
        config = config_from_form(form or {})
        return run_with_config(config)
    except (ValueError, TypeError, KeyError):
        return None


def load_catalog():
    global _CATALOG
    if _CATALOG is not None:
        return _CATALOG
    path = ROOT / "screener" / "data" / "catalog.json"
    try:
        _CATALOG = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        _CATALOG = {"nfl": {"seasons": [], "defaultSeason": None}, "college": {"seasons": []}}
    return _CATALOG


def nfl_catalog_years():
    catalog = load_catalog()
    seasons = catalog.get("nfl", {}).get("seasons") or []
    return {int(row["year"]) for row in seasons if isinstance(row, dict) and "year" in row}


def sleeper_league_season():
    """NFL season Sleeper uses for league pulls and the in-season calendar."""
    state = _safe_state()
    if isinstance(state, dict) and state.get("season") is not None:
        try:
            return int(state["season"])
        except (TypeError, ValueError):
            pass
    return datetime.now().year


def nfl_stats_season():
    """Season year for nflverse screener files tied to the current league season."""
    want = sleeper_league_season()
    if want in nfl_catalog_years():
        return want, True
    return want, False


def load_nfl_pack(year):
    year = int(year)
    if year in _NFL_PACKS:
        return _NFL_PACKS[year]
    path = ROOT / "screener" / "data" / "nfl" / f"{year}.json"
    if not path.is_file():
        _NFL_PACKS[year] = None
        return None
    with path.open(encoding="utf-8") as handle:
        pack = json.load(handle)
    _NFL_PACKS[year] = pack
    return pack


def nfl_by_gsis(year):
    year = int(year)
    if year in _NFL_GSIS:
        return _NFL_GSIS[year]
    pack = load_nfl_pack(year)
    index = {}
    if isinstance(pack, dict):
        for player in pack.get("players") or []:
            gsis = normalize_gsis(player.get("gsisId"))
            if gsis:
                index[gsis] = player
    _NFL_GSIS[year] = index
    return index


def load_college_pack(year):
    year = int(year)
    if year in _COLLEGE_PACKS:
        return _COLLEGE_PACKS[year]
    path = ROOT / "screener" / "data" / "college" / f"{year}.json"
    if not path.is_file():
        _COLLEGE_PACKS[year] = None
        return None
    with path.open(encoding="utf-8") as handle:
        pack = json.load(handle)
    _COLLEGE_PACKS[year] = pack
    return pack


def find_college_player(year, cid):
    pack = load_college_pack(year)
    if not pack or not cid:
        return None
    want = str(cid).strip()
    for player in pack.get("players") or []:
        if str(player.get("cid") or "") == want:
            return player
    return None


def load_sleeper_index():
    """Sleeper player id -> record. None if the player file did not load."""
    global _SLEEPER
    with _PLAYERS_LOCK:
        if _SLEEPER is not None:
            return _SLEEPER
        path = DATA / "sleeper_players_nfl.json"
        data = None
        if path.exists():
            try:
                data = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                data = None
        if not isinstance(data, dict):
            raw = sleeper_bytes("/players/nfl", timeout=90)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".json.tmp")
            tmp.write_bytes(raw)
            tmp.replace(path)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise SleeperError(0) from exc
        index = {}
        if isinstance(data, dict):
            for pid, rec in data.items():
                if not isinstance(rec, dict):
                    continue
                name = rec.get("full_name")
                if not name:
                    first = rec.get("first_name") or ""
                    last = rec.get("last_name") or ""
                    name = f"{first} {last}".strip()
                if not name and rec.get("position") == "DEF":
                    team = str(rec.get("team") or pid or "").strip()
                    name = f"{team} Defense" if team else f"Defense {pid}"
                if name:
                    index[str(pid)] = {
                        "name": str(name),
                        "position": str(rec.get("position") or ""),
                        "team": str(rec.get("team") or ""),
                        "gsis_id": normalize_gsis(rec.get("gsis_id")),
                        "injury_status": str(rec.get("injury_status") or ""),
                        "status": str(rec.get("status") or ""),
                    }
        _SLEEPER = index
        return index


def load_player_names():
    """Sleeper id -> display name. None if the player file did not load."""
    index = load_sleeper_index()
    if index is None:
        return None
    return {pid: rec["name"] for pid, rec in index.items()}


def sleeper_display_name(rec, pid):
    if rec and rec.get("name"):
        return rec["name"]
    return f"id {pid}"


def find_players_by_name(name, year):
    want = (name or "").strip().casefold()
    if not want:
        return [], None
    pack = load_nfl_pack(year)
    if not pack:
        return [], pack
    found = []
    for player in pack.get("players") or []:
        if str(player.get("name") or "").strip().casefold() == want:
            found.append(player)
    return found, pack


def roster_pf(settings):
    if not isinstance(settings, dict) or "fpts" not in settings:
        return None
    try:
        whole = float(settings.get("fpts") or 0)
        dec = float(settings.get("fpts_decimal") or 0)
    except (TypeError, ValueError):
        return None
    return whole + dec / 100.0


def regular_weeks(league):
    settings = league.get("settings") if isinstance(league, dict) else None
    if not isinstance(settings, dict):
        return []
    try:
        start = int(settings.get("playoff_week_start"))
    except (TypeError, ValueError):
        return []
    if start < 2 or start > 18:
        return []
    return list(range(1, start))


def complete_through(state, league_season, last_regular_week):
    """Regular-season weeks fully in the past. None if the calendar is unknown."""
    if not isinstance(state, dict):
        return None
    try:
        season = int(state.get("season"))
        week = int(state.get("week") or 0)
    except (TypeError, ValueError):
        return None
    stype = str(state.get("season_type") or "")
    if season > league_season or (season == league_season and stype in ("post", "off")):
        return last_regular_week
    if season < league_season or stype == "pre":
        return 0
    if season == league_season and stype == "regular":
        return max(0, min(last_regular_week, week - 1))
    return None


def weeks_expected(league, state):
    weeks = regular_weeks(league)
    if not weeks:
        return []
    if str(league.get("status") or "") == "complete":
        return weeks
    settings = league.get("settings") if isinstance(league, dict) else {}
    try:
        last_scored = int((settings or {}).get("last_scored_leg") or 0)
    except (TypeError, ValueError):
        last_scored = 0
    if last_scored >= 1:
        done = min(weeks[-1], last_scored)
        return [week for week in weeks if week <= done]
    done = complete_through(state, sleeper_league_season(), weeks[-1])
    if done is None:
        return []
    return [week for week in weeks if week <= done]


def classify_week(games, roster_ids):
    """('pairs', pairs) when the week has real scores, ('skip',) when it does not, ('bad',) if malformed."""
    if not isinstance(games, list):
        return ("bad",)
    wanted = set(roster_ids)
    paired = {}
    seen = set()
    scores = []
    for game in games:
        if not isinstance(game, dict) or "roster_id" not in game:
            return ("bad",)
        try:
            rid = int(game["roster_id"])
        except (TypeError, ValueError):
            return ("bad",)
        seen.add(rid)
        if game.get("matchup_id") is None:
            continue
        if game.get("points") is None:
            return ("bad",)
        try:
            pts = float(game["points"])
            mid = int(game["matchup_id"])
        except (TypeError, ValueError):
            return ("bad",)
        paired.setdefault(mid, []).append((rid, pts))
        scores.append(pts)
    if seen != wanted:
        return ("bad",)
    if not scores or max(scores) <= 0:
        return ("skip",)
    pairs = []
    for rows in paired.values():
        if len(rows) != 2:
            return ("bad",)
        pairs.append((rows[0], rows[1]))
    if not pairs:
        return ("skip",)
    return ("pairs", pairs)


def standings_from_weeks(roster_ids, week_games, *, league_average_match=False):
    """None unless every supplied week has a complete scored slate.

    Honors Sleeper's dual-win League Median format when league_average_match=True.
    """
    if not week_games:
        return None
    folded = []
    for games in week_games:
        kind = classify_week(games, roster_ids)
        if kind[0] != "pairs":
            return None
        folded.append(kind[1])
    rows = {
        rid: {
            "w": 0,
            "l": 0,
            "t": 0,
            "h2h_w": 0,
            "h2h_l": 0,
            "h2h_t": 0,
            "med_w": 0,
            "med_l": 0,
            "med_t": 0,
            "pf": 0.0,
            "pa": 0.0,
        }
        for rid in roster_ids
    }
    for pairs in folded:
        wk_scores = []
        for (rid_a, pts_a), (rid_b, pts_b) in pairs:
            rows[rid_a]["pf"] += pts_a
            rows[rid_a]["pa"] += pts_b
            rows[rid_b]["pf"] += pts_b
            rows[rid_b]["pa"] += pts_a
            wk_scores.append((rid_a, pts_a))
            wk_scores.append((rid_b, pts_b))
            if pts_a > pts_b:
                rows[rid_a]["w"] += 1
                rows[rid_a]["h2h_w"] += 1
                rows[rid_b]["l"] += 1
                rows[rid_b]["h2h_l"] += 1
            elif pts_b > pts_a:
                rows[rid_b]["w"] += 1
                rows[rid_b]["h2h_w"] += 1
                rows[rid_a]["l"] += 1
                rows[rid_a]["h2h_l"] += 1
            else:
                rows[rid_a]["t"] += 1
                rows[rid_a]["h2h_t"] += 1
                rows[rid_b]["t"] += 1
                rows[rid_b]["h2h_t"] += 1
        if league_average_match and wk_scores:
            med = statistics.median(pts for _, pts in wk_scores)
            for rid, pts in wk_scores:
                if pts > med:
                    rows[rid]["w"] += 1
                    rows[rid]["med_w"] += 1
                elif pts < med:
                    rows[rid]["l"] += 1
                    rows[rid]["med_l"] += 1
                else:
                    rows[rid]["t"] += 1
                    rows[rid]["med_t"] += 1
    return rows


def standings_from_settings(rosters):
    rows = {}
    for roster in rosters:
        settings = roster.get("settings") if isinstance(roster, dict) else None
        if not isinstance(settings, dict):
            return None
        if "wins" not in settings or "losses" not in settings:
            return None
        points = roster_pf(settings)
        if points is None:
            return None
        try:
            rid = int(roster["roster_id"])
            wins = int(settings.get("wins") or 0)
            losses = int(settings.get("losses") or 0)
            ties = int(settings.get("ties") or 0)
        except (TypeError, ValueError, KeyError):
            return None
        rows[rid] = {"w": wins, "l": losses, "t": ties, "pf": points}
    return rows or None


def thin_share(standings):
    if not standings:
        return None
    weights = {}
    for rid, row in standings.items():
        weights[rid] = row["w"] * 10000 + row["pf"]
    total = sum(weights.values())
    if total <= 0:
        return None
    return {rid: 100.0 * weight / total for rid, weight in weights.items()}


def _winner_id(game):
    if not isinstance(game, dict) or game.get("w") is None:
        return None
    try:
        return int(game["w"])
    except (TypeError, ValueError):
        return None


def champion_from_bracket(bracket):
    """Roster id that won the title game. Sleeper marks that game with p=1.

    If no game carries a placement, use the lowest matchup id in the last round.
    """
    if not isinstance(bracket, list) or not bracket:
        return None
    games = [game for game in bracket if isinstance(game, dict)]
    for game in games:
        try:
            place = int(game["p"]) if "p" in game and game["p"] is not None else None
        except (TypeError, ValueError):
            place = None
        if place == 1:
            return _winner_id(game)
    parsed = []
    for game in games:
        if "r" not in game:
            continue
        try:
            rnd = int(game["r"])
            mid = int(game.get("m") or 0)
        except (TypeError, ValueError):
            continue
        parsed.append((rnd, mid, game))
    if not parsed:
        return None
    last = max(rnd for rnd, _, _ in parsed)
    finals = [game for rnd, mid, game in sorted(parsed, key=lambda item: (item[0], item[1])) if rnd == last]
    return _winner_id(finals[0]) if finals else None


def record_text(row):
    if row["t"]:
        return f"{row['w']}-{row['l']}-{row['t']}"
    return f"{row['w']}-{row['l']}"


def team_label(user, roster_id):
    if isinstance(user, dict):
        meta = user.get("metadata") if isinstance(user.get("metadata"), dict) else {}
        name = str(meta.get("team_name") or "").strip()
        if name:
            return name
        display = str(user.get("display_name") or "").strip()
        if display:
            return display
    return f"Roster {roster_id}"


def slot_ids(roster, key):
    ids = []
    for pid in roster.get(key) or []:
        if pid is None or str(pid) == "0":
            continue
        ids.append(str(pid))
    return ids


def describe_ids(pids, names):
    """Names actually on the player file, otherwise the Sleeper id. Never a guessed name."""
    lines = []
    for pid in pids:
        if names is None:
            lines.append(f"id {pid} (player file did not load)")
            continue
        name = names.get(str(pid))
        if name:
            lines.append(name)
        else:
            lines.append(f"id {pid} (name not on the player file)")
    return lines


def fetch_matchups(league_id, weeks):
    from concurrent.futures import ThreadPoolExecutor

    found = {}
    errors = []

    def one(week):
        return week, sleeper_json(f"/league/{league_id}/matchups/{week}")

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(one, week) for week in weeks]
        for future in futures:
            try:
                week, payload = future.result()
            except SleeperError as exc:
                errors.append(exc)
                continue
            found[week] = payload
    return found, errors


def build_snapshot(link):
    league_id = str(link["league_id"])
    suid = str(link.get("sleeper_user_id") or "")
    ckey = f"{league_id}|{suid}"
    now_ts = time.time()
    cached = _SNAP_CACHE.get(ckey)
    if cached and (now_ts - cached[0]) < _SNAP_TTL:
        return cached[1]
    league = sleeper_json(f"/league/{league_id}")
    rosters = sleeper_json(f"/league/{league_id}/rosters")
    users = sleeper_json(f"/league/{league_id}/users")
    if not isinstance(league, dict) or not isinstance(rosters, list) or not isinstance(users, list):
        raise SleeperError(0)
    roster_ids = []
    for roster in rosters:
        if not isinstance(roster, dict) or "roster_id" not in roster:
            raise SleeperError(0)
        roster_ids.append(int(roster["roster_id"]))
    users_by_id = {}
    for user in users:
        if isinstance(user, dict) and user.get("user_id"):
            users_by_id[str(user["user_id"])] = user
    try:
        names = load_player_names()
    except SleeperError:
        names = None
    bracket = None
    try:
        bracket = sleeper_json(f"/league/{league_id}/winners_bracket")
    except SleeperError as exc:
        if exc.code != 404:
            bracket = None
        else:
            bracket = []
    champion = champion_from_bracket(bracket)
    if champion not in roster_ids:
        champion = None
    standings = None
    source = None
    counted = []
    league_settings = league.get("settings") if isinstance(league.get("settings"), dict) else {}
    has_median = bool(int(league_settings.get("league_average_match") or 0))
    last_scored_leg = int(league_settings.get("last_scored_leg") or 0)
    weeks = weeks_expected(league, _safe_state())
    if weeks:
        payloads, errors = fetch_matchups(league_id, weeks)
        if not errors and all(week in payloads for week in weeks):
            ordered = [payloads[week] for week in weeks]
            standings = standings_from_weeks(roster_ids, ordered, league_average_match=has_median)
            if standings is not None:
                source = "matchups"
                counted = list(weeks)
    if standings is None:
        standings = standings_from_settings(rosters)
        if standings is not None:
            source = "settings"
            counted = []
    shares = None
    share_kind = None
    share_note = None
    if champion is not None:
        shares = {rid: (100.0 if rid == champion else 0.0) for rid in roster_ids}
        share_kind = "bracket"
        share_note = (
            "From the Sleeper winners bracket. The final already has a winner, "
            "so this is the result, not a projection."
        )
    else:
        thin = thin_share(standings)
        if thin is not None:
            shares = thin
            share_kind = "thin"
            if source == "matchups":
                week_list = ", ".join(str(week) for week in counted)
                fmt_txt = "H2H + league median matchups" if has_median else "completed Sleeper matchups"
                share_note = (
                    f"Thin read from {fmt_txt} only "
                    f"(weeks {week_list}). Share of wins, then points scored. "
                    "Remaining games are not simulated."
                )
            else:
                share_note = (
                    "Thin read from Sleeper roster settings (wins and points on the roster payload). "
                    "Share of wins, then points scored. Remaining games are not simulated."
                )
    mine = []
    sleeper_user_id = str(link.get("sleeper_user_id") or "")
    teams = []
    for roster in rosters:
        rid = int(roster["roster_id"])
        owners = [str(roster.get("owner_id"))]
        for co in roster.get("co_owners") or []:
            owners.append(str(co))
        if sleeper_user_id and sleeper_user_id in owners:
            mine.append(rid)
        user = users_by_id.get(str(roster.get("owner_id")))
        row = standings.get(rid) if standings else None
        starters = roster_entries(slot_ids(roster, "starters"), names)
        bench_ids = [pid for pid in slot_ids(roster, "players") if pid not in set(slot_ids(roster, "starters"))]
        bench = roster_entries(bench_ids, names)
        h2h_rec = None
        med_rec = None
        if row and "h2h_w" in row:
            h2h_rec = f"{row['h2h_w']}-{row['h2h_l']}" + (f"-{row['h2h_t']}" if row.get("h2h_t") else "")
            if has_median:
                med_rec = f"{row['med_w']}-{row['med_l']}" + (f"-{row['med_t']}" if row.get("med_t") else "")
        teams.append({
            "roster_id": rid,
            "label": team_label(user, rid),
            "record": record_text(row) if row else None,
            "wins": int(row["w"]) if row else 0,
            "losses": int(row["l"]) if row else 0,
            "ties": int(row["t"]) if row else 0,
            "h2h_record": h2h_rec,
            "median_record": med_rec,
            "pf": row["pf"] if row else None,
            "starters": starters,
            "bench": bench,
            "reserve_ids": slot_ids(roster, "reserve"),
            "taxi_ids": slot_ids(roster, "taxi"),
            "share": None if shares is None else shares.get(rid),
        })
    teams.sort(key=lambda team: (-(team["wins"] + 0.5 * team["ties"]), -(team["pf"] or 0), team["label"]))
    snap = {
        "league": league,
        "names_loaded": names is not None,
        "teams": teams,
        "mine": mine,
        "shares": shares,
        "share_kind": share_kind,
        "share_note": share_note,
        "champion": champion,
        "league_average_match": has_median,
        "last_scored_leg": last_scored_leg,
    }
    _SNAP_CACHE[ckey] = (now_ts, snap)
    return snap


def _safe_state():
    try:
        state = sleeper_json("/state/nfl")
    except SleeperError:
        return None
    return state if isinstance(state, dict) else None


def context_from(snapshot, link):
    league = snapshot["league"]
    name = str(league.get("name") or "").strip() or "unnamed"
    lines = [f"League: {name} (id {link['league_id']}), season {sleeper_league_season()}"]
    if snapshot["mine"]:
        lines.append("Your roster ids: " + ", ".join(str(rid) for rid in snapshot["mine"]))
    else:
        lines.append("Your Sleeper user is not an owner on this league.")
    if not snapshot["names_loaded"]:
        lines.append("Player names did not load. Ids below are from the roster payload.")
    lines.append("Teams:")
    for team in snapshot["teams"]:
        bits = [f"{team['label']} (roster {team['roster_id']})"]
        if team["record"] is not None and team["pf"] is not None:
            bits.append(f"{team['record']}, {team['pf']:.1f} points")
        lines.append("- " + ", ".join(bits))
        if team["starters"]:
            lines.append("  Starters: " + ", ".join(name for _, name in team["starters"]))
        if team["bench"]:
            lines.append("  Bench: " + ", ".join(name for _, name in team["bench"]))
    text = "\n".join(lines)
    if len(text) > 12000:
        text = text[:12000] + "\nContext truncated."
    return text


def ask_model(question, context):
    key = (os.environ.get("RAZZLE_MODEL_KEY") or "").strip()
    if not key:
        return KEY_MISSING, False
    url = (os.environ.get("RAZZLE_MODEL_URL") or MODEL_URL_DEFAULT).strip()
    model = (os.environ.get("RAZZLE_MODEL_NAME") or MODEL_NAME_DEFAULT).strip()
    payload = json.dumps({
        "model": model,
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": context + "\n\nQuestion:\n" + question},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return "The room could not get a reply.", True
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return "The room sent nothing back.", True
    text = str(content or "").strip()
    if not text:
        return "The room sent nothing back.", True
    return text[:4000], True


def shell_nav(user, active=None, thesis=None):
    def item(href, label, key):
        cls = ' class="nav-on"' if active == key else ""
        return f'<a href="{href}"{cls}>{label}</a>'

    t_name = (thesis.name if thesis else "Razzle Baseline")
    short_model = "Model" if t_name == "Razzle Baseline" else (t_name[:14] + "…" if len(t_name) > 15 else t_name)
    model_btn = f'<button type="button" class="nav-model-btn" data-open-drawer title="Active thesis: {h(t_name)} · Open 8-Lever Instrument">⚙ {h(short_model)}</button>'
    theme_btn = '<button type="button" class="theme-btn" data-theme-toggle title="Toggle Sand / Espresso theme" aria-label="Toggle Sand and Espresso theme">☾</button>'
    search_box = (
        '<div class="rz-picker nav-search" data-player-picker data-picker-mode="navigate">'
        '<input type="search" class="rz-picker-input nav-search-input" autocomplete="off" '
        'placeholder="Find player (/)…" aria-label="Search NFL players">'
        '</div>'
    )
    switch_lbl = "Switch League" if user else "Connect League"
    switch_pill = f'<a href="/connect" class="nav-ghost nav-switch-pill">{switch_lbl}</a>'

    return (
        '<nav class="rooms" aria-label="Rooms">'
        '<div class="room-tabs">'
        + item("/home", "My League", "home")
        + item("/screener/", "Screener", "screener")
        + item("/league-lab", "League Lab", "league-lab")
        + item("/lab", "Compare", "lab")
        + item("/war-room", "War Room", "war")
        + item("/glossary", "Glossary", "glossary")
        + "</div>"
        '<div class="nav-utils">'
        + search_box
        + model_btn
        + theme_btn
        + switch_pill
        + "</div></nav>"
    )


def freshness_summary_text():
    try:
        from razzle.stats_sync import get_stats_freshness

        f = get_stats_freshness()
        wk = int(f.get("maxWeek") or 13)
        ssn = int(f.get("season") or 2026)
        return f"{ssn} Stats through W{wk} · Injuries synced live"
    except Exception:
        return "2026 Stats through W13 · Injuries synced live"


def render_multi_league_bar(choices, link, return_to="/home"):
    """Instant 1-click league switcher bar when a Sleeper account has 2+ leagues."""
    if not choices or len(choices) < 2:
        return ""
    active_id = str((link or {}).get("league_id") or "")
    pills = []
    for ch in choices:
        lid = str(ch.get("league_id") or "")
        is_on = lid == active_id
        pills.append(
            '<form method="post" action="/sleeper/league" style="margin:0;">'
            f'<input type="hidden" name="league_id" value="{h(lid)}">'
            f'<input type="hidden" name="return_to" value="{h(return_to)}">'
            f'<button type="submit" class="league-pill{" on" if is_on else ""}">{h(ch.get("name") or lid)}</button>'
            "</form>"
        )
    return (
        '<div class="multi-league-bar" aria-label="Switch Sleeper league">'
        '<span class="multi-league-lbl">Your Leagues</span>'
        + "".join(pills)
        + "</div>"
    )


def thesis_summary_for_universe(thesis, val_u=None):
    if isinstance(val_u, dict) and val_u.get("thesis"):
        return list(val_u["thesis"])
    raw = thesis.active_summary() if thesis else ["Razzle Baseline (5y DCF · 15% discount)"]
    mode = str((val_u or {}).get("mode") or (thesis.mode if thesis else "dynasty")).lower()
    if mode == "redraft":
        cleaned = [s for s in raw if "5y DCF" not in s and "Forever" not in s and "Win-Now" not in s]
        return ["Redraft ROS (W14–W17)"] + cleaned if cleaned else ["Redraft ROS (W14–W17 · Empirical VORP)"]
    return raw


def layout(title, body, *, user=None, war=False, active=None, tagline=None, page="", extra_head="", extra_scripts="", thesis=None, return_to="/home"):
    from razzle.thesis import UserThesis
    from razzle.views import render_model_drawer

    th = thesis or UserThesis()
    logo_href = "/"
    body_class = " ".join(part for part in (page, "war" if war else "") if part)
    tagline_html = f'<p class="page-kicker">{h(tagline)}</p>' if tagline else ""
    doc_title = f"{title} · Razzle" if title != "Razzle" else "Razzle"
    drawer_html = render_model_drawer(th, h, return_to=return_to)
    fresh_txt = freshness_summary_text()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(doc_title)}</title>
<link rel="icon" href="/favicon.ico" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600&family=Luckiest+Guy&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/design/tokens.css">
<link rel="stylesheet" href="/shell.css">
{extra_head}
</head>
<body class="{h(body_class)}">
<header class="top-bar">
  <a class="logo" href="{logo_href}" aria-label="Razzle home">
    <span class="logo-mark" aria-hidden="true">&#x1F42F;</span>
    <span class="logo-text">Razzle</span>
  </a>
  {shell_nav(user, active, th)}
</header>
<main>
{tagline_html}
{body}
<footer class="page-footer-row">
  <span class="freshness-bar"><span class="freshness-dot" aria-hidden="true"></span>{h(fresh_txt)}</span>
  <span class="watermark">razzle.lol — let's razzle dazzle em baby</span>
</footer>
</main>
{drawer_html}
<script src="/design/razzle.js"></script>
{extra_scripts}
</body>
</html>
"""


def render_connect_hero(
    *,
    next_path="/home",
    heading="Connect Your Sleeper League",
    subtitle="Enter your Sleeper username — no account or password required.",
    error=None,
    current_league="",
):
    err_html = f'<p class="error" style="margin:0 0 12px;">{h(error)}</p>' if error else ""
    cur_html = (
        f'<p class="meta-sm" style="margin:0 0 12px;">Currently viewing: <strong>{h(current_league)}</strong> — switch anytime below.</p>'
        if current_league
        else ""
    )
    return f"""
<section class="connect-hero-card card stripe-orange">
  <p class="connect-kicker">Instant Sleeper Sync · Zero Password Wall</p>
  <h1 class="connect-title">{h(heading)}</h1>
  <p class="connect-sub">{h(subtitle)}</p>
  {cur_html}
  {err_html}
  <form method="post" action="/guest/connect" class="connect-form-row">
    <input type="hidden" name="next" value="{h(next_path)}">
    <label for="connect-sleeper-user" class="sr-only">Sleeper username</label>
    <input id="connect-sleeper-user" name="username" type="text" class="connect-input" autocomplete="off"
           placeholder="Your Sleeper username (e.g. leshk12)" required>
    <button type="submit" class="primary">Connect League →</button>
  </form>
  <div class="connect-divider"><span>or launch a live league in 1 click</span></div>
  <div class="connect-demos">
    <form method="post" action="/guest/connect">
      <input type="hidden" name="username" value="leshk12">
      <input type="hidden" name="next" value="{h(next_path)}">
      <button type="submit" class="connect-demo-btn">
        <strong>TheRealNFL</strong>
        <span>Dynasty Median · leshk12</span>
      </button>
    </form>
    <form method="post" action="/guest/connect">
      <input type="hidden" name="username" value="gwyontanamobay">
      <input type="hidden" name="next" value="{h(next_path)}">
      <button type="submit" class="connect-demo-btn">
        <strong>THE HIREMATH OPEN</strong>
        <span>Redraft 1QB · gwyontanamobay</span>
      </button>
    </form>
  </div>
  <p class="meta-sm" style="margin:18px 0 0;">
    Or explore without a league: <a href="/screener/">Forever-Free Screener</a> · <a href="/lab">Compare Players</a> · <a href="/glossary">Plain-English Glossary</a>
  </p>
</section>
"""


def page_connect(*, next_path="/home", active="home", title="Connect League", war=False, error=None, user=None, thesis=None, current_league=""):
    heading = "Enter the War Room" if active == "war" else "Connect Your Sleeper League"
    subtitle = (
        "Enter your Sleeper username so Razzle's six specialists already know your roster, scoring rules, and rivals — no password required."
        if active == "war"
        else "Enter your Sleeper username — no account or password required. Your rosters, scoring rules, and playoff odds load automatically."
    )
    body = render_connect_hero(
        next_path=next_path,
        heading=heading,
        subtitle=subtitle,
        error=error,
        current_league=current_league,
    )
    return layout(
        title,
        body,
        user=user,
        war=war,
        active=active,
        page="page-connect",
        thesis=thesis,
        return_to=next_path,
    )


def page_auth(error=None):
    err = f'<p class="error">{h(error)}</p>' if error else ""
    body = f"""
{err}
<div class="grid">
  <section class="card">
    <p class="kicker">Sign in</p>
    <form method="post" action="/login">
      <label for="login-email">Email</label>
      <input id="login-email" name="email" type="email" autocomplete="username" required>
      <label for="login-password">Password</label>
      <input id="login-password" name="password" type="password" autocomplete="current-password" required>
      <div class="row"><button class="primary" type="submit">Sign in</button></div>
    </form>
  </section>
  <section class="card">
    <p class="kicker">Register</p>
    <form method="post" action="/register">
      <label for="reg-email">Email</label>
      <input id="reg-email" name="email" type="email" autocomplete="username" required>
      <label for="reg-password">Password</label>
      <input id="reg-password" name="password" type="password" autocomplete="new-password" required>
      <div class="row"><button class="primary" type="submit">Create account</button></div>
    </form>
  </section>
</div>
<p class="aside">Open instruments (no login required): <a href="/screener/">Screener</a> · <a href="/lab">Comparison Lab</a> · <a href="/trade">Trade Sandbox</a></p>
<section class="card stripe-green" style="margin-top:16px;">
  <p class="kicker">Instant Live Walkthrough (Connect Sleeper Directly)</p>
  <p class="sheet-note">Jump straight into the full Portfolio Desk, Monte Carlo odds, and 6-staff War Room with a live Sleeper league:</p>
  <div class="quick-connect-row">
    <form method="post" action="/guest/connect"><input type="hidden" name="username" value="leshk12"><button class="primary" type="submit">Launch Dynasty (leshk12 · TheRealNFL)</button></form>
    <form method="post" action="/guest/connect"><input type="hidden" name="username" value="gwyontanamobay"><button class="btn-export" type="submit">Launch Redraft (gwyontanamobay · THE HIREMATH OPEN)</button></form>
  </div>
</section>
"""
    return layout(
        "Sign in",
        body,
        user=None,
        active="signin",
        tagline="Quantify your gut. Open fantasy valuation instrument.",
    )


def render_engine_odds_hero(engine_result, thesis_form=None):
    """Four-team sandbox title odds (valuation engine)."""
    bits = [
        '<section class="home-hero card stripe-orange">',
        '<p class="kicker">Championship odds (sandbox)</p>',
    ]
    if engine_result is None or not engine_result.simulation:
        bits.append(f'<p class="hero-missing">{h(ODDS_MISSING)}</p>')
        bits.append("</section>")
        return "".join(bits)
    sim = engine_result.simulation
    pct = 100.0 * sim.thesis_wins / sim.draws
    bits.append(
        f'<p class="hero-number" aria-label="Sandbox title odds">{pct:.1f}'
        '<span class="hero-unit">%</span></p>'
    )
    bits.append(f'<p class="hero-note">{h(ENGINE_NOTE)}</p>')
    contrib = sim.contribution_pp
    bits.append(
        f'<p class="hero-note">Title-odds edge vs replacement at the playoff slot: '
        f'<strong>{h(f"{contrib:+.1f}")}</strong> pp (paired SE {sim.paired_se_pp:.2f} pp).</p>'
    )
    shares = sim.title_shares
    bits.append(
        '<p class="hero-note">Sim shares — You '
        f'{shares.get("you", 0)}/{sim.draws}, A {shares.get("A", 0)}, '
        f'B {shares.get("B", 0)}, C {shares.get("C", 0)}.</p>'
    )
    bits.append(render_odds_builder(thesis_form or {}))
    bits.append("</section>")
    return "".join(bits)


def render_odds_builder(form):
    team = h(form.get("team") or "HOU")
    off = h(form.get("off_z") or "")
    deff = h(form.get("def_z") or "2")
    lean = h(form.get("pass_z") or "")
    gut_team = h(form.get("gut_team") or "")
    gut_week = h(form.get("gut_week") or "5")
    gut_factor = h(form.get("gut_factor") or "Defense")
    gut_strength = h(form.get("gut_strength") or "Very good")
    draws = h(form.get("draws") or "10000")
    return f"""
<section class="odds-builder card">
  <p class="kicker">Formula builder (σ knobs)</p>
  <form method="post" action="/engine/thesis" class="odds-form">
    <div class="odds-grid">
      <label>Team <input name="team" value="{team}" maxlength="3" autocomplete="off"></label>
      <label>Off σ <input name="off_z" value="{off}" inputmode="decimal" autocomplete="off"></label>
      <label>Def σ <input name="def_z" value="{deff}" inputmode="decimal" autocomplete="off"></label>
      <label>Pass-lean σ <input name="pass_z" value="{lean}" inputmode="decimal" autocomplete="off"></label>
      <label>Draws <input name="draws" value="{draws}" inputmode="numeric" autocomplete="off"></label>
    </div>
    <p class="group-label">Gut call</p>
    <div class="odds-grid">
      <label>Team <input name="gut_team" value="{gut_team}" maxlength="3" autocomplete="off"></label>
      <label>Week <input name="gut_week" value="{gut_week}" autocomplete="off" placeholder="4-17 or All"></label>
      <label>Factor
        <select name="gut_factor">
          <option{" selected" if gut_factor == "Offense" else ""}>Offense</option>
          <option{" selected" if gut_factor == "Defense" else ""}>Defense</option>
          <option{" selected" if gut_factor == "Pass lean" else ""}>Pass lean</option>
        </select>
      </label>
      <label>Strength
        <select name="gut_strength">
          {''.join(f'<option{" selected" if gut_strength == label else ""}>{h(label)}</option>' for label in (
            "Very bad", "Bad", "Slightly worse", "Neutral", "Good", "Very good"
          ))}
        </select>
      </label>
    </div>
    <div class="row"><button class="primary" type="submit">Recompute odds</button></div>
  </form>
</section>
"""


def render_sleeper_share(snapshot, link):
    shares = snapshot.get("shares")
    mine = snapshot.get("mine") or []
    if not shares or not mine:
        return ""
    league_name = str(link.get("league_name") or "") if link else ""
    bits = ['<section class="card stripe-muted">', '<p class="kicker">Sleeper thin read</p>']
    if league_name:
        bits.append(f'<p class="league-pill">{h(league_name)}</p>')
    if any(rid not in shares for rid in mine):
        return ""
    if len(mine) == 1:
        bits.append(f'<p class="hero-note">Your roster: <strong>{shares[mine[0]]:.1f}%</strong> championship share (not simulated).</p>')
    else:
        roster_bits = [f"Roster {rid}: {shares[rid]:.1f}%" for rid in mine]
        bits.append(f'<p class="hero-note">{h(" · ".join(roster_bits))}</p>')
    if snapshot.get("share_note"):
        bits.append(f'<p class="hero-note">{h(snapshot["share_note"])}</p>')
    bits.append("</section>")
    return "".join(bits)


def render_roster_slot(entry):
    pid, name = roster_entry_parts(entry)
    pos = pos_for_roster_entry(pid, name)
    pos_html = ""
    if pos:
        pos_html = f'<span class="pos {h(pos)}">{h(pos)}</span>'
    if name.startswith("id "):
        return f'<li class="roster-row">{pos_html}<span class="roster-id">{h(name)}</span></li>'
    if pid:
        url = "/player?sleeper=" + urllib.parse.quote(str(pid))
    else:
        url = "/player?name=" + urllib.parse.quote(name)
    stripe = f" stripe-{pos.lower()}" if pos else ""
    return (
        f'<li class="roster-row{stripe}">{pos_html}'
        f'<a class="roster-name" href="{h(url)}">{h(name)}</a></li>'
    )


def render_roster_panel(team):
    starters = team.get("starters") or []
    bench = team.get("bench") or []
    if not starters and not bench:
        return ""
    starter_html = "".join(render_roster_slot(entry) for entry in starters)
    bench_html = "".join(render_roster_slot(entry) for entry in bench)
    return (
        '<section class="roster-board card">'
        f'<p class="kicker">Your roster · {h(team["label"])}</p>'
        '<div class="roster-groups">'
        '<div class="roster-group starters">'
        '<p class="group-label">Starters</p>'
        f'<ul class="roster">{starter_html or "<li class=\"roster-empty\">No starters listed.</li>"}</ul>'
        "</div>"
        '<div class="roster-group bench">'
        '<p class="group-label">Bench</p>'
        f'<ul class="roster">{bench_html or "<li class=\"roster-empty\">Bench is empty.</li>"}</ul>'
        "</div>"
        "</div></section>"
    )


def render_standings(snapshot):
    mine = set(snapshot.get("mine") or [])
    teams = list(snapshot.get("teams") or [])
    if not teams:
        return ""
    show_share = snapshot.get("shares") is not None
    teams_ranked = sorted(
        teams,
        key=lambda team: (-(team.get("wins") or 0) - 0.5 * (team.get("ties") or 0), -(team.get("pf") or 0), team.get("label") or ""),
    )
    rows = []
    for rank, team in enumerate(teams_ranked, start=1):
        rec = team["record"] if team.get("record") is not None else "—"
        if snapshot.get("league_average_match") and team.get("h2h_record") and team.get("median_record"):
            rec_html = f'{h(rec)}<br><small style="color:var(--ink-light);">{h(team["h2h_record"])} H2H · {h(team["median_record"])} Med</small>'
        else:
            rec_html = h(rec)
        pf = f"{team['pf']:.1f}" if team.get("pf") is not None else "—"
        share = f"{team['share']:.1f}%" if team.get("share") is not None else "—"
        mine_cls = " mine" if team.get("roster_id") in mine else ""
        rank_cls = " rank-1" if rank == 1 else (" rank-2" if rank == 2 else (" rank-3" if rank == 3 else ""))
        share_cell = f'<td class="num">{h(share)}</td>' if show_share else ""
        rows.append(
            f'<tr class="{mine_cls.strip()}{rank_cls}">'
            f'<td class="rank">{rank}</td>'
            f'<td class="team">{h(team.get("label") or "")}</td>'
            f'<td class="num">{rec_html}</td>'
            f'<td class="num">{h(pf)}</td>'
            f"{share_cell}</tr>"
        )
    head_share = '<th scope="col">Share</th>' if show_share else ""
    return (
        '<section class="standings-board card">'
        '<p class="kicker">Standings</p>'
        '<div class="standings-wrap">'
        '<table class="standings">'
        "<thead><tr>"
        '<th scope="col" class="rank">#</th>'
        '<th scope="col">Team</th>'
        '<th scope="col">Record</th>'
        '<th scope="col">PF</th>'
        f"{head_share}"
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div></section>"
    )


def roster_entries(pids, names):
    lines = []
    for pid in pids:
        if names is None:
            lines.append((None, f"id {pid} (player file did not load)"))
            continue
        name = names.get(str(pid))
        if name:
            lines.append((str(pid), name))
        else:
            lines.append((str(pid), f"id {pid} (name not on the player file)"))
    return lines


def page_home(user, link, choices, snapshot, error=None, engine_result=None, thesis_form=None, *, thesis=None, league_intel=None, val_universe=None):
    from razzle.thesis import THESIS_PRESETS, UserThesis
    from razzle.views import render_portfolio_desk

    th = thesis or UserThesis()
    err = f'<p class="error">{h(error)}</p>' if error else ""
    league_saved = bool(link and link.get("league_id"))
    setup_open = "" if league_saved else " open"
    saved_line = ""
    if link and link.get("username"):
        saved_line = f'<p class="saved-line">Sleeper <strong>{h(link["username"])}</strong>'
        if link.get("league_name"):
            saved_line += f' · league <strong>{h(link["league_name"])}</strong>'
        saved_line += "</p>"
    choice_html = ""
    if choices:
        items = []
        for choice in choices:
            on = link and link.get("league_id") == choice["league_id"]
            items.append(
                '<li class="' + ("on" if on else "") + '"><span>' + h(choice["name"]) + "</span>"
                '<form method="post" action="/sleeper/league">'
                '<input type="hidden" name="league_id" value="' + h(choice["league_id"]) + '">'
                "<button type=\"submit\">Save</button></form></li>"
            )
        choice_html = '<ul class="league-list">' + "".join(items) + "</ul>"
    season = sleeper_league_season()
    form = f"""
<form method="post" action="/sleeper/lookup">
  <label for="username">Sleeper username</label>
  <input id="username" name="username" autocomplete="off" placeholder="e.g. leshk12 or gwyontanamobay" required>
  <div class="row"><button class="primary" type="submit">Pull {h(str(season))} leagues</button></div>
</form>
<div class="quick-connect-row">
  <form method="post" action="/sleeper/lookup"><input type="hidden" name="username" value="leshk12"><input type="hidden" name="auto_select" value="1"><button type="submit" class="btn-export">Switch to Dynasty (leshk12)</button></form>
  <form method="post" action="/sleeper/lookup"><input type="hidden" name="username" value="gwyontanamobay"><input type="hidden" name="auto_select" value="1"><button type="submit" class="btn-export">Switch to Redraft (gwyontanamobay)</button></form>
</div>
"""
    setup = (
        f'<details class="setup-panel card"{setup_open}>'
        '<summary class="setup-summary">League setup &amp; quick switch</summary>'
        '<div class="setup-body">'
        + saved_line
        + form
        + choice_html
        + "</div></details>"
    )

    multi_bar = render_multi_league_bar(choices, link, return_to="/home")
    if league_intel:
        main_blocks = multi_bar + render_portfolio_desk(league_intel, th, h)
    else:
        quick_presets = "".join(
            f'<button type="submit" name="preset" value="{h(k)}" class="preset-chip{" on" if th.name == p.name else ""}">{h(p.name)}</button>'
            for k, p in list(THESIS_PRESETS.items())[:6]
        )
        ribbon = (
            '<form method="post" action="/engine/thesis" class="cockpit-ribbon card">'
            '<input type="hidden" name="return_to" value="/home">'
            '<span class="ribbon-label">Model:</span>'
            f'<div class="ribbon-presets">{quick_presets}</div>'
            '<button type="button" class="btn-export ribbon-tune" data-open-drawer>Tune 8 Levers ⚙</button></form>'
        )
        board_html = ""
        if val_universe:
            top_under = sorted(
                (v for v in (val_universe.get("players") or {}).values() if v.get("mispricingPct") is not None and (v.get("marketValue") or 0) >= 3000),
                key=lambda x: -(x.get("mispricing") or 0),
            )[:10]
            trows = "".join(
                f'<tr><td><span class="pos {h(p["pos"])}">{h(p["pos"])}</span> '
                f'<a href="/player?gsis={urllib.parse.quote(p["gsisId"])}"><strong>{h(p["name"])}</strong></a></td>'
                f'<td>{h(p["team"])}</td><td class="num"><strong>{p["intrinsicValue"]:,}</strong></td>'
                f'<td class="num">{p["marketValue"]:,}</td>'
                f'<td class="num"><span class="edge-pill edge-pos">{p["mispricingPct"]:+.1f}%</span></td></tr>'
                for p in top_under
            )
            board_html = (
                '<section class="card"><p class="kicker">Biggest Football Field Discounts (Your DCF vs Precedent Market)</p>'
                '<table class="standings ledger-clean"><thead><tr><th>Player</th><th>Team</th><th class="num">Your DCF</th>'
                f'<th class="num">Market</th><th class="num">Edge</th></tr></thead><tbody>{trows}</tbody></table></section>'
            )
        main_blocks = multi_bar + ribbon + board_html

    body = "\n".join([
        err,
        '<div class="home-layout">',
        main_blocks,
        setup,
        "</div>",
    ])
    return layout("Home", body, user=user, active="home", page="page-home", thesis=th, return_to="/home")


NFL_STAT_FIELDS = [
    ("pos", "Pos"),
    ("team", "Team"),
    ("age", "Age"),
    ("gp", "GP"),
    ("ppr", "PPR"),
    ("ppg", "PPG"),
    ("py", "Pass Yds"),
    ("ptd", "Pass TD"),
    ("ry", "Rush Yds"),
    ("rtd", "Rush TD"),
    ("rec", "REC"),
    ("rey", "Rec Yds"),
    ("retd", "Rec TD"),
    ("tgt", "TGT"),
    ("td", "TD"),
]

COLLEGE_STAT_FIELDS = [
    ("pos", "Pos"),
    ("team", "Team"),
    ("conference", "Conference"),
    ("gp", "GP"),
    ("py", "Pass Yds"),
    ("ptd", "Pass TD"),
    ("ry", "Rush Yds"),
    ("rtd", "Rush TD"),
    ("rey", "Rec Yds"),
    ("retd", "Rec TD"),
    ("ty", "Total Yds"),
    ("td", "Total TD"),
]


def source_label(url):
    text = str(url or "")
    if "nflverse" in text and "stats_player" in text:
        return "nflverse player stats (regular season)"
    if "espn_cfb" in text or "sportsdataverse" in text:
        return "ESPN college play stats (sportsdataverse)"
    if text:
        return "Published data file"
    return ""


def labeled_source_for_season(season, url):
    if not url:
        return ""
    label = source_label(url)
    safe = h(url)
    prefix = f"{h(season)} · " if season else ""
    return (
        f'<p class="source-line">{prefix}Source: '
        f'<a href="{safe}">{h(label)}</a></p>'
    )


def labeled_sources(urls):
    if not urls:
        return ""
    if isinstance(urls, str):
        return labeled_source_for_season("", urls)
    lines = ['<p class="source-line">Sources:</p><ul class="roster">']
    for url in urls:
        label = source_label(url)
        safe = h(url)
        lines.append(f'<li><a href="{safe}">{h(label)}</a></li>')
    lines.append("</ul>")
    return "".join(lines)


def stat_rows(player, fields):
    pos = player.get("pos") or ""
    rows = []
    for key, label in fields:
        if key not in player or player[key] is None or player[key] == "":
            continue
        value = player[key]
        if isinstance(value, float):
            shown = f"{value:.1f}"
        else:
            shown = str(value)
        if key == "pos":
            shown_html = f'<span class="pos {h(pos)}">{h(shown)}</span>'
        else:
            shown_html = h(shown)
        rows.append(f"<tr><th>{h(label)}</th><td>{shown_html}</td></tr>")
    return rows


def stat_label(key):
    for field_key, label in NFL_STAT_FIELDS:
        if field_key == key:
            return label
    return key.upper()


def render_stat_grid(player, pos):
    keys = POS_NFL_STATS.get(pos, POS_NFL_STATS["WR"])
    cells = []
    for key in keys:
        if key not in player or player[key] is None or player[key] == "":
            continue
        value = player[key]
        if isinstance(value, float):
            shown = f"{value:.1f}"
        else:
            shown = str(value)
        cells.append(
            f'<div class="stat-cell"><span class="label">{h(stat_label(key))}</span>'
            f'<span class="value">{h(shown)}</span></div>'
        )
    if not cells:
        return ""
    return '<div class="stat-grid">' + "".join(cells) + "</div>"


def render_engine_tear_block(gsis, season):
    row = engine_players_index().get(gsis)
    if not row:
        return (
            '<p class="tear-verdict">Valuation engine has no row for this player yet. '
            f'{sample_badge()}</p>'
        )
    wk = load_engine_snapshot().get("meta", {}).get("projectionWeek", 4)
    lines = [
        '<div class="stat-grid engine-grid">',
        f'<div class="stat-cell"><span class="label">Proj W{wk}</span>'
        f'<span class="value">{h(f"{row["proj"]:.1f}")}</span></div>',
        f'<div class="stat-cell"><span class="label">Weekly SD</span>'
        f'<span class="value">{h(f"{row["sd"]:.1f}")}</span></div>',
        f'<div class="stat-cell"><span class="label">ROS value</span>'
        f'<span class="value">{h(f"{row["ros"]:.1f}")}</span></div>',
        f'<div class="stat-cell"><span class="label">Title odds Δ</span>'
        f'<span class="value">{h(f"{row["titleOddsPp"]:+.1f}")} pp</span></div>',
        "</div>",
        f'<p class="tear-verdict">Engine projection (PPR, week {wk}): '
        f'<strong>{row["proj"]:.1f}</strong> pts, σ {row["sd"]:.1f}. '
        f'Rest-of-season weighted value <strong>{row["ros"]:.1f}</strong>. '
        f'Title-odds impact vs replacement <strong>{row["titleOddsPp"]:+.1f} pp</strong>.</p>',
    ]
    return "".join(lines)


def render_nfl_stat_card(player, season, source):
    pos = player.get("pos") or "WR"
    team = player.get("team") or ""
    age = player.get("age")
    meta_bits = [bit for bit in (team, f"Age {age}" if age is not None else "") if bit]
    verdict = SAMPLE_VERDICT.get(pos, SAMPLE_VERDICT["WR"])
    stripe = f" card-pos-{pos}" if pos in POS_NFL_STATS else ""
    gsis = player.get("gsisId") or ""
    engine_html = render_engine_tear_block(gsis, season) if gsis else ""
    return (
        f'<section class="card card-stripe{stripe}">'
        '<div class="tear-head">'
        f'<p class="player-name">{h(player.get("name"))}</p>'
        f'<span class="pos {h(pos)}">{h(pos)}</span>'
        f'<span class="tear-meta">{h(" · ".join(meta_bits))}</span>'
        "</div>"
        + engine_html
        + f'<p class="tear-leverage">{h(SAMPLE_LEVERAGE)} <span class="sample-badge">Sample</span></p>'
        + render_stat_grid(player, pos)
        + labeled_source_for_season(f"{season} NFL regular season", source)
        + "</section>"
    )


def render_college_stat_card(player, season, sources):
    rows = stat_rows(player, COLLEGE_STAT_FIELDS)
    return (
        "<section class=\"card\">"
        f"<p class=\"player-name\">{h(player.get('name'))}</p>"
        f"<table>{''.join(rows)}</table>"
        f"<p class=\"aside\">{h(season)} college season totals.</p>"
        + labeled_sources(sources)
        + "</section>"
    )


def render_empty_card(title, lines):
    body = "".join(f"<p>{h(line)}</p>" for line in lines)
    return f"<section class=\"card\"><p class=\"player-name\">{h(title)}</p>{body}</section>"


def missing_nfl_season_message(want):
    built = sorted(nfl_catalog_years())
    if built:
        span = f"{built[0]}–{built[-1]}"
        newest = built[-1]
        return (
            f"No NFL screener file for the {want} season is in this build. "
            f"Published nflverse regular-season stats on disk run {span}. "
            f"Newest season: {newest}."
        )
    return (
        f"No NFL screener file for the {want} season is in this build. "
        "No nflverse seasons downloaded yet."
    )


def _engine_summary_for_gsis(gsis: str):
    row = engine_players_index().get(gsis)
    if not row:
        return None
    full = engine_players_index()
    return {**row, "__full_index__": full}


def load_nfl_weeks(year):
    year = int(year)
    if year in _NFL_WEEK_PACKS:
        return _NFL_WEEK_PACKS[year]
    path = ROOT / "screener" / "data" / "nfl" / f"{year}-weeks.json"
    if not path.is_file():
        _NFL_WEEK_PACKS[year] = None
        return None
    with path.open(encoding="utf-8") as handle:
        pack = json.load(handle)
    _NFL_WEEK_PACKS[year] = pack
    return pack


def _week_pack_loader(year):
    def loader(y):
        if y != year:
            return None
        return load_nfl_weeks(y)
    return loader


def _render_skill_tear_sheet(
    player,
    season,
    source,
    *,
    sleeper_id="",
    sleeper_rec=None,
    league_snapshot=None,
    val_universe=None,
    league_intel=None,
    thesis=None,
    view_mode="sheet",
    session_key="",
):
    from razzle.intel import compute_team_ripples, get_player_intel_summary, get_poller_status
    from razzle.player_sheet import build_nfl_skill_context, render_tear_sheet
    from razzle.staff import player_desk_notes

    gsis = player.get("gsisId") or ""
    try:
        sidx = load_sleeper_index()
    except SleeperError:
        sidx = None

    val_row = (val_universe.get("players") or {}).get(gsis) if (val_universe and gsis) else None
    val_mode = str((val_universe or {}).get("mode") or (thesis.mode if thesis else "dynasty"))
    intel_summary = get_player_intel_summary(gsis, session_key=session_key) if gsis else {}
    team_ripples = compute_team_ripples(gsis, (val_universe or {}).get("players") or {}) if (gsis and val_universe) else []
    poller_status = get_poller_status()

    in_league_trades = []
    if league_intel and (gsis or sleeper_id):
        for tr in league_intel.get("precedentTrades") or []:
            if (gsis and gsis in (tr.get("gsisIds") or [])) or (sleeper_id and str(sleeper_id) in (tr.get("sleeperIds") or [])):
                in_league_trades.append(tr)

    active_nudge = 0.0
    thesis_summary = thesis_summary_for_universe(thesis, val_universe)
    if thesis is not None and gsis and gsis in thesis.player_nudges:
        active_nudge = float(thesis.player_nudges[gsis].get("boost_pct") or 0.0)

    ctx = build_nfl_skill_context(
        gsis=gsis,
        season=season,
        name=player.get("name") or "",
        pos=player.get("pos") or "",
        team=player.get("team") or "",
        season_player=player,
        source=source,
        engine_summary=_engine_summary_for_gsis(gsis) if gsis else None,
        valuation=val_row,
        in_league_trades=in_league_trades,
        active_nudge_pct=active_nudge,
        thesis_summary=thesis_summary,
        sleeper_id=sleeper_id,
        sleeper_rec=sleeper_rec,
        league_snapshot=league_snapshot,
        sleeper_index=sidx,
        intel_summary=intel_summary,
        team_ripples=team_ripples,
        poller_status=poller_status,
        val_mode=val_mode,
        view_mode=view_mode,
        load_pack=load_nfl_pack,
        catalog_years=nfl_catalog_years(),
        week_pack_loader=_week_pack_loader(season),
    )
    ctx.staff_notes = player_desk_notes(val_row, ctx.bio, ctx.league_owners, league_intel)
    return render_tear_sheet(ctx, h, sample_badge())


def page_player(query, user=None, *, thesis=None, val_universe=None, league_snapshot=None, league_intel=None, session_key=""):
    from razzle.player_sheet import (
        render_college_tear,
        render_sparse_card,
    )

    sleeper_id = (query.get("sleeper") or "").strip()
    cid = (query.get("cid") or "").strip()
    season_q = (query.get("season") or "").strip()
    legacy_name = (query.get("name") or "").strip()
    view_mode = (query.get("view") or "sheet").strip().lower()
    stats_season, stats_on_disk = nfl_stats_season()
    inner = ""
    if league_snapshot is None and user:
        link = get_link(user["id"])
        if link and link.get("league_id"):
            try:
                league_snapshot = build_snapshot(link)
            except (SleeperError, OSError, ValueError, TypeError, KeyError):
                league_snapshot = None

    if sleeper_id:
        try:
            index = load_sleeper_index()
        except SleeperError:
            index = None
        rec = (index or {}).get(str(sleeper_id))
        if not rec:
            inner = "<p>That player is not on the Sleeper NFL player file.</p>"
        else:
            title = rec["name"]
            pos = rec.get("position") or ""
            team = rec.get("team") or ""
            header_bits = [bit for bit in (pos, team) if bit]
            if pos in ("DEF", "K"):
                inner = render_sparse_card(
                    title,
                    [
                        " · ".join(header_bits) if header_bits else ("Team defense" if pos == "DEF" else "Kicker"),
                        "The NFL screener only includes QB, RB, WR, and TE counting stats from nflverse. "
                        + (
                            "Team defense scoring is not in that source."
                            if pos == "DEF"
                            else "Kicker scoring is not in that source."
                        ),
                    ],
                    h,
                )
            elif pos in NFL_SKILL:
                if not stats_on_disk:
                    inner = render_empty_card(title, [missing_nfl_season_message(stats_season)])
                else:
                    from razzle.intel import resolve_gsis

                    gsis = rec.get("gsis_id") or resolve_gsis("", title, pos) or ""
                    pack = load_nfl_pack(stats_season)
                    source = (pack or {}).get("source") or ""
                    player = nfl_by_gsis(stats_season).get(gsis) if gsis else None
                    if not player and gsis and val_universe and gsis in (val_universe.get("players") or {}):
                        vstub = val_universe["players"][gsis]
                        player = {
                            "gsisId": gsis,
                            "name": vstub.get("name") or title,
                            "pos": vstub.get("pos") or pos,
                            "team": vstub.get("team") or team,
                        }
                    if player:
                        inner = _render_skill_tear_sheet(
                            player,
                            stats_season,
                            source,
                            sleeper_id=sleeper_id,
                            sleeper_rec=rec,
                            league_snapshot=league_snapshot,
                            val_universe=val_universe,
                            league_intel=league_intel,
                            thesis=thesis,
                            view_mode=view_mode,
                            session_key=session_key,
                        )
                    elif not gsis:
                        inner = render_empty_card(
                            title,
                            [
                                " · ".join(header_bits) if header_bits else "",
                                "Sleeper has no nflverse player id for this roster slot, so there is no stat join.",
                            ],
                        )
                    else:
                        inner = render_empty_card(
                            title,
                            [
                                " · ".join(header_bits) if header_bits else "",
                                f"No published {stats_season} regular-season skill stats for this player in nflverse yet. "
                                "Blank where the source has no row — nothing invented here.",
                            ],
                        )
            else:
                inner = render_empty_card(
                    title,
                    [
                        " · ".join(header_bits) if header_bits else pos or "Player",
                        "No screener stats for this position in the published sources.",
                    ],
                )
    elif (query.get("gsis") or "").strip():
        gsis = normalize_gsis(query.get("gsis"))
        try:
            year = int(season_q) if season_q else stats_season
        except (TypeError, ValueError):
            year = stats_season
        if year not in nfl_catalog_years():
            inner = render_empty_card(
                gsis,
                [missing_nfl_season_message(year)],
            )
        else:
            pack = load_nfl_pack(year)
            source = (pack or {}).get("source") or ""
            player = nfl_by_gsis(year).get(gsis)
            if player:
                inner = _render_skill_tear_sheet(
                    player,
                    year,
                    source,
                    league_snapshot=league_snapshot,
                    val_universe=val_universe,
                    league_intel=league_intel,
                    thesis=thesis,
                    view_mode=view_mode,
                    session_key=session_key,
                )
            else:
                meta = load_engine_snapshot()
                eng = (meta.get("players") or {}).get(gsis)
                if eng or (val_universe and gsis in (val_universe.get("players") or {})):
                    vstub = (val_universe.get("players") or {}).get(gsis) or eng or {}
                    stub = {
                        "gsisId": gsis,
                        "name": vstub.get("name") or gsis,
                        "pos": vstub.get("pos") or "",
                        "team": vstub.get("team") or "",
                    }
                    inner = _render_skill_tear_sheet(
                        stub,
                        year,
                        source,
                        league_snapshot=league_snapshot,
                        val_universe=val_universe,
                        league_intel=league_intel,
                        thesis=thesis,
                        view_mode=view_mode,
                        session_key=session_key,
                    )
                else:
                    inner = render_empty_card(
                        gsis,
                        [
                            f"No published {year} regular-season skill stats for nflverse id {gsis}.",
                            "Blank where the source has no row — nothing invented here.",
                        ],
                    )
    elif cid:
        try:
            year = int(season_q) if season_q else int(load_catalog().get("college", {}).get("defaultSeason") or 0)
        except (TypeError, ValueError):
            year = 0
        if year <= 0:
            inner = "<p>Pick a college season from the screener.</p>"
        elif year not in (load_catalog().get("college", {}).get("seasons") or []):
            inner = render_empty_card(
                "College player",
                [f"No college screener file for {year} is in this build."],
            )
        else:
            pack = load_college_pack(year)
            player = find_college_player(year, cid)
            if player:
                from razzle.player_data import PlayerSheetContext
                from razzle.player_sheet import render_college_tear

                ctx = PlayerSheetContext(
                    kind="college",
                    name=player.get("name") or "College player",
                    pos=player.get("pos") or "",
                    team=player.get("team") or "",
                    season=year,
                    season_stats=player,
                    source_url=((pack or {}).get("source") or [""])[0] if isinstance((pack or {}).get("source"), list) else (pack or {}).get("source") or "",
                )
                inner = render_college_tear(ctx, h, sample_badge())
            else:
                inner = render_empty_card(
                    "College player",
                    [
                        f"No row for player id {cid} in the {year} college screener file.",
                        "Blank where the source has no row — nothing invented here.",
                    ],
                )
    elif legacy_name:
        if not stats_on_disk:
            inner = render_empty_card(legacy_name, [missing_nfl_season_message(stats_season)])
        else:
            found, pack = find_players_by_name(legacy_name, stats_season)
            if not found:
                inner = render_empty_card(
                    legacy_name,
                    [
                        f"No published {stats_season} regular-season skill stats under this name in nflverse.",
                        "Try opening the player from your roster or the screener so Sleeper ids can join the file.",
                    ],
                )
            else:
                source = (pack or {}).get("source") or ""
                inner = "".join(
                    _render_skill_tear_sheet(
                        player,
                        stats_season,
                        source,
                        league_snapshot=league_snapshot,
                        val_universe=val_universe,
                        league_intel=league_intel,
                        thesis=thesis,
                        view_mode=view_mode,
                        session_key=session_key,
                    )
                    for player in found
                )
    else:
        inner = "<p>Open a player from the screener or your roster.</p>"

    body = inner + '<p class="back-link"><a href="/screener/">← Screener</a></p>'
    ret = "/player?" + urllib.parse.urlencode(query) if query else "/player"
    return layout(
        "Player",
        body,
        user=user,
        active="player",
        page="page-player",
        extra_head='<link rel="stylesheet" href="/player.css">',
        thesis=thesis,
        return_to=ret,
    )


def war_preview_messages(link, snapshot):
    messages = [
        {
            "staff": "Razzle",
            "tone": "razzle",
            "body": "Film room's open. This is a preview thread — staff voice, sample intel.",
            "sample": True,
            "urgent": False,
        },
        {
            "staff": "Hawkeye",
            "tone": "hawk",
            "body": "Screener's loaded. I'm cross-checking usage before anyone gets cute in trade chat.",
            "sample": True,
            "urgent": False,
        },
    ]
    if link and link.get("league_id") and snapshot:
        mine = set(snapshot.get("mine") or [])
        my_team = next(
            (team for team in snapshot.get("teams") or [] if team.get("roster_id") in mine),
            None,
        )
        if my_team:
            starters = []
            for entry in my_team.get("starters") or []:
                _, name = roster_entry_parts(entry)
                if not str(name).startswith("id "):
                    starters.append(name)
            focus = starters[0] if starters else my_team.get("label")
            messages.append({
                "staff": "Razzle",
                "tone": "razzle",
                "body": f"Heads up — {focus} is your pivot this week. Don't die on the wrong hill.",
                "sample": True,
                "urgent": True,
            })
        else:
            messages.append({
                "staff": "Razzle",
                "tone": "razzle",
                "body": "League's on file. I don't see your roster as an owner yet — fix that in Home setup.",
                "sample": True,
                "urgent": False,
            })
    else:
        messages.append({
            "staff": "Dr. Dolphin",
            "tone": "dolphin",
            "body": "Save a Sleeper league on Home and this thread picks up your roster context.",
            "sample": True,
            "urgent": False,
        })
    messages.append({
        "staff": "Razzle",
        "tone": "razzle",
        "body": "Live replies ship later. For now, read the room and poke the screener.",
        "sample": True,
        "urgent": False,
    })
    return messages


def render_war_bubble(message):
    staff = message.get("staff") or "Staff"
    tone = message.get("tone") or "staff"
    urgent = message.get("urgent")
    sample = message.get("sample")
    badges = []
    if sample:
        badges.append(sample_badge())
    if urgent:
        badges.append('<span class="badge urgent">Urgent</span>')
    badge_html = (" ".join(badges) + " ") if badges else ""
    tone_class = " ".join(h(part) for part in str(tone).split())
    return (
        f'<article class="war-msg {tone_class}{" urgent" if urgent else ""}">'
        f'<p class="war-who">{h(staff)}</p>'
        f'<p class="war-text">{badge_html}{h(message.get("body") or "")}</p>'
        "</article>"
    )


def page_war(user, preview, live_messages=None, banner=None):
    parts = [
        '<div class="war-phone">',
        '<div class="war-phone-notch" aria-hidden="true"></div>',
        '<div class="war-phone-header">',
        '<p class="war-phone-title">War Room</p>',
        '<p class="war-phone-sub">Staff thread · preview</p>',
        "</div>",
        '<div class="war-thread" role="log" aria-live="polite">',
    ]
    if banner:
        parts.append(f'<p class="banner">{h(banner)}</p>')
    for message in preview:
        parts.append(render_war_bubble(message))
    for message in live_messages or []:
        if message.get("role") == "you":
            parts.append(
                '<article class="war-msg you"><p class="war-who">You</p>'
                f'<p class="war-text">{h(message.get("body") or "")}</p></article>'
            )
        elif message.get("body") and message.get("body") != KEY_MISSING:
            parts.append(
                '<article class="war-msg room"><p class="war-who">War Room</p>'
                f'<p class="war-text">{h(message.get("body") or "")}</p></article>'
            )
    parts.extend([
        "</div>",
        '<div class="war-compose-bar">',
        '<div class="war-compose-faux" aria-hidden="true">'
        '<span class="war-compose-placeholder">Message the staff…</span>'
        "</div>",
        "</div>",
        "</div>",
    ])
    return layout("War Room", "\n".join(parts), user=user, war=True, active="war", page="page-war")


def screener_html(user, thesis=None):
    from razzle.thesis import UserThesis
    from razzle.views import render_model_drawer

    th = thesis or UserThesis()
    path = ROOT / "screener" / "index.html"
    template = path.read_text(encoding="utf-8")
    nav = shell_nav(user, active="screener", thesis=th)
    drawer = render_model_drawer(th, h, return_to="/screener/")
    return (
        template.replace("__SHELL_NAV__", nav)
        .replace("__MODEL_DRAWER__", drawer)
        .replace("__FRESHNESS_TEXT__", h(freshness_summary_text()))
    )


def cookies_of(handler):
    jar = {}
    raw = handler.headers.get("Cookie") or ""
    for part in raw.split(";"):
        if "=" in part:
            key, value = part.split("=", 1)
            jar[key.strip()] = value.strip()
    return jar


def current_user(handler):
    token = cookies_of(handler).get("razzle_session")
    if not token or len(token) > 200:
        return None
    with DB() as conn:
        row = conn.execute(
            """
            SELECT users.id, users.email FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token = ?
            """,
            (token,),
        ).fetchone()
    return dict(row) if row else None


def read_form(handler):
    length = int(handler.headers.get("Content-Length") or 0)
    if length < 0 or length > 100_000:
        return None
    raw = handler.rfile.read(length).decode("utf-8", errors="replace")
    parsed = urllib.parse.parse_qs(raw, keep_blank_values=False)
    return {key: values[0] for key, values in parsed.items() if values}


def read_json_body(handler):
    length = int(handler.headers.get("Content-Length") or 0)
    if length < 0 or length > 200_000:
        return None
    raw = handler.rfile.read(length).decode("utf-8", errors="replace")
    try:
        data = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def get_link(user_id):
    with DB() as conn:
        row = conn.execute("SELECT * FROM sleeper_links WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def get_choices(user_id):
    with DB() as conn:
        rows = conn.execute(
            "SELECT league_id, name FROM league_choices WHERE user_id = ? ORDER BY name",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def load_user_thesis(user, handler=None, query=None):
    from razzle.thesis import UserThesis

    if query and query.get("t"):
        shared = UserThesis.from_share_token(query.get("t"))
        if shared is not None:
            return shared
    if user:
        with DB() as conn:
            row = conn.execute("SELECT thesis_json FROM user_theses WHERE user_id = ?", (user["id"],)).fetchone()
        if row and row["thesis_json"]:
            return UserThesis.from_json(row["thesis_json"])
    if handler is not None:
        raw_cookie = cookies_of(handler).get("razzle_thesis")
        if raw_cookie:
            try:
                return UserThesis.from_json(urllib.parse.unquote(raw_cookie))
            except Exception:
                pass
    return UserThesis()


def save_user_thesis(user, thesis):
    if user:
        with DB() as conn:
            conn.execute(
                """
                INSERT INTO user_theses (user_id, thesis_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                  thesis_json = excluded.thesis_json,
                  updated_at = excluded.updated_at
                """,
                (user["id"], thesis.to_json(), now()),
            )


def thesis_cookie_header(thesis):
    val = urllib.parse.quote(thesis.to_json(), safe="")
    return ("Set-Cookie", f"razzle_thesis={val}; SameSite=Lax; Path=/; Max-Age=2592000")


def desk_session_id(handler, *, create=False):
    """Per-visitor session key for isolating manual overrides & tweet drops."""
    if handler is not None:
        raw = cookies_of(handler).get("razzle_desk_sid") or ""
        if re.fullmatch(r"[A-Za-z0-9_\-]{8,80}", raw):
            return raw, []
    if not create:
        return "", []
    sid = secrets.token_urlsafe(24)
    return sid, [("Set-Cookie", f"razzle_desk_sid={sid}; HttpOnly; SameSite=Lax; Path=/; Max-Age=2592000")]


def resolve_user_context(user, handler=None, *, need_intel=False, intel_if_cached=False, query=None):
    """Return (thesis, link, snapshot, scoring, val_universe, league_intel, sidx)."""
    from razzle.intel import get_session_intel_overlay
    from razzle.portfolio import build_league_intelligence, get_cached_league_intelligence
    from razzle.scoring import compile_sleeper_scoring
    from razzle.valuation import compute_valuations

    thesis = load_user_thesis(user, handler, query=query)
    link = get_link(user["id"]) if user else None
    snapshot = None
    scoring = None
    if link and link.get("league_id"):
        try:
            snapshot = build_snapshot(link)
            scoring = compile_sleeper_scoring(snapshot.get("league"))
            thesis.superflex = scoring.is_superflex
        except (SleeperError, OSError, ValueError, TypeError, KeyError):
            snapshot = None
            scoring = None
    try:
        sidx = load_sleeper_index()
    except SleeperError:
        sidx = None

    sid, _ = desk_session_id(handler, create=False)
    session_overlay = get_session_intel_overlay(sid) if sid else None
    val_universe = compute_valuations(thesis, scoring, sleeper_index=sidx, session_intel=session_overlay)
    league_intel = None
    if snapshot and (need_intel or intel_if_cached):
        state = _safe_state() or {}
        cur_wk = int(state.get("week") or 13)
        if need_intel:
            try:
                league_intel = build_league_intelligence(
                    snapshot, sidx, val_universe, current_week=cur_wk, draws=thesis.draws
                )
            except Exception:
                league_intel = None
        else:
            league_intel = get_cached_league_intelligence(
                str((snapshot.get("league") or {}).get("league_id") or ""),
                snapshot.get("mine"),
                val_universe,
                current_week=cur_wk,
                draws=thesis.draws,
            )
    return thesis, link, snapshot, scoring, val_universe, league_intel, sidx


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("%s %s" % (self.address_string(), fmt % args), flush=True)

    def _maybe_gzip(self, data: bytes) -> tuple[bytes, bool]:
        if len(data) >= 1024 and "gzip" in (self.headers.get("Accept-Encoding") or "").lower():
            return gzip.compress(data, compresslevel=5), True
        return data, False

    def send_html(self, code, body, extra=None):
        data, is_gz = self._maybe_gzip(body.encode("utf-8"))
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if is_gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for key, value in extra or []:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, code, payload, extra=None):
        data, is_gz = self._maybe_gzip(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if is_gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for key, value in extra or []:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location, extra=None):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for key, value in extra or []:
            self.send_header(key, value)
        self.end_headers()

    def session_cookie(self, token):
        return ("Set-Cookie", f"razzle_session={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=2592000")

    def clear_cookie(self):
        return ("Set-Cookie", "razzle_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        user = current_user(self)
        if path.startswith("/media/headshot/"):
            from razzle.headshots import get_headshot_bytes

            key = urllib.parse.unquote(path[len("/media/headshot/"):]).strip("/")
            query = urllib.parse.parse_qs(parsed.query)
            params = {k: v[0] for k, v in query.items() if v}
            img_bytes, ctype = get_headshot_bytes(
                key,
                sleeper_id=params.get("sid", ""),
                name=params.get("name", ""),
                pos=params.get("pos", ""),
                team=params.get("team", ""),
            )
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "public, max-age=604800, immutable")
            self.send_header("Content-Length", str(len(img_bytes)))
            self.end_headers()
            self.wfile.write(img_bytes)
            return
        if path == "/api/health":
            from razzle.stats_sync import get_stats_freshness

            self.send_json(
                200,
                {
                    "ok": True,
                    "service": "razzle-instrument",
                    "season": 2026,
                    "statsFreshness": get_stats_freshness(),
                },
            )
            return
        if path == "/api/intel/status":
            from razzle.intel import get_poller_status

            self.send_json(200, get_poller_status())
            return
        if path == "/api/players/search.json":
            from razzle.market import pick_market_value

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, _link, _snap, _sc, val_u, intel, _sidx = resolve_user_context(
                user, self, need_intel=False, intel_if_cached=bool(user), query=params
            )
            owner_map = {}
            if intel and intel.get("teams"):
                for t in intel["teams"]:
                    rid = int(t["roster_id"])
                    lbl = t["label"]
                    for a in t.get("assets") or []:
                        if a.get("gsisId"):
                            owner_map[a["gsisId"]] = (rid, lbl)
            players_out = []
            for p in sorted((val_u.get("players") or {}).values(), key=lambda x: -x["intrinsicValue"]):
                gid = p["gsisId"]
                own = owner_map.get(gid)
                pl = p.get("pillars") or {}
                players_out.append(
                    {
                        "gsisId": gid,
                        "sleeperId": p.get("sleeperId") or "",
                        "name": p["name"],
                        "pos": p["pos"],
                        "team": p["team"],
                        "age": p["age"],
                        "ppg": p["thesisPpg"],
                        "sd": p["weeklySd"],
                        "intrinsic": p["intrinsicValue"],
                        "comps": (pl.get("comps") or {}).get("mid"),
                        "market": p.get("marketValue"),
                        "cost": (pl.get("cost") or {}).get("mid"),
                        "injury": p.get("injury") or "",
                        "ownerRid": own[0] if own else 0,
                        "ownerLabel": own[1] if own else ("Free Agent" if intel else ""),
                    }
                )
            mkt_idx = val_u.get("marketIndex") or {}
            picks_out = []
            for key, lbl, yr, rnd, tier in (
                ("PICK:2027:1:Early", "2027 1st (Early)", "2027", 1, "Early"),
                ("PICK:2027:1:Mid", "2027 1st (Mid)", "2027", 1, "Mid"),
                ("PICK:2027:1:Late", "2027 1st (Late)", "2027", 1, "Late"),
                ("PICK:2027:2:Early", "2027 2nd (Early)", "2027", 2, "Early"),
                ("PICK:2027:2:Mid", "2027 2nd (Mid)", "2027", 2, "Mid"),
                ("PICK:2027:3:Mid", "2027 3rd (Mid)", "2027", 3, "Mid"),
                ("PICK:2028:1:Mid", "2028 1st (Mid)", "2028", 1, "Mid"),
                ("PICK:2028:2:Mid", "2028 2nd (Mid)", "2028", 2, "Mid"),
            ):
                picks_out.append({"key": key, "label": lbl, "value": pick_market_value(mkt_idx, yr, rnd, tier)})
            self.send_json(
                200,
                {
                    "isDynasty": val_u.get("mode") == "dynasty",
                    "leagueConnected": bool(intel),
                    "players": players_out,
                    "picks": picks_out,
                },
            )
            return
        if path == "/favicon.ico":
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Length", str(len(FAVICON_SVG)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(FAVICON_SVG)
            return
        if path in ("/", "/preview", "/preview/"):
            self.serve_static("/showcase/index.html")
            return
        if path == "/showcase" or path.startswith("/showcase/"):
            self.serve_static(path)
            return
        if path.startswith("/design") or path in ("/shell.css", "/player.css"):
            self.serve_static(path)
            return
        if path in ("/screener", "/screener/", "/screener/index.html"):
            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            th = load_user_thesis(user, self, query=params)
            self.send_html(200, screener_html(user, thesis=th))
            return
        if path.startswith("/screener"):
            self.serve_static(path)
            return
        if path == "/api/glossary.json":
            from razzle.glossary import glossary_payload

            self.send_json(200, glossary_payload())
            return
        if path == "/glossary":
            from razzle.glossary import render_glossary_page

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            th = load_user_thesis(user, self, query=params)
            body = render_glossary_page(h)
            self.send_html(
                200,
                layout(
                    "Glossary",
                    body,
                    user=user,
                    active="glossary",
                    page="page-glossary",
                    thesis=th,
                    return_to="/glossary",
                ),
            )
            return
        if path == "/connect":
            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            th = load_user_thesis(user, self, query=params)
            next_p = params.get("next") or "/home"
            if not (next_p.startswith("/") and not next_p.startswith("//")):
                next_p = "/home"
            link = get_link(user["id"]) if user else None
            cur_lg = (link.get("league_name") or link.get("username") or "") if link else ""
            self.send_html(
                200,
                page_connect(
                    next_path=next_p,
                    active="home",
                    title="Connect League",
                    user=user,
                    thesis=th,
                    current_league=cur_lg,
                ),
            )
            return
        if path in ("/login", "/signin"):
            if user:
                self.redirect("/home")
            else:
                self.send_html(200, page_auth())
            return
        if path == "/home":
            if not user:
                th = load_user_thesis(None, self)
                self.send_html(200, page_connect(next_path="/home", active="home", title="My League", thesis=th))
                return
            self.send_html(200, self.home_html(user))
            return
        if path == "/api/valuations.json":
            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, _link, snap, _sc, val_u, intel, _sidx = resolve_user_context(
                user, self, need_intel=False, intel_if_cached=bool(user), query=params
            )
            owner_map = {}
            my_rids = set((snap or {}).get("mine") or [])
            if intel and intel.get("teams"):
                for t in intel["teams"]:
                    lbl = t["label"]
                    is_mine = bool(t.get("isMine"))
                    for a in t.get("assets") or []:
                        if a.get("gsisId"):
                            owner_map[a["gsisId"]] = (lbl, is_mine)
            elif snap and snap.get("teams"):
                by_sl = val_u.get("bySleeper") or {}
                for t in snap["teams"]:
                    lbl = t.get("label") or ""
                    is_mine = t.get("roster_id") in my_rids
                    for entry in list(t.get("starters") or []) + list(t.get("bench") or []):
                        pid, _nm = roster_entry_parts(entry)
                        if pid and str(pid) in by_sl:
                            owner_map[by_sl[str(pid)]["gsisId"]] = (lbl, is_mine)
            league_connected = bool(intel or (snap and snap.get("teams")))
            compact = {}
            for gid, v in (val_u.get("players") or {}).items():
                own = owner_map.get(gid)
                rd = v.get("relativeDominance") or {}
                compact[gid] = {
                    "intrinsicValue": v["intrinsicValue"],
                    "marketValue": v["marketValue"],
                    "compsValue": v["compsValue"],
                    "costValue": v["costValue"],
                    "mispricingPct": v["mispricingPct"],
                    "leverageScore": v["leverage"]["score"],
                    "thesisPpg": v["thesisPpg"],
                    "weeklySd": v["weeklySd"],
                    "weeklyVorpAvg": rd.get("weeklyVorpAvg"),
                    "ownerLabel": own[0] if own else ("FA" if league_connected else ""),
                    "ownerIsMine": bool(own[1]) if own else False,
                    "titleOddsPp": v.get("engineTitlePp"),
                }
            self.send_json(
                200,
                {
                    "mode": val_u.get("mode"),
                    "superflex": val_u.get("superflex"),
                    "leagueConnected": league_connected,
                    "thesis": thesis_summary_for_universe(thesis, val_u),
                    "scoring": val_u.get("scoring"),
                    "players": compact,
                },
            )
            return
        if path == "/lab":
            from razzle.lab import render_lab_page

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, _link, _snap, _sc, val_u, _intel, _sidx = resolve_user_context(user, self, need_intel=False, query=params)
            body = render_lab_page(val_u, params, thesis_summary_for_universe(thesis, val_u), h)
            ret = "/lab?" + urllib.parse.urlencode(params) if params else "/lab"
            self.send_html(
                200,
                layout(
                    "Compare Players",
                    body,
                    user=user,
                    active="lab",
                    page="page-lab",
                    extra_head='<link rel="stylesheet" href="/player.css">',
                    thesis=thesis,
                    return_to=ret,
                ),
            )
            return
        if path == "/trade":
            from razzle.portfolio import evaluate_trade_sandbox
            from razzle.staff import trade_desk_notes
            from razzle.views import render_trade_sandbox_page

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, _link, _snap, _sc, val_u, intel, sidx = resolve_user_context(user, self, need_intel=bool(user), query=params)
            if user and intel and intel.get("teams"):
                teams_list = intel["teams"]
                my_rid = int((intel.get("mine") or teams_list[0])["roster_id"])
                ta_str = params.get("team_a") or str(my_rid)
                tb_str = params.get("team_b") or str(next((t["roster_id"] for t in teams_list if str(t["roster_id"]) != ta_str), my_rid))
                staged = []
                for k in ("a1", "a2", "a3"):
                    if params.get(k):
                        staged.append(f"{params[k]}:{ta_str}:{tb_str}")
                for k in ("b1", "b2", "b3"):
                    if params.get(k):
                        staged.append(f"{params[k]}:{tb_str}:{ta_str}")
                q_out = {"a": ta_str, "b": tb_str}
                if staged:
                    q_out["stage"] = ",".join(staged)
                self.redirect("/league-lab?" + urllib.parse.urlencode(q_out))
                return
            try:
                ta_rid = int(params["team_a"]) if params.get("team_a") else None
                tb_rid = int(params["team_b"]) if params.get("team_b") else None
            except (TypeError, ValueError):
                ta_rid = tb_rid = None
            side_a = [params.get(k) for k in ("a1", "a2", "a3") if params.get(k)]
            side_b = [params.get(k) for k in ("b1", "b2", "b3") if params.get(k)]
            if not side_a and not side_b:
                chase = next((p["gsisId"] for p in (val_u.get("players") or {}).values() if p["name"] == "Ja'Marr Chase"), "")
                jsn = next((p["gsisId"] for p in (val_u.get("players") or {}).values() if p["name"] == "Jaxon Smith-Njigba"), "")
                if chase and jsn:
                    side_a, side_b = [chase], [jsn]
                    params["a1"], params["b1"] = chase, jsn
            trade_eval = evaluate_trade_sandbox(
                side_a_keys=side_a,
                side_b_keys=side_b,
                val_universe=val_u,
                league_intel=intel,
                team_a_rid=ta_rid,
                team_b_rid=tb_rid,
                sleeper_index=sidx,
            )
            notes = trade_desk_notes(trade_eval, intel)
            body = render_trade_sandbox_page(val_u, intel, trade_eval, notes, params, thesis_summary_for_universe(thesis, val_u), h)
            ret = "/trade?" + urllib.parse.urlencode(params) if params else "/trade"
            self.send_html(
                200,
                layout(
                    "Trade Calculator",
                    body,
                    user=user,
                    active="league-lab",
                    page="page-trade",
                    extra_head='<link rel="stylesheet" href="/player.css">',
                    thesis=thesis,
                    return_to=ret,
                ),
            )
            return
        if path == "/player":
            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, _link, snap, _sc, val_u, intel, _sidx = resolve_user_context(
                user, self, need_intel=False, intel_if_cached=bool(user), query=params
            )
            sid, _ = desk_session_id(self, create=False)
            self.send_html(
                200,
                page_player(
                    params,
                    user=user,
                    thesis=thesis,
                    val_universe=val_u,
                    league_snapshot=snap,
                    league_intel=intel,
                    session_key=sid,
                ),
            )
            return
        if path == "/league-lab":
            from razzle.league_lab import render_league_lab_page

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, link, _snap, _sc, val_u, intel, _sidx = resolve_user_context(
                user, self, need_intel=bool(user), query=params
            )
            choices = get_choices(user["id"]) if user else []
            multi_bar = render_multi_league_bar(choices, link, return_to="/league-lab")
            body = multi_bar + render_league_lab_page(intel, val_u, thesis_summary_for_universe(thesis, val_u), h, query=params)
            self.send_html(
                200,
                layout(
                    "League Lab",
                    body,
                    user=user,
                    active="league-lab",
                    page="page-league-lab",
                    extra_head='<link rel="stylesheet" href="/player.css">',
                    extra_scripts='<script src="/design/league-lab.js"></script>',
                    thesis=thesis,
                    return_to="/league-lab",
                ),
            )
            return
        if path == "/war-room":
            if not user:
                th = load_user_thesis(None, self)
                self.send_html(
                    200,
                    page_connect(next_path="/war-room", active="war", title="War Room", war=True, thesis=th),
                )
                return
            self.send_html(200, self.war_html(user))
            return
        self.send_html(404, layout("Missing", "<p>That page is not here.</p>", user=user))

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        user = current_user(self)
        if path == "/api/league-lab/simulate":
            from razzle.portfolio import simulate_league_moves

            if not user:
                self.send_json(401, {"error": "Sign in or launch a league first."})
                return
            payload = read_json_body(self)
            if payload is None:
                self.send_json(400, {"error": "Invalid JSON simulation request."})
                return
            thesis, _link, _snap, _sc, val_u, intel, sidx = resolve_user_context(user, self, need_intel=True)
            if not intel:
                self.send_json(400, {"error": "Connect a Sleeper league to run League Lab simulations."})
                return
            moves = payload.get("moves") or []
            sim_res = simulate_league_moves(intel, moves, val_u, sidx, draws=thesis.draws)
            self.send_json(200, sim_res)
            return
        form = read_form(self)
        if form is None:
            self.send_html(400, layout("Razzle", "<p>That form is too large.</p>"))
            return
        if path == "/register":
            self.post_register(form)
            return
        if path == "/login":
            self.post_login(form)
            return
        if path == "/logout":
            token = cookies_of(self).get("razzle_session")
            if token:
                with DB() as conn:
                    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            self.redirect("/", [self.clear_cookie()])
            return
        if path == "/guest/connect":
            self.post_guest_connect(form)
            return
        if path == "/engine/thesis":
            self.post_engine_thesis(user, form)
            return
        if path == "/thesis/nudge":
            self.post_engine_thesis(user, form)
            return
        if path.startswith("/api/intel/"):
            self.post_intel_action(path, form)
            return
        if not user:
            self.redirect("/login")
            return
        if path == "/sleeper/lookup":
            self.post_lookup(user, form)
            return
        if path == "/sleeper/league":
            self.post_league(user, form)
            return
        if path == "/league-lab":
            from razzle.league_lab import render_league_lab_page

            query = urllib.parse.parse_qs(parsed.query)
            params = {key: values[0] for key, values in query.items() if values}
            thesis, link, _snap, _sc, val_u, intel, _sidx = resolve_user_context(
                user, self, need_intel=bool(user), query=params
            )
            choices = get_choices(user["id"]) if user else []
            multi_bar = render_multi_league_bar(choices, link, return_to="/league-lab")
            body = multi_bar + render_league_lab_page(intel, val_u, thesis_summary_for_universe(thesis, val_u), h, query=params)
            self.send_html(
                200,
                layout(
                    "League Lab",
                    body,
                    user=user,
                    active="league-lab",
                    page="page-league-lab",
                    extra_head='<link rel="stylesheet" href="/player.css">',
                    extra_scripts='<script src="/design/league-lab.js"></script>',
                    thesis=thesis,
                    return_to="/league-lab",
                ),
            )
            return
        if path == "/war-room":
            self.post_war(user, form)
            return
        if path == "/war-room/clear":
            with DB() as conn:
                conn.execute("DELETE FROM war_messages WHERE user_id = ?", (user["id"],))
            self.redirect("/war-room")
            return
        self.send_html(404, layout("Missing", "<p>That page is not here.</p>", user=user))

    def post_engine_thesis(self, user, form):
        from razzle.thesis import thesis_from_form

        current = load_user_thesis(user, self)
        updated = thesis_from_form(form or {}, current)
        if user:
            save_user_thesis(user, updated)
        return_to = (form.get("return_to") or "").strip()
        if not return_to.startswith("/") or return_to.startswith("//"):
            return_to = "/home" if user else "/screener/"
        self.redirect(return_to, [thesis_cookie_header(updated)])

    def post_intel_action(self, path, form):
        from razzle import intel as intel_mod

        form = form or {}
        return_to = (form.get("return_to") or "").strip()
        if not return_to.startswith("/") or return_to.startswith("//"):
            return_to = "/screener/"

        sid, extra_cookies = desk_session_id(self, create=True)

        if path == "/api/intel/ingest":
            gsis_id = (form.get("gsis_id") or "").strip()
            text = (form.get("text") or "").strip()
            handle = (form.get("source_handle") or "Your Desk Note").strip()
            url = (form.get("source_url") or "").strip()
            status_hint = (form.get("status_hint") or "").strip()
            agent_ov = (form.get("agent_override") or "").strip()
            ret_raw = (form.get("return_week") or "").strip()
            ret_wk = int(ret_raw) if ret_raw.isdigit() else None
            ppg_raw = (form.get("ppg_delta_pct") or "").strip()
            try:
                ppg_d = float(ppg_raw) if ppg_raw != "" else None
            except ValueError:
                ppg_d = None
            if gsis_id and text:
                intel_mod.ingest_session_intel(
                    sid,
                    gsis_id=gsis_id,
                    text=text,
                    source_handle=handle,
                    source_url=url,
                    status_hint=status_hint,
                    return_week=ret_wk,
                    ppg_delta_pct=ppg_d,
                    agent_override=agent_ov,
                )
        elif path == "/api/intel/override":
            gsis_id = (form.get("gsis_id") or "").strip()
            if gsis_id:
                clear = (form.get("clear") or "").strip() == "1"
                ret_raw = (form.get("return_week_override") or "").strip()
                ret_wk = int(ret_raw) if ret_raw.isdigit() else None
                ppg_raw = (form.get("ros_ppg_delta_pct") or "").strip()
                rec_raw = (form.get("year1_recovery_pct") or "").strip()
                try:
                    ppg_d = float(ppg_raw) if ppg_raw != "" else None
                except ValueError:
                    ppg_d = None
                try:
                    rec_d = float(rec_raw) if rec_raw != "" else None
                except ValueError:
                    rec_d = None
                intel_mod.set_session_override(
                    sid,
                    gsis_id=gsis_id,
                    status_override=(form.get("status_override") or "").strip(),
                    return_week_override=ret_wk,
                    ros_ppg_delta_pct=ppg_d,
                    year1_recovery_pct=rec_d,
                    note=(form.get("note") or "").strip(),
                    clear=clear,
                )
        elif path == "/api/intel/toggle":
            ev_id = (form.get("event_id") or "").strip()
            active = (form.get("active") or "1").strip() == "1"
            if ev_id:
                intel_mod.toggle_session_event(sid, ev_id, active)
        elif path == "/api/intel/clear-session":
            gsis_id = (form.get("gsis_id") or "").strip() or None
            intel_mod.clear_session_intel(sid, gsis_id=gsis_id)
        elif path == "/api/intel/sync":
            intel_mod.sync_all_feeds(force_sleeper_download=True)
        elif path == "/api/intel/settings":
            tok = (form.get("x_bearer_token") or "").strip()
            handles_raw = (form.get("x_handles") or "").strip()
            handles = [x.strip() for x in handles_raw.split(",") if x.strip()] if handles_raw else None
            intel_mod.set_x_settings(bearer_token=(tok if tok else None), handles=handles)
            if tok:
                intel_mod.sync_x_api_tweets()

        self.redirect(return_to, extra_cookies)

    def post_guest_connect(self, form):
        """One-click live session + Sleeper league connect for instant walkthroughs."""
        next_url = str(form.get("next") or "").strip()
        if not (next_url.startswith("/") and not next_url.startswith("//")):
            next_url = "/home"
        username = clean_username(form.get("username"))
        if not username:
            th = load_user_thesis(None, self)
            self.send_html(
                400,
                page_connect(
                    next_path=next_url,
                    active="war" if next_url == "/war-room" else "home",
                    title="Connect League",
                    war=(next_url == "/war-room"),
                    error="Enter a valid Sleeper username (letters, numbers, _, -, .).",
                    thesis=th,
                ),
            )
            return
        email = f"{username.lower()}@razzle.local"
        with DB() as conn:
            row = conn.execute("SELECT id, email FROM users WHERE email = ?", (email,)).fetchone()
            if row:
                user_id = row["id"]
            else:
                salt, digest = hash_password(secrets.token_hex(16))
                cur = conn.execute(
                    "INSERT INTO users (email, salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    (email, salt, digest, now()),
                )
                user_id = cur.lastrowid
            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, user_id, now()),
            )
        user = {"id": user_id, "email": email}
        _choices, err = self._connect_sleeper_user(user, username, auto_select=True)
        if err:
            th = load_user_thesis(user, self)
            self.send_html(
                400,
                page_connect(
                    next_path=next_url,
                    active="war" if next_url == "/war-room" else "home",
                    title="Connect League",
                    war=(next_url == "/war-room"),
                    error=err,
                    thesis=th,
                ),
            )
            return
        th = load_user_thesis(user, self)
        self.redirect(next_url, [self.session_cookie(token), thesis_cookie_header(th)])

    def post_register(self, form):
        email = clean_email(form.get("email"))
        password = form.get("password") or ""
        if not email:
            self.send_html(400, page_auth("Enter an email address."))
            return
        if len(password) < 8 or len(password) > 200:
            self.send_html(400, page_auth("Use a longer password (8 or more)."))
            return
        salt, digest = hash_password(password)
        try:
            with DB() as conn:
                cur = conn.execute(
                    "INSERT INTO users (email, salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    (email, salt, digest, now()),
                )
                user_id = cur.lastrowid
                token = secrets.token_urlsafe(32)
                conn.execute(
                    "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                    (token, user_id, now()),
                )
        except sqlite3.IntegrityError:
            self.send_html(400, page_auth("That email is already registered."))
            return
        self.redirect("/home", [self.session_cookie(token)])

    def post_login(self, form):
        email = clean_email(form.get("email"))
        password = form.get("password") or ""
        row = None
        if email:
            with DB() as conn:
                row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row or not verify_password(password, row["salt"], row["password_hash"]):
            self.send_html(400, page_auth("Email or password does not match."))
            return
        token = secrets.token_urlsafe(32)
        with DB() as conn:
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, row["id"], now()),
            )
        self.redirect("/home", [self.session_cookie(token)])

    def _connect_sleeper_user(self, user, username, *, auto_select=False):
        try:
            payload = sleeper_json("/user/" + urllib.parse.quote(username))
            if not isinstance(payload, dict) or not payload.get("user_id"):
                raise SleeperError(404)
            sleeper_user_id = str(payload["user_id"])
            canonical = clean_username(payload.get("username") or username) or username
            season = sleeper_league_season()
            leagues = sleeper_json(f"/user/{urllib.parse.quote(sleeper_user_id)}/leagues/nfl/{season}")
            if not isinstance(leagues, list):
                raise SleeperError(0)
        except SleeperError as exc:
            return None, ("Sleeper has no user by that name." if exc.code == 404 else "Sleeper did not answer.")

        choices = []
        league_meta = {}
        for league in leagues:
            if not isinstance(league, dict):
                continue
            league_id = clean_league_id(str(league.get("league_id") or ""))
            name = str(league.get("name") or "").strip() or ("League " + league_id)
            if league_id:
                choices.append((league_id, name))
                pos_list = [str(p).upper() for p in (league.get("roster_positions") or []) if p]
                is_sf = ("SUPER_FLEX" in pos_list) or (pos_list.count("QB") >= 2)
                league_meta[league_id] = (int((league.get("settings") or {}).get("type") or 0), is_sf)
        with DB() as conn:
            existing = conn.execute(
                "SELECT league_id FROM sleeper_links WHERE user_id = ?", (user["id"],)
            ).fetchone()
            keep = existing["league_id"] if existing else None
            if keep not in {item[0] for item in choices}:
                keep = choices[0][0] if (choices and (auto_select or len(choices) == 1)) else None
            kept_name = None
            if keep:
                for league_id, name in choices:
                    if league_id == keep:
                        kept_name = name
            conn.execute("DELETE FROM league_choices WHERE user_id = ?", (user["id"],))
            conn.execute(
                """
                INSERT INTO sleeper_links (user_id, username, sleeper_user_id, league_id, league_name)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                  username = excluded.username,
                  sleeper_user_id = excluded.sleeper_user_id,
                  league_id = excluded.league_id,
                  league_name = excluded.league_name
                """,
                (user["id"], canonical, sleeper_user_id, keep, kept_name),
            )
            conn.executemany(
                "INSERT INTO league_choices (user_id, league_id, name) VALUES (?, ?, ?)",
                [(user["id"], league_id, name) for league_id, name in choices],
            )
        # Auto-sync user thesis mode (dynasty vs redraft) & superflex when auto-selecting a league
        if keep and keep in league_meta:
            lg_type, is_sf = league_meta[keep]
            th = load_user_thesis(user, self)
            th.mode = "dynasty" if lg_type == 2 else "redraft"
            th.superflex = is_sf
            save_user_thesis(user, th)
        return choices, None

    def post_lookup(self, user, form):
        username = clean_username(form.get("username"))
        if not username:
            self.send_html(400, self.home_html(user, error="Enter a Sleeper username."))
            return
        auto_sel = form.get("auto_select") == "1"
        choices, err = self._connect_sleeper_user(user, username, auto_select=auto_sel)
        if err:
            self.send_html(400, self.home_html(user, error=err))
            return
        if not choices:
            self.send_html(
                200,
                self.home_html(
                    user,
                    error=f"No {sleeper_league_season()} NFL leagues on that Sleeper user.",
                ),
            )
            return
        th = load_user_thesis(user, self)
        ret = (form.get("return_to") or "").strip()
        if not (ret.startswith("/") and not ret.startswith("//")):
            ret = "/home"
        self.redirect(ret, [thesis_cookie_header(th)])

    def post_league(self, user, form):
        league_id = clean_league_id(form.get("league_id"))
        if not league_id:
            self.send_html(400, self.home_html(user, error="That league id is not valid."))
            return
        with DB() as conn:
            choice = conn.execute(
                "SELECT name FROM league_choices WHERE user_id = ? AND league_id = ?",
                (user["id"], league_id),
            ).fetchone()
            if not choice:
                self.send_html(400, self.home_html(user, error="Pull leagues before saving one."))
                return
            conn.execute(
                """
                UPDATE sleeper_links
                SET league_id = ?, league_name = ?
                WHERE user_id = ?
                """,
                (league_id, choice["name"], user["id"]),
            )
        th = load_user_thesis(user, self)
        try:
            from razzle.scoring import compile_sleeper_scoring

            lg = sleeper_json(f"/league/{league_id}")
            sc = compile_sleeper_scoring(lg)
            th.mode = "dynasty" if sc.is_dynasty else "redraft"
            th.superflex = sc.is_superflex
            save_user_thesis(user, th)
        except Exception:
            pass
        ret = (form.get("return_to") or "").strip()
        if not (ret.startswith("/") and not ret.startswith("//")):
            ret = "/home"
        self.redirect(ret, [thesis_cookie_header(th)])

    def home_html(self, user, error=None, thesis_form=None):
        choices = get_choices(user["id"])
        thesis, link, snapshot, _sc, val_u, intel, _sidx = resolve_user_context(user, self, need_intel=not error)
        if link and link.get("league_id") and snapshot is None and not error:
            error = "Sleeper did not return this league. " + ODDS_MISSING
        return page_home(
            user,
            link,
            choices,
            snapshot,
            error=error,
            thesis=thesis,
            league_intel=intel,
            val_universe=val_u,
        )

    def war_messages(self, user_id):
        with DB() as conn:
            rows = conn.execute(
                """
                SELECT role, body FROM war_messages
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT 50
                """,
                (user_id,),
            ).fetchall()
        return list(reversed([dict(row) for row in rows]))

    def war_html(self, user, banner=None):
        from razzle.staff import build_war_room_briefing
        from razzle.views import render_live_war_room

        thesis, link, _snap, _sc, val_u, intel, _sidx = resolve_user_context(user, self, need_intel=True)
        briefing = build_war_room_briefing(intel, val_u, thesis.active_summary())
        history = self.war_messages(user["id"])
        league_name = (link.get("league_name") or "") if link else ""
        body = render_live_war_room(briefing, history, h, banner=banner, league_name=league_name)
        return layout("War Room", body, user=user, war=True, active="war", page="page-war", thesis=thesis, return_to="/war-room")

    def post_war(self, user, form):
        from razzle.staff import answer_war_room

        question = (form.get("question") or "").strip()
        if not question:
            self.redirect("/war-room")
            return
        question = question[:2000]
        with DB() as conn:
            last_q = conn.execute(
                "SELECT body FROM war_messages WHERE user_id = ? AND role = 'you' ORDER BY id DESC LIMIT 1",
                (user["id"],),
            ).fetchone()
        if last_q and last_q["body"] == question:
            self.redirect("/war-room")
            return
        thesis, _link, _snap, _sc, val_u, intel, _sidx = resolve_user_context(user, self, need_intel=True)
        replies = answer_war_room(
            question,
            val_universe=val_u,
            league_intel=intel,
            thesis_summary=thesis.active_summary(),
        )
        with DB() as conn:
            conn.execute(
                "INSERT INTO war_messages (user_id, role, body, created_at) VALUES (?, ?, ?, ?)",
                (user["id"], "you", question, now()),
            )
            for rep in replies:
                role_key = f"{rep.get('staff', 'Razzle')}|{rep.get('tone', 'razzle')}"
                conn.execute(
                    "INSERT INTO war_messages (user_id, role, body, created_at) VALUES (?, ?, ?, ?)",
                    (user["id"], role_key, rep.get("body") or "", now()),
                )
        self.redirect("/war-room")

    def serve_static(self, path):
        target = resolve_static(path)
        if target is None:
            self.send_html(404, layout("Missing", "<p>That file is not here.</p>"))
            return
        raw = target.read_bytes()
        if target.suffix.lower() == ".png":
            data, is_gz = raw, False
        else:
            data, is_gz = self._maybe_gzip(raw)
        ctype = CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        if is_gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "public, max-age=300")
        self.end_headers()
        self.wfile.write(data)


def resolve_static(path):
    if path == "/shell.css":
        candidate = (ROOT / "shell.css").resolve()
        return candidate if candidate.is_file() else None
    if path == "/player.css":
        candidate = (ROOT / "player.css").resolve()
        return candidate if candidate.is_file() else None
    roots = (
        ("/screener", ROOT / "screener"),
        ("/design", ROOT / "design"),
        ("/showcase", ROOT / "showcase"),
    )
    for prefix, folder in roots:
        if path != prefix and not path.startswith(prefix + "/"):
            continue
        rel = path[len(prefix):].lstrip("/") or "index.html"
        base = folder.resolve()
        candidate = (base / rel).resolve()
        if candidate != base and base not in candidate.parents:
            return None
        if candidate.is_dir():
            candidate = candidate / "index.html"
        if not candidate.is_file():
            return None
        allowed_ext = {".html", ".css", ".js", ".svg", ".png"} if prefix == "/showcase" else STATIC_EXT
        if candidate.suffix.lower() not in allowed_ext:
            return None
        return candidate
    return None


def ensure_engine_data():
    """Committed JSON ships with the repo; rebuild if missing (e.g. partial checkout)."""
    engine_dir = ROOT / "screener" / "data" / "engine"
    screener = engine_dir / "screener.json"
    details = engine_dir / "player-details.json"
    if screener.is_file() and details.is_file():
        return
    print("Engine JSON missing — rebuilding snapshot (first run may take ~10s)…", flush=True)
    try:
        from razzle.engine.snapshot import build_snapshot

        build_snapshot(engine_dir, legacy_case3=False)
        print(f"Wrote {screener} and {details}", flush=True)
    except Exception as exc:
        print(f"Could not build engine snapshot: {exc}", flush=True)
        print("Player tear sheets need screener/data/engine/*.json from git or handoff.", flush=True)


def prewarm_caches():
    """Pre-load 2026 stats, player meta, schedule, Sleeper index, intel store, headshots, and baseline valuations."""
    try:
        from razzle import intel as intel_mod
        from razzle.headshots import prefetch_headshots_for_players
        from razzle.player_data import load_engine_details, load_nfl_schedule, load_player_meta
        from razzle.stats_sync import start_stats_refresher
        from razzle.valuation import compute_valuations

        load_catalog()
        for yr in sorted(nfl_catalog_years()):
            load_nfl_pack(yr)
        load_nfl_weeks(2026)
        load_player_meta()
        load_engine_details()
        load_nfl_schedule(2026)
        try:
            sidx = load_sleeper_index()
        except Exception:
            sidx = None
        intel_mod.start_background_poller(600)
        start_stats_refresher()
        val_u = compute_valuations(sleeper_index=sidx)
        print("MacBook RAM cache warm (all NFL seasons, 2026 W1-13, bios, schedule, intel store, baseline valuations).", flush=True)
        # Warm top NFL skill headshots on disk in background so tear sheets load photos instantly
        hs_limit = 120 if os.environ.get("RENDER") else 240
        top_players = sorted(
            (val_u.get("players") or {}).values(),
            key=lambda p: (-(p.get("marketValue") or 0), -(p.get("intrinsicValue") or 0)),
        )[:hs_limit]
        fetched = prefetch_headshots_for_players(top_players, max_workers=6)
        if fetched:
            print(f"Prefetched {fetched} new player headshots to local cache.", flush=True)
        import gc

        gc.collect()
    except Exception as exc:
        print(f"Prewarm note: {exc}", flush=True)


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    ensure_engine_data()
    with DB():
        pass
    threading.Thread(target=prewarm_caches, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Razzle shell on http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
