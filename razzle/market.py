"""Live Precedent Transactions feed via FantasyCalc (keyless, TTL-cached)."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = Path(os.environ.get("RAZZLE_DATA_DIR") or (ROOT / "data")) / "market_cache"
TTL_SECONDS = 6 * 3600  # 6 hours

_LOCK = threading.Lock()
_MEM_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}

_NAME_CLEAN = re.compile(r"[^a-z0-9]+")
_SUFFIX_RE = re.compile(r"(?:\s+(?:jr|sr|ii|iii|iv|v))+$")


def norm_name(name: str) -> str:
    text = re.sub(r"[^a-z0-9\s]+", " ", (name or "").strip().lower())
    text = re.sub(r"\s+", " ", text).strip()
    text = _SUFFIX_RE.sub("", text).strip()
    return _NAME_CLEAN.sub("", text)


def _fetch_fantasycalc(is_dynasty: bool, num_qbs: int, num_teams: int, ppr: float) -> list[dict[str, Any]]:
    ppr_param = 1 if ppr >= 0.75 else (0.5 if ppr >= 0.25 else 0)
    teams_param = min(16, max(8, int(num_teams or 12)))
    qbs_param = 2 if num_qbs >= 2 else 1
    url = (
        "https://api.fantasycalc.com/values/current"
        f"?isDynasty={'true' if is_dynasty else 'false'}"
        f"&numQbs={qbs_param}&numTeams={teams_param}&ppr={ppr_param}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data if isinstance(data, list) else []


def _parse_market_rows(rows: list[dict[str, Any]], is_dynasty: bool) -> dict[str, Any]:
    by_sleeper: dict[str, dict[str, Any]] = {}
    by_name_pos: dict[tuple[str, str], dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    picks: dict[str, dict[str, Any]] = {}

    for row in rows:
        player = row.get("player") or {}
        pos = str(player.get("position") or "").upper()
        name = str(player.get("name") or "").strip()
        val = int(row.get("value") or 0)
        redraft_val = int(row.get("redraftValue") or val)
        trend = int(row.get("trend30Day") or 0)
        sd_raw = row.get("maybeMovingStandardDeviationAdjusted")
        if sd_raw is None:
            sd_raw = row.get("maybeMovingStandardDeviation")
        spread_pct = max(0.05, min(0.18, float(sd_raw or 6) / 100.0))
        low = max(0, int(round(val * (1.0 - spread_pct))))
        high = int(round(val * (1.0 + spread_pct)))
        draft = player.get("maybeDraftInfo") or {}

        entry = {
            "name": name,
            "pos": pos,
            "team": str(player.get("maybeTeam") or "").upper(),
            "sleeperId": str(player.get("sleeperId") or ""),
            "value": val,
            "redraftValue": redraft_val,
            "low": low,
            "high": high,
            "overallRank": row.get("overallRank"),
            "positionRank": row.get("positionRank"),
            "trend30Day": trend,
            "tier": row.get("maybeTier"),
            "tradeFreq": row.get("maybeTradeFrequency"),
            "rosterPct": row.get("maybeRosterPercent"),
            "age": player.get("maybeAge"),
            "yoe": player.get("maybeYoe"),
            "draftYear": draft.get("year"),
            "draftRound": draft.get("round"),
            "draftPick": draft.get("pick"),
            "isDynasty": is_dynasty,
        }
        if pos == "PICK":
            picks[name] = entry
            continue
        if entry["sleeperId"]:
            by_sleeper[entry["sleeperId"]] = entry
        nk = norm_name(name)
        if nk:
            by_name_pos[(nk, pos)] = entry
            by_name.setdefault(nk, entry)

    return {
        "bySleeper": by_sleeper,
        "byNamePos": by_name_pos,
        "byName": by_name,
        "picks": picks,
        "count": len(by_sleeper),
        "source": "FantasyCalc (live completed trade values)",
        "fetchedAt": int(time.time()),
    }


def load_market_index(
    *,
    is_dynasty: bool = True,
    num_qbs: int = 2,
    num_teams: int = 12,
    ppr: float = 1.0,
) -> dict[str, Any]:
    """Return indexed FantasyCalc precedent-transaction values with disk+memory TTL cache."""
    ppr_key = "1" if ppr >= 0.75 else ("05" if ppr >= 0.25 else "0")
    qbs_key = 2 if num_qbs >= 2 else 1
    teams_key = min(16, max(8, int(num_teams or 12)))
    cache_key = f"{'dyn' if is_dynasty else 'red'}_{qbs_key}qb_{teams_key}t_ppr{ppr_key}"
    now_ts = time.time()

    with _LOCK:
        cached = _MEM_CACHE.get(cache_key)
        if cached and (now_ts - cached[0]) < TTL_SECONDS:
            return cached[1]

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    disk_path = CACHE_DIR / f"fc_{cache_key}.json"
    raw_rows: list[dict[str, Any]] | None = None

    if disk_path.is_file() and (now_ts - disk_path.stat().st_mtime) < TTL_SECONDS:
        try:
            raw_rows = json.loads(disk_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw_rows = None

    if raw_rows is None:
        try:
            raw_rows = _fetch_fantasycalc(is_dynasty, qbs_key, teams_key, ppr)
            if raw_rows:
                tmp = disk_path.with_suffix(".tmp")
                tmp.write_text(json.dumps(raw_rows), encoding="utf-8")
                tmp.replace(disk_path)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            # Graceful fallback to stale disk cache if offline
            if disk_path.is_file():
                try:
                    raw_rows = json.loads(disk_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    raw_rows = []
            else:
                raw_rows = []

    parsed = _parse_market_rows(raw_rows or [], is_dynasty=is_dynasty)
    with _LOCK:
        _MEM_CACHE[cache_key] = (now_ts, parsed)
    return parsed


def lookup_market(
    market_index: dict[str, Any],
    *,
    sleeper_id: str = "",
    name: str = "",
    pos: str = "",
) -> dict[str, Any] | None:
    if not market_index:
        return None
    if sleeper_id:
        hit = (market_index.get("bySleeper") or {}).get(str(sleeper_id))
        if hit:
            return hit
    nk = norm_name(name)
    if nk and pos:
        hit = (market_index.get("byNamePos") or {}).get((nk, pos.upper()))
        if hit:
            return hit
    if nk:
        return (market_index.get("byName") or {}).get(nk)
    return None


def pick_market_value(market_index: dict[str, Any], season: str | int, rnd: int, tier: str = "Mid") -> int:
    """Resolve a dynasty draft pick's live precedent-transaction value."""
    picks = (market_index or {}).get("picks") or {}
    rnd_label = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}.get(int(rnd), f"{rnd}th")
    for candidate in (
        f"{season} {rnd_label} ({tier})",
        f"{season} {rnd_label} (Mid)",
        f"{season} {rnd_label}",
        f"{season} Round {rnd}",
    ):
        if candidate in picks:
            return int(picks[candidate]["value"])
    # Calibrated fallback curve for outer rounds / future years
    year_gap = max(0, int(season) - 2027)
    base = {1: 4200, 2: 2050, 3: 1050, 4: 480}.get(int(rnd), max(120, int(350 * (0.65 ** max(0, int(rnd) - 4)))))
    tier_mult = {"Early": 1.22, "Mid": 1.0, "Late": 0.82}.get(tier, 1.0)
    return int(round(base * tier_mult * (0.90 ** year_gap)))
