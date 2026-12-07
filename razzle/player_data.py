"""Assemble player tear-sheet data from screener packs, engine, and Sleeper."""

from __future__ import annotations

import json
import math
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]

_MEM_LOCK = threading.Lock()
_META_CACHE: dict[str, dict[str, Any]] | None = None
_ENG_DET_CACHE: dict[str, dict[str, Any]] | None = None
_SCHED_CACHE: dict[int, list[dict[str, Any]]] = {}


@dataclass
class PlayerSheetContext:
    kind: str  # nfl_skill | nfl_other | college | missing
    name: str
    pos: str = ""
    team: str = ""
    gsis_id: str = ""
    sleeper_id: str = ""
    season: int = 0
    bio: dict[str, Any] = field(default_factory=dict)
    engine_summary: dict[str, Any] | None = None
    engine_detail: dict[str, Any] | None = None
    season_stats: dict[str, Any] | None = None
    career_rows: list[dict[str, Any]] = field(default_factory=list)
    game_log: list[dict[str, Any]] = field(default_factory=list)
    weekly_chart: list[dict[str, Any]] = field(default_factory=list)
    season_chart: list[dict[str, Any]] = field(default_factory=list)
    comps: list[dict[str, Any]] = field(default_factory=list)
    league_owners: list[str] = field(default_factory=list)
    valuation: dict[str, Any] | None = None
    in_league_trades: list[dict[str, Any]] = field(default_factory=list)
    staff_notes: list[dict[str, str]] = field(default_factory=list)
    active_nudge_pct: float = 0.0
    thesis_summary: list[str] = field(default_factory=list)
    headshot_url: str = ""
    jersey_number: str = ""
    val_mode: str = "dynasty"
    view_mode: str = "sheet"
    intel_summary: dict[str, Any] = field(default_factory=dict)
    team_ripples: list[dict[str, Any]] = field(default_factory=list)
    poller_status: dict[str, Any] = field(default_factory=dict)
    source_url: str = ""
    notes: list[str] = field(default_factory=list)


def _height_fmt(inches_raw: str | int | None) -> str:
    if inches_raw in (None, ""):
        return ""
    try:
        total = int(float(inches_raw))
    except (TypeError, ValueError):
        return str(inches_raw)
    feet, inches = divmod(total, 12)
    return f"{feet}'{inches}\""


def load_player_meta() -> dict[str, dict[str, Any]]:
    global _META_CACHE
    with _MEM_LOCK:
        if _META_CACHE is not None:
            return _META_CACHE
    path = ROOT / "screener" / "data" / "nfl" / "player-meta.json"
    data: dict[str, dict[str, Any]] = {}
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            data = payload.get("players") or {}
        except (OSError, json.JSONDecodeError):
            data = {}
    with _MEM_LOCK:
        _META_CACHE = data
    return data


def load_engine_details() -> dict[str, dict[str, Any]]:
    global _ENG_DET_CACHE
    with _MEM_LOCK:
        if _ENG_DET_CACHE is not None:
            return _ENG_DET_CACHE
    path = ROOT / "screener" / "data" / "engine" / "player-details.json"
    data: dict[str, dict[str, Any]] = {}
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            data = payload.get("players") or {}
        except (OSError, json.JSONDecodeError):
            data = {}
    with _MEM_LOCK:
        _ENG_DET_CACHE = data
    return data


def load_nfl_schedule(year: int = 2026) -> list[dict[str, Any]]:
    with _MEM_LOCK:
        if year in _SCHED_CACHE:
            return _SCHED_CACHE[year]
    path = ROOT / "screener" / "data" / "nfl" / f"{year}-schedule.json"
    rows: list[dict[str, Any]] = []
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload.get("rows") or []
        except (OSError, json.JSONDecodeError):
            rows = []
    with _MEM_LOCK:
        _SCHED_CACHE[year] = rows
    return rows


def clear_player_data_caches() -> None:
    global _META_CACHE, _ENG_DET_CACHE
    with _MEM_LOCK:
        _META_CACHE = None
        _ENG_DET_CACHE = None
        _SCHED_CACHE.clear()


def engine_comps(gsis: str, pos: str, index: dict[str, dict], summary: dict[str, dict], limit: int = 6) -> list[dict]:
    if gsis not in summary:
        return []
    target = summary[gsis].get("titleOddsPp")
    if target is None:
        return []
    peers = []
    for pid, row in summary.items():
        if row.get("pos") != pos or pid == gsis:
            continue
        val = row.get("titleOddsPp")
        if val is None:
            continue
        peers.append((abs(val - target), pid, row))
    peers.sort(key=lambda item: (item[0], item[2].get("name") or ""))
    out = []
    for _, pid, row in peers[:limit]:
        out.append(
            {
                "gsisId": pid,
                "name": row.get("name"),
                "team": row.get("team"),
                "titleOddsPp": row.get("titleOddsPp"),
                "ros": row.get("ros"),
            }
        )
    return out


def career_for_gsis(gsis: str, years: set[int], loader: Callable[[int], dict | None]) -> list[dict[str, Any]]:
    rows = []
    for year in sorted(years):
        pack = loader(year)
        if not pack:
            continue
        for player in pack.get("players") or []:
            if (player.get("gsisId") or "") == gsis:
                rows.append({"year": year, **player})
                break
    return rows


def game_log_for_gsis(gsis: str, year: int, week_loader: Callable[[int], dict | None]) -> list[dict[str, Any]]:
    pack = week_loader(year)
    if not pack:
        return []
    weeks = pack.get("weeks") or {}
    log = []
    for week in sorted(weeks, key=lambda w: int(w)):
        for row in weeks[week]:
            if (row.get("gsisId") or "") == gsis:
                log.append({"week": int(week), **row})
    log.sort(key=lambda r: r["week"])
    return log


def weekly_actuals_chart(
    game_log: list[dict],
    engine_weekly: list[dict] | None,
    projection_week: int,
    *,
    live_ppg: float | None = None,
    live_sd: float | None = None,
    upcoming_weeks: list[int] | None = None,
    week_play_probs: dict[str, float] | None = None,
) -> list[dict]:
    actual_by_week = {int(row["week"]): row for row in (game_log or [])}
    eng_by_week = {int(row["week"]): row for row in (engine_weekly or [])}
    forecast_start = max(14, int(projection_week or 14))
    future_wks = upcoming_weeks if upcoming_weeks is not None else list(range(forecast_start, 18))
    all_weeks = sorted(set(range(1, forecast_start)) | set(actual_by_week.keys()) | set(future_wks))
    probs_map = week_play_probs or {}
    points = []
    for wk in all_weeks:
        act = actual_by_week.get(wk) or {}
        eng = eng_by_week.get(wk) or {}
        is_future = wk >= forecast_start and act.get("ppr") is None
        is_dnp = (wk < forecast_start) and (act.get("ppr") is None)
        play_prob = float(probs_map.get(str(wk), 1.0)) if is_future else (0.0 if is_dnp else 1.0)
        proj_val = None
        sd_val = None
        if is_future:
            if play_prob <= 0.01:
                proj_val = 0.0
                sd_val = 0.0
            elif live_ppg is not None:
                mult = 1.0
                if eng.get("mean") and eng_by_week:
                    avg_eng = sum(float(r.get("mean") or 0) for r in eng_by_week.values()) / max(1, len(eng_by_week))
                    if avg_eng > 0.5:
                        mult = max(0.80, min(1.22, float(eng["mean"]) / avg_eng))
                proj_val = round(live_ppg * mult * play_prob, 1)
                sd_val = round((live_sd if live_sd is not None else float(eng.get("sd") or live_ppg * 0.4)) * play_prob, 1)
            elif eng.get("mean") is not None:
                proj_val = round(float(eng.get("mean") or 0.0) * play_prob, 1)
                sd_val = round(float(eng.get("sd") or 0.0) * play_prob, 1)
        points.append(
            {
                "week": wk,
                "actual": act.get("ppr"),
                "proj": proj_val,
                "sd": sd_val,
                "floor": round(max(0.0, proj_val - sd_val), 1) if (proj_val is not None and sd_val is not None) else None,
                "ceiling": round(proj_val + sd_val, 1) if (proj_val is not None and sd_val is not None) else None,
                "forecast": is_future,
                "dnp": is_dnp,
                "playProb": round(play_prob, 2),
            }
        )
    return points


def league_roster_owners(gsis: str, sleeper_id: str, snapshot: dict | None, names: dict | None) -> list[str]:
    if not snapshot:
        return []
    owners = []
    for team in snapshot.get("teams") or []:
        label = team.get("label") or f"Roster {team.get('roster_id')}"
        for entry in (team.get("starters") or []) + (team.get("bench") or []):
            pid, name = entry if isinstance(entry, tuple) else (None, str(entry))
            if sleeper_id and pid and str(pid) == str(sleeper_id):
                owners.append(label)
                break
            if gsis and names:
                # names only by id — gsis match needs sleeper index
                pass
    return owners


def percentile_rank(value: float | None, population: list[float]) -> int | None:
    if value is None or not population:
        return None
    below = sum(1 for v in population if v < value)
    return int(round(100 * below / len(population)))
