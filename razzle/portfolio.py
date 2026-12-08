"""Sleeper Portfolio Desk: TTL caching, real-league Monte Carlo, Bureau profiles, precedent trades, and Trade Sandbox."""

from __future__ import annotations

import json
import math
import random
import statistics
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from razzle.market import norm_name, pick_market_value
from razzle.scoring import LeagueScoring, compile_sleeper_scoring

ROOT = Path(__file__).resolve().parents[1]
SLEEPER_CACHE_DIR = ROOT / "data" / "sleeper_cache"
SLEEPER_TTL = 300  # 5 minutes

_LOCK = threading.Lock()
_MEM_SLEEPER: dict[str, tuple[float, Any]] = {}
_INTEL_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def cached_sleeper_json(path: str, *, ttl: int = SLEEPER_TTL, timeout: int = 18) -> Any:
    """Fetch a Sleeper API JSON path with memory + disk TTL cache."""
    now_ts = time.time()
    with _LOCK:
        hit = _MEM_SLEEPER.get(path)
        if hit and (now_ts - hit[0]) < ttl:
            return hit[1]

    SLEEPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = path.strip("/").replace("/", "_") + ".json"
    disk_path = SLEEPER_CACHE_DIR / safe_name

    if disk_path.is_file() and (now_ts - disk_path.stat().st_mtime) < ttl:
        try:
            data = json.loads(disk_path.read_text(encoding="utf-8"))
            with _LOCK:
                _MEM_SLEEPER[path] = (now_ts, data)
            return data
        except (OSError, json.JSONDecodeError):
            pass

    url = "https://api.sleeper.app/v1" + path
    req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        data = json.loads(raw.decode("utf-8"))
        tmp = disk_path.with_suffix(".tmp")
        tmp.write_bytes(raw)
        tmp.replace(disk_path)
    except Exception:
        if disk_path.is_file():
            data = json.loads(disk_path.read_text(encoding="utf-8"))
        else:
            raise

    with _LOCK:
        _MEM_SLEEPER[path] = (now_ts, data)
    return data


def _resolve_val(
    sleeper_id: str,
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
) -> dict[str, Any] | None:
    sid = str(sleeper_id)
    if sid.startswith("GSIS:"):
        return (val_universe.get("players") or {}).get(sid[5:])
    by_sid = val_universe.get("bySleeper") or {}
    if sid in by_sid:
        return by_sid[sid]
    rec = (sleeper_index or {}).get(sid) or {}
    gid = rec.get("gsis_id") or ""
    if gid and gid in (val_universe.get("players") or {}):
        return val_universe["players"][gid]
    nm = norm_name(rec.get("name") or "")
    if nm and nm in (val_universe.get("byName") or {}):
        return val_universe["byName"][nm]
    return None


def optimal_lineup_stats(
    player_ids: list[str],
    scoring: LeagueScoring,
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
    *,
    reserve_ids: set[str] | None = None,
) -> tuple[float, float, list[dict[str, Any]]]:
    """Select optimal starting lineup by projected PPG under league slots; return (mu, sd, starters)."""
    candidates = []
    res_set = reserve_ids or set()
    for pid in player_ids:
        pid_s = str(pid)
        v = _resolve_val(pid_s, sleeper_index, val_universe)
        rec = (sleeper_index or {}).get(pid_s) or {}
        pos = (v.get("pos") if v else rec.get("position") or "").upper()
        if pos not in ("QB", "RB", "WR", "TE"):
            continue
        inj = str(rec.get("injury_status") or "").lower()
        v_intel = (v.get("intel") or {}) if v else {}
        intel_ratio = float(
            v_intel["rosAvailabilityRatio"]
            if v_intel.get("rosAvailabilityRatio") is not None
            else (v["rosAvailabilityRatio"] if (v and v.get("rosAvailabilityRatio") is not None) else 1.0)
        )
        sev = str(v_intel.get("severity") or "ok") if v else "ok"
        ov_active = bool(v_intel.get("hasOverride")) and str(v_intel.get("status") or "").lower() == "active"
        if ov_active and pid_s not in res_set:
            avail = max(0.85, intel_ratio)
        elif pid_s in res_set or inj in ("out", "ir", "pup", "sus") or intel_ratio <= 0.05:
            avail = 0.0
        elif inj == "doubtful":
            avail = min(0.45, intel_ratio)
        elif inj == "questionable":
            avail = min(0.85, intel_ratio)
        elif sev in ("warn", "danger"):
            avail = min(1.0, intel_ratio)
        else:
            avail = 1.0
        raw_ppg = round(float(v["thesisPpg"]) if v else 4.5, 1)
        eff_ppg = round(raw_ppg * avail, 1)
        eff_sd = round((float(v["weeklySd"]) if v else 3.2) * (1.0 if avail > 0 else 0.0), 2)
        pl = (v.get("pillars") or {}) if v else {}
        candidates.append(
            {
                "sleeperId": pid_s,
                "gsisId": v["gsisId"] if v else "",
                "name": v["name"] if v else rec.get("name") or f"id {pid_s}",
                "pos": pos,
                "slot": pos,
                "rawPpg": raw_ppg,
                "avail": round(avail, 2),
                "ppg": eff_ppg,
                "sd": eff_sd,
                "intrinsic": v["intrinsicValue"] if v else 150,
                "comps": (pl.get("comps") or {}).get("mid") if pl else None,
                "market": v.get("marketValue") if v else None,
                "cost": (pl.get("cost") or {}).get("mid") if pl else None,
                "injury": rec.get("injury_status") or (v.get("injury") or "" if v else ""),
                "synthetic": False,
            }
        )

    candidates.sort(key=lambda x: -x["ppg"])
    used: set[str] = set()
    chosen: list[dict[str, Any]] = []

    def pick_slots(allowed: tuple[str, ...], count: int, slot_label: str) -> None:
        picked = 0
        for c in candidates:
            if picked >= count:
                break
            if c["sleeperId"] in used or c["pos"] not in allowed:
                continue
            used.add(c["sleeperId"])
            c_copy = dict(c)
            c_copy["slot"] = slot_label
            chosen.append(c_copy)
            picked += 1

    slots = scoring.starting_slots
    pick_slots(("QB",), slots.get("QB", 1), "QB")
    pick_slots(("RB",), slots.get("RB", 2), "RB")
    pick_slots(("WR",), slots.get("WR", 2), "WR")
    pick_slots(("TE",), slots.get("TE", 1), "TE")
    pick_slots(("WR", "TE"), slots.get("REC_FLEX", 0), "REC_FLEX")
    pick_slots(("RB", "WR", "TE"), slots.get("FLEX", 1), "FLEX")
    pick_slots(("QB", "RB", "WR", "TE"), slots.get("SUPER_FLEX", 0), "SUPER_FLEX")

    # Explicit K/DEF starter slots when the league uses them so sum(chosen) == (mu, sd)
    for idx_k in range(int(slots.get("K", 0) or 0)):
        chosen.append(
            {
                "sleeperId": "",
                "gsisId": "",
                "name": "League K Baseline" if idx_k == 0 else f"League K Baseline {idx_k + 1}",
                "pos": "K",
                "slot": "K",
                "rawPpg": 8.2,
                "avail": 1.0,
                "ppg": 8.2,
                "sd": 3.8,
                "intrinsic": 0,
                "comps": None,
                "market": 0,
                "cost": None,
                "injury": "",
                "synthetic": True,
            }
        )
    for idx_d in range(int(slots.get("DEF", 0) or 0)):
        chosen.append(
            {
                "sleeperId": "",
                "gsisId": "",
                "name": "League DEF Baseline" if idx_d == 0 else f"League DEF Baseline {idx_d + 1}",
                "pos": "DEF",
                "slot": "DEF",
                "rawPpg": 7.8,
                "avail": 1.0,
                "ppg": 7.8,
                "sd": 4.5,
                "intrinsic": 0,
                "comps": None,
                "market": 0,
                "cost": None,
                "injury": "",
                "synthetic": True,
            }
        )

    mu = round(sum(c["ppg"] for c in chosen), 1)
    var = sum((c["sd"] ** 2) for c in chosen)
    return mu, round(math.sqrt(max(16.0, var)), 2), chosen


def _xorshift32(seed: int):
    state = seed & 0xFFFFFFFF or 20261204
    while True:
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= (state >> 17) & 0xFFFFFFFF
        state ^= (state << 5) & 0xFFFFFFFF
        yield state / 4294967296.0


def _extract_championship_bracket(
    playoff_bracket: list[dict[str, Any]] | None,
) -> tuple[list[dict[str, Any]], int | None, set[int], set[int]]:
    """Extract ordered championship-path nodes, final matchup ID, playoff roster IDs, and bye roster IDs."""
    if not playoff_bracket:
        return [], None, set(), set()
    by_m: dict[int, dict[str, Any]] = {}
    for node in playoff_bracket:
        if isinstance(node, dict) and node.get("m") is not None:
            by_m[int(node["m"])] = node
    if not by_m:
        return [], None, set(), set()

    # Locate the Championship matchup: explicit placement p == 1, else highest-round winners-only node
    champ_node = next((n for n in by_m.values() if int(n.get("p") or 0) == 1), None)
    if champ_node is None:
        win_only = [
            n for n in by_m.values()
            if not (isinstance(n.get("t1_from"), dict) and "l" in n["t1_from"])
            and not (isinstance(n.get("t2_from"), dict) and "l" in n["t2_from"])
        ]
        if win_only:
            champ_node = max(win_only, key=lambda n: (int(n.get("r") or 0), -int(n.get("m") or 0)))
    if champ_node is None:
        return [], None, set(), set()

    champ_m = int(champ_node["m"])
    keep_ms: set[int] = set()
    stack = [champ_m]
    while stack:
        cur_m = stack.pop()
        if cur_m in keep_ms or cur_m not in by_m:
            continue
        keep_ms.add(cur_m)
        nd = by_m[cur_m]
        for fk in ("t1_from", "t2_from"):
            src = nd.get(fk)
            if isinstance(src, dict) and src.get("w") is not None:
                stack.append(int(src["w"]))

    nodes = sorted((by_m[m] for m in keep_ms), key=lambda n: (int(n.get("r") or 0), int(n.get("m") or 0)))
    in_playoffs: set[int] = set()
    r1_teams: set[int] = set()
    bye_teams: set[int] = set()
    for nd in nodes:
        rnd = int(nd.get("r") or 1)
        for tk in ("t1", "t2", "w", "l"):
            val = nd.get(tk)
            if val is not None:
                rid = int(val)
                in_playoffs.add(rid)
                if rnd == 1 and tk in ("t1", "t2"):
                    r1_teams.add(rid)
    for nd in nodes:
        if int(nd.get("r") or 1) >= 2:
            for tk, fk in (("t1", "t1_from"), ("t2", "t2_from")):
                if nd.get(tk) is not None and not nd.get(fk):
                    rid = int(nd[tk])
                    if rid not in r1_teams:
                        bye_teams.add(rid)
    return nodes, champ_m, in_playoffs, bye_teams


def simulate_league_odds(
    teams_state: list[dict[str, Any]],
    *,
    remaining_matchups: list[list[tuple[int, int]]],
    playoff_teams: int = 6,
    league_average_match: bool = False,
    playoff_seed_type: int = 0,
    live_week_overrides: dict[int, dict[int, dict[str, float]]] | None = None,
    playoff_bracket: list[dict[str, Any]] | None = None,
    draws: int = 2000,
    seed: int = 20261204,
) -> dict[int, dict[str, float]]:
    """Deterministic Monte Carlo simulation of remaining regular season + 4/6/8-team or live Sleeper playoff brackets.

    Supports dual-win League Median formats (league_average_match=True),
    in-progress weekly banked points + remaining starter projections,
    fixed-bracket vs re-seeded playoffs (playoff_seed_type=1),
    and live Sleeper winners_bracket simulation (W15-W17).
    """
    if not teams_state:
        return {}
    rids = [int(t["roster_id"]) for t in teams_state]
    mu_map = {int(t["roster_id"]): max(40.0, float(t.get("weeklyMu") or 90.0)) for t in teams_state}
    sd_map = {int(t["roster_id"]): max(8.0, float(t.get("weeklySd") or 18.0)) for t in teams_state}
    base_w = {int(t["roster_id"]): float(t.get("wins") or 0) + 0.5 * float(t.get("ties") or 0) for t in teams_state}
    base_pf = {int(t["roster_id"]): float(t.get("pf") or 0.0) for t in teams_state}
    live_ovr = live_week_overrides or {}

    rng = _xorshift32(seed)

    def randn() -> float:
        u1 = max(1e-9, next(rng))
        u2 = next(rng)
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)

    def score_team(rid: int) -> float:
        return max(20.0, mu_map.get(rid, 90.0) + sd_map.get(rid, 18.0) * randn())

    title_wins = {rid: 0 for rid in rids}
    playoff_apps = {rid: 0 for rid in rids}
    bye_apps = {rid: 0 for rid in rids}
    total_wins = {rid: 0.0 for rid in rids}
    total_med_wins = {rid: 0.0 for rid in rids}
    n_playoffs = max(2, min(len(rids), int(playoff_teams or 6)))

    # Live Sleeper winners_bracket mode (W15-W17): regular season is locked, simulate live playoff bracket
    champ_nodes, champ_m, bracket_in, bracket_byes = _extract_championship_bracket(playoff_bracket)
    if champ_nodes and champ_m is not None:
        wk0_live = live_ovr.get(0) or {}
        active_round = min((int(n.get("r") or 1) for n in champ_nodes if n.get("w") is None), default=99)
        for _ in range(draws):
            for r in rids:
                total_wins[r] += base_w[r]
                if r in bracket_in:
                    playoff_apps[r] += 1
                if r in bracket_byes:
                    bye_apps[r] += 1
            winners: dict[int, int] = {}
            for nd in champ_nodes:
                m_id = int(nd["m"])
                if nd.get("w") is not None:
                    winners[m_id] = int(nd["w"])
                    continue
                t1 = int(nd["t1"]) if nd.get("t1") is not None else winners.get(int((nd.get("t1_from") or {}).get("w") or 0))
                t2 = int(nd["t2"]) if nd.get("t2") is not None else winners.get(int((nd.get("t2_from") or {}).get("w") or 0))
                if t1 is None and t2 is None:
                    continue
                if t2 is None:
                    winners[m_id] = t1
                    continue
                if t1 is None:
                    winners[m_id] = t2
                    continue
                is_active_rnd = int(nd.get("r") or 1) == active_round
                if is_active_rnd and t1 in wk0_live:
                    ov1 = wk0_live[t1]
                    s1 = ov1["banked"] + (max(0.0, ov1["remMu"] + ov1["remSd"] * randn()) if ov1["remMu"] > 0 else 0.0)
                else:
                    s1 = score_team(t1)
                if is_active_rnd and t2 in wk0_live:
                    ov2 = wk0_live[t2]
                    s2 = ov2["banked"] + (max(0.0, ov2["remMu"] + ov2["remSd"] * randn()) if ov2["remMu"] > 0 else 0.0)
                else:
                    s2 = score_team(t2)
                winners[m_id] = t1 if s1 >= s2 else t2
            champ = winners.get(champ_m)
            if champ in title_wins:
                title_wins[champ] += 1

        out: dict[int, dict[str, float]] = {}
        for r in rids:
            out[r] = {
                "titlePct": round(100.0 * title_wins[r] / draws, 1),
                "playoffPct": round(100.0 * playoff_apps[r] / draws, 1),
                "byePct": round(100.0 * bye_apps[r] / draws, 1),
                "expWins": round(total_wins[r] / draws, 1),
                "expMedWins": 0.0,
            }
        return out

    for _ in range(draws):
        w = dict(base_w)
        med_w = {rid: 0.0 for rid in rids}
        pf = dict(base_pf)
        for wk_idx, pairs in enumerate(remaining_matchups):
            wk_live = live_ovr.get(wk_idx) or {}
            wk_scores: dict[int, float] = {}
            for rid in rids:
                if rid in wk_live:
                    ov = wk_live[rid]
                    rem = max(0.0, ov["remMu"] + ov["remSd"] * randn()) if ov["remMu"] > 0 else 0.0
                    wk_scores[rid] = ov["banked"] + rem
                else:
                    wk_scores[rid] = score_team(rid)
                pf[rid] += wk_scores[rid]

            for a, b in pairs:
                sa = wk_scores.get(a, score_team(a))
                sb = wk_scores.get(b, score_team(b))
                if sa > sb + 1e-9:
                    w[a] += 1.0
                elif sb > sa + 1e-9:
                    w[b] += 1.0
                else:
                    w[a] += 0.5
                    w[b] += 0.5

            if league_average_match and wk_scores:
                med = statistics.median(wk_scores.values())
                for rid, sc_val in wk_scores.items():
                    if sc_val > med + 1e-9:
                        w[rid] += 1.0
                        med_w[rid] += 1.0
                    elif sc_val < med - 1e-9:
                        pass
                    else:
                        w[rid] += 0.5
                        med_w[rid] += 0.5

        ranked = sorted(rids, key=lambda r: (w[r], pf[r]), reverse=True)
        for r in rids:
            total_wins[r] += w[r]
            total_med_wins[r] += med_w[r]
        seeds = ranked[:n_playoffs]
        for r in seeds:
            playoff_apps[r] += 1

        # Playoff bracket simulation (supports 8-team, 6-team, 4-team, 2-team; reseed vs fixed)
        if n_playoffs >= 8:
            q1 = (0, seeds[0]) if score_team(seeds[0]) >= score_team(seeds[7]) else (7, seeds[7])
            q2 = (3, seeds[3]) if score_team(seeds[3]) >= score_team(seeds[4]) else (4, seeds[4])
            q3 = (1, seeds[1]) if score_team(seeds[1]) >= score_team(seeds[6]) else (6, seeds[6])
            q4 = (2, seeds[2]) if score_team(seeds[2]) >= score_team(seeds[5]) else (5, seeds[5])
            if playoff_seed_type == 1:
                rem_s = sorted((q1, q2, q3, q4), key=lambda x: x[0])
                sf1 = rem_s[0][1] if score_team(rem_s[0][1]) >= score_team(rem_s[3][1]) else rem_s[3][1]
                sf2 = rem_s[1][1] if score_team(rem_s[1][1]) >= score_team(rem_s[2][1]) else rem_s[2][1]
            else:
                sf1 = q1[1] if score_team(q1[1]) >= score_team(q2[1]) else q2[1]
                sf2 = q3[1] if score_team(q3[1]) >= score_team(q4[1]) else q4[1]
            champ = sf1 if score_team(sf1) >= score_team(sf2) else sf2
        elif n_playoffs >= 6:
            bye_apps[seeds[0]] += 1
            bye_apps[seeds[1]] += 1
            qf1 = (2, seeds[2]) if score_team(seeds[2]) >= score_team(seeds[5]) else (5, seeds[5])
            qf2 = (3, seeds[3]) if score_team(seeds[3]) >= score_team(seeds[4]) else (4, seeds[4])
            if playoff_seed_type == 1:
                opp_for_1 = qf1[1] if qf1[0] > qf2[0] else qf2[1]
                opp_for_2 = qf2[1] if qf1[0] > qf2[0] else qf1[1]
            else:
                opp_for_1 = qf2[1]
                opp_for_2 = qf1[1]
            sf1 = seeds[0] if score_team(seeds[0]) >= score_team(opp_for_1) else opp_for_1
            sf2 = seeds[1] if score_team(seeds[1]) >= score_team(opp_for_2) else opp_for_2
            champ = sf1 if score_team(sf1) >= score_team(sf2) else sf2
        elif n_playoffs >= 4:
            sf1 = seeds[0] if score_team(seeds[0]) >= score_team(seeds[3]) else seeds[3]
            sf2 = seeds[1] if score_team(seeds[1]) >= score_team(seeds[2]) else seeds[2]
            champ = sf1 if score_team(sf1) >= score_team(sf2) else sf2
        else:
            champ = seeds[0] if score_team(seeds[0]) >= score_team(seeds[1]) else seeds[1]
        title_wins[champ] += 1

    out = {}
    for r in rids:
        out[r] = {
            "titlePct": round(100.0 * title_wins[r] / draws, 1),
            "playoffPct": round(100.0 * playoff_apps[r] / draws, 1),
            "byePct": round(100.0 * bye_apps[r] / draws, 1),
            "expWins": round(total_wins[r] / draws, 1),
            "expMedWins": round(total_med_wins[r] / draws, 1),
        }
    return out


def _compute_team_sensitivity(
    teams_state: list[dict[str, Any]],
    target_rid: int,
    *,
    remaining_matchups: list[list[tuple[int, int]]],
    playoff_teams: int = 6,
    league_average_match: bool = False,
    playoff_seed_type: int = 0,
    live_week_overrides: dict[int, dict[int, dict[str, float]]] | None = None,
    playoff_bracket: list[dict[str, Any]] | None = None,
    base_playoff_pct: float,
    base_title_pct: float,
    base_bye_pct: float,
    base_mu: float,
    draws: int = 400,
    seed: int = 20261204,
) -> list[dict[str, Any]]:
    """Fast (<15ms) deterministic Common-Random-Numbers sensitivity check for -5 / 0 / +5 / +10 PPG on `target_rid`."""
    if not teams_state:
        return []
    rids = [int(t["roster_id"]) for t in teams_state]
    if target_rid not in rids:
        return []
    deltas = (-5, 0, 5, 10)
    if playoff_bracket:
        base_s = simulate_league_odds(
            teams_state,
            remaining_matchups=[],
            playoff_teams=playoff_teams,
            league_average_match=False,
            playoff_seed_type=playoff_seed_type,
            live_week_overrides=live_week_overrides,
            playoff_bracket=playoff_bracket,
            draws=draws,
            seed=seed,
        ).get(target_rid, {})
        rows_b: list[dict[str, Any]] = []
        for dv in deltas:
            if dv == 0:
                po, ti, by = round(base_playoff_pct, 1), round(base_title_pct, 1), round(base_bye_pct, 1)
            else:
                mod = [
                    ({**t, "weeklyMu": max(40.0, float(t.get("weeklyMu") or 90.0) + float(dv))} if int(t["roster_id"]) == target_rid else t)
                    for t in teams_state
                ]
                sim_d = simulate_league_odds(
                    mod,
                    remaining_matchups=[],
                    playoff_teams=playoff_teams,
                    league_average_match=False,
                    playoff_seed_type=playoff_seed_type,
                    live_week_overrides=live_week_overrides,
                    playoff_bracket=playoff_bracket,
                    draws=draws,
                    seed=seed,
                ).get(target_rid, {})
                po = round(base_playoff_pct, 1)
                ti = round(max(0.0, min(100.0, base_title_pct + (sim_d.get("titlePct", 0.0) - base_s.get("titlePct", 0.0)))), 1)
                by = round(base_bye_pct, 1)
            rows_b.append(
                {
                    "deltaPpg": dv,
                    "label": "Current" if dv == 0 else f"{dv:+d} PPG",
                    "weeklyMu": round(max(40.0, base_mu + float(dv)), 1),
                    "playoffPct": po,
                    "titlePct": ti,
                    "byePct": by,
                    "deltaPlayoff": round(po - base_playoff_pct, 1),
                    "deltaTitle": round(ti - base_title_pct, 1),
                    "isCurrent": dv == 0,
                }
            )
        return rows_b

    n_teams = len(rids)
    rid_to_idx = {r: i for i, r in enumerate(rids)}
    t_idx = rid_to_idx[target_rid]
    idx_range = list(range(n_teams))
    other_idxs = [i for i in idx_range if i != t_idx]

    mus = [max(40.0, float(t.get("weeklyMu") or 90.0)) for t in teams_state]
    sds = [max(8.0, float(t.get("weeklySd") or 18.0)) for t in teams_state]
    base_w = [float(t.get("wins") or 0) + 0.5 * float(t.get("ties") or 0) for t in teams_state]
    base_pf = [float(t.get("pf") or 0.0) for t in teams_state]
    live_ovr = live_week_overrides or {}
    n_playoffs = max(2, min(n_teams, int(playoff_teams or 6)))
    target_mus = tuple(max(40.0, mus[t_idx] + float(dv)) for dv in deltas)

    # Pre-index schedule and live overrides for tight inner-loop execution
    sched_indexed: list[tuple[list[tuple[int, int]], int | None, list[tuple[float, float, float] | None]]] = []
    for wk_idx, pairs in enumerate(remaining_matchups):
        other_pairs: list[tuple[int, int]] = []
        t_opp: int | None = None
        for a, b in pairs:
            ia = rid_to_idx.get(a)
            ib = rid_to_idx.get(b)
            if ia is None or ib is None:
                continue
            if ia == t_idx:
                t_opp = ib
            elif ib == t_idx:
                t_opp = ia
            else:
                other_pairs.append((ia, ib))
        wk_live = live_ovr.get(wk_idx) or {}
        live_list: list[tuple[float, float, float] | None] = [None] * n_teams
        for r, ov in wk_live.items():
            ir = rid_to_idx.get(r)
            if ir is not None:
                live_list[ir] = (float(ov["banked"]), float(ov["remMu"]), float(ov["remSd"]))
        sched_indexed.append((other_pairs, t_opp, live_list))

    gauss = random.Random(seed).gauss
    po_cnt = [0, 0, 0, 0]
    ti_cnt = [0, 0, 0, 0]
    by_cnt = [0, 0, 0, 0]
    mid_hi = n_teams // 2
    mid_lo = mid_hi - 1
    is_even = (n_teams % 2) == 0
    t_sd = sds[t_idx]

    for _ in range(draws):
        shared_w = base_w[:]
        shared_pf = base_pf[:]
        wk_target_scores: list[tuple[float, float, float, float]] = []
        wk_other_scores: list[list[float]] = []
        wk_other_sorted: list[list[float] | None] = []
        wk_t_opp: list[int | None] = []

        for other_pairs, t_opp, live_list in sched_indexed:
            scores = [0.0] * n_teams
            for i in other_idxs:
                lv = live_list[i]
                if lv is not None:
                    banked, rmu, rsd = lv
                    rem = rmu + rsd * gauss(0.0, 1.0) if rmu > 0.0 else 0.0
                    sc = banked + (rem if rem > 0.0 else 0.0)
                else:
                    sc = mus[i] + sds[i] * gauss(0.0, 1.0)
                    if sc < 20.0:
                        sc = 20.0
                scores[i] = sc
                shared_pf[i] += sc

            lv_t = live_list[t_idx]
            if lv_t is not None:
                banked, rmu, rsd = lv_t
                rem = rmu + rsd * gauss(0.0, 1.0) if rmu > 0.0 else 0.0
                sc_l = banked + (rem if rem > 0.0 else 0.0)
                t_scs = (sc_l, sc_l, sc_l, sc_l)
            else:
                zt = gauss(0.0, 1.0)
                s0 = target_mus[0] + t_sd * zt
                s1 = target_mus[1] + t_sd * zt
                s2 = target_mus[2] + t_sd * zt
                s3 = target_mus[3] + t_sd * zt
                t_scs = (
                    s0 if s0 > 20.0 else 20.0,
                    s1 if s1 > 20.0 else 20.0,
                    s2 if s2 > 20.0 else 20.0,
                    s3 if s3 > 20.0 else 20.0,
                )

            for ia, ib in other_pairs:
                sa = scores[ia]
                sb = scores[ib]
                if sa > sb + 1e-9:
                    shared_w[ia] += 1.0
                elif sb > sa + 1e-9:
                    shared_w[ib] += 1.0
                else:
                    shared_w[ia] += 0.5
                    shared_w[ib] += 0.5

            wk_target_scores.append(t_scs)
            wk_other_scores.append(scores)
            wk_t_opp.append(t_opp)
            wk_other_sorted.append(sorted(scores[i] for i in other_idxs) if league_average_match else None)

        # Pre-draw per-team playoff round scores for non-target teams once
        z1 = [gauss(0.0, 1.0) for _ in idx_range]
        z2 = [gauss(0.0, 1.0) for _ in idx_range]
        z3 = [gauss(0.0, 1.0) for _ in idx_range]
        p1 = [max(20.0, mus[i] + sds[i] * z1[i]) for i in idx_range]
        p2 = [max(20.0, mus[i] + sds[i] * z2[i]) for i in idx_range]
        p3 = [max(20.0, mus[i] + sds[i] * z3[i]) for i in idx_range]
        z1_t, z2_t, z3_t = z1[t_idx], z2[t_idx], z3[t_idx]

        for di in (0, 1, 2, 3):
            w = shared_w[:]
            pf = shared_pf[:]
            for wi in range(len(wk_target_scores)):
                t_sc = wk_target_scores[wi][di]
                pf[t_idx] += t_sc
                opp = wk_t_opp[wi]
                scores = wk_other_scores[wi]
                if opp is not None:
                    so = scores[opp]
                    if t_sc > so + 1e-9:
                        w[t_idx] += 1.0
                    elif so > t_sc + 1e-9:
                        w[opp] += 1.0
                    else:
                        w[t_idx] += 0.5
                        w[opp] += 0.5
                if league_average_match:
                    ov = wk_other_sorted[wi]
                    if ov is not None:
                        vals = ov[:]
                        vals.append(t_sc)
                        vals.sort()
                        med = (vals[mid_lo] + vals[mid_hi]) * 0.5 if is_even else vals[mid_hi]
                        for i in other_idxs:
                            sc_o = scores[i]
                            if sc_o > med + 1e-9:
                                w[i] += 1.0
                            elif sc_o >= med - 1e-9:
                                w[i] += 0.5
                        if t_sc > med + 1e-9:
                            w[t_idx] += 1.0
                        elif t_sc >= med - 1e-9:
                            w[t_idx] += 0.5

            # Combined sort key avoids tuple allocation overhead
            ranked = sorted(idx_range, key=lambda i: w[i] * 100000.0 + pf[i], reverse=True)
            seeds = ranked[:n_playoffs]
            if t_idx in seeds:
                po_cnt[di] += 1

            tm = target_mus[di]
            p1[t_idx] = max(20.0, tm + t_sd * z1_t)
            p2[t_idx] = max(20.0, tm + t_sd * z2_t)
            p3[t_idx] = max(20.0, tm + t_sd * z3_t)

            if n_playoffs >= 8:
                q1 = (0, seeds[0]) if p1[seeds[0]] >= p1[seeds[7]] else (7, seeds[7])
                q2 = (3, seeds[3]) if p1[seeds[3]] >= p1[seeds[4]] else (4, seeds[4])
                q3 = (1, seeds[1]) if p1[seeds[1]] >= p1[seeds[6]] else (6, seeds[6])
                q4 = (2, seeds[2]) if p1[seeds[2]] >= p1[seeds[5]] else (5, seeds[5])
                if playoff_seed_type == 1:
                    rem_s = sorted((q1, q2, q3, q4), key=lambda x: x[0])
                    sf1 = rem_s[0][1] if p2[rem_s[0][1]] >= p2[rem_s[3][1]] else rem_s[3][1]
                    sf2 = rem_s[1][1] if p2[rem_s[1][1]] >= p2[rem_s[2][1]] else rem_s[2][1]
                else:
                    sf1 = q1[1] if p2[q1[1]] >= p2[q2[1]] else q2[1]
                    sf2 = q3[1] if p2[q3[1]] >= p2[q4[1]] else q4[1]
                champ = sf1 if p3[sf1] >= p3[sf2] else sf2
            elif n_playoffs >= 6:
                s0, s1, s2, s3, s4, s5 = seeds[0], seeds[1], seeds[2], seeds[3], seeds[4], seeds[5]
                if t_idx == s0 or t_idx == s1:
                    by_cnt[di] += 1
                if p1[s2] >= p1[s5]:
                    qf1_rk, qf1_tm = 2, s2
                else:
                    qf1_rk, qf1_tm = 5, s5
                if p1[s3] >= p1[s4]:
                    qf2_rk, qf2_tm = 3, s3
                else:
                    qf2_rk, qf2_tm = 4, s4
                if playoff_seed_type == 1:
                    if qf1_rk > qf2_rk:
                        opp1, opp2 = qf1_tm, qf2_tm
                    else:
                        opp1, opp2 = qf2_tm, qf1_tm
                else:
                    opp1, opp2 = qf2_tm, qf1_tm
                sf1 = s0 if p2[s0] >= p2[opp1] else opp1
                sf2 = s1 if p2[s1] >= p2[opp2] else opp2
                champ = sf1 if p3[sf1] >= p3[sf2] else sf2
            elif n_playoffs >= 4:
                sf1 = seeds[0] if p2[seeds[0]] >= p2[seeds[3]] else seeds[3]
                sf2 = seeds[1] if p2[seeds[1]] >= p2[seeds[2]] else seeds[2]
                champ = sf1 if p3[sf1] >= p3[sf2] else sf2
            else:
                champ = seeds[0] if p3[seeds[0]] >= p3[seeds[1]] else seeds[1]

            if champ == t_idx:
                ti_cnt[di] += 1

    inv_draws = 100.0 / float(draws)
    base_po_s = po_cnt[1] * inv_draws
    base_ti_s = ti_cnt[1] * inv_draws
    base_by_s = by_cnt[1] * inv_draws

    rows: list[dict[str, Any]] = []
    for di, dv in enumerate(deltas):
        if dv == 0:
            po = round(base_playoff_pct, 1)
            ti = round(base_title_pct, 1)
            by = round(base_bye_pct, 1)
        else:
            po = round(max(0.0, min(100.0, base_playoff_pct + (po_cnt[di] * inv_draws - base_po_s))), 1)
            ti = round(max(0.0, min(100.0, base_title_pct + (ti_cnt[di] * inv_draws - base_ti_s))), 1)
            by = round(max(0.0, min(100.0, base_bye_pct + (by_cnt[di] * inv_draws - base_by_s))), 1)
        rows.append(
            {
                "deltaPpg": dv,
                "label": "Current" if dv == 0 else f"{dv:+d} PPG",
                "weeklyMu": round(max(40.0, base_mu + float(dv)), 1),
                "playoffPct": po,
                "titlePct": ti,
                "byePct": by,
                "deltaPlayoff": round(po - base_playoff_pct, 1),
                "deltaTitle": round(ti - base_title_pct, 1),
                "isCurrent": dv == 0,
            }
        )
    return rows


def _build_remaining_schedule_with_live(
    league_id: str,
    roster_ids: list[int],
    start_week: int,
    playoff_start: int,
    sleeper_index: dict[str, dict[str, Any]] | None = None,
    val_universe: dict[str, Any] | None = None,
) -> tuple[list[list[tuple[int, int]]], dict[int, dict[int, dict[str, float]]], int | None]:
    """Fetch scheduled matchups for remaining weeks plus live in-progress week projections."""
    weeks = list(range(max(1, start_week), max(1, playoff_start)))
    if not weeks:
        return [], {}, None
    schedule: list[list[tuple[int, int]]] = []
    live_overrides: dict[int, dict[int, dict[str, float]]] = {}
    live_week: int | None = None
    found: dict[int, Any] = {}

    def _one(w: int):
        try:
            return w, cached_sleeper_json(f"/league/{league_id}/matchups/{w}", ttl=300)
        except Exception:
            return w, None

    with ThreadPoolExecutor(max_workers=4) as pool:
        for w, payload in pool.map(_one, weeks):
            found[w] = payload

    for idx, w in enumerate(weeks):
        games = found.get(w)
        pairs: list[tuple[int, int]] = []
        if isinstance(games, list):
            by_mid: dict[int, list[int]] = {}
            for g in games:
                if isinstance(g, dict) and g.get("matchup_id") is not None and g.get("roster_id") is not None:
                    by_mid.setdefault(int(g["matchup_id"]), []).append(int(g["roster_id"]))
            for rlist in by_mid.values():
                if len(rlist) == 2:
                    pairs.append((rlist[0], rlist[1]))

            # If this week already has live points, project only starters whose NFL team hasn't played yet
            has_live_pts = any(float(g.get("points") or 0.0) > 0.0 for g in games if isinstance(g, dict))
            if has_live_pts and sleeper_index is not None and val_universe is not None:
                live_week = w
                teams_played: set[str] = set()
                for g in games:
                    for pid, ppts in (g.get("players_points") or {}).items():
                        if float(ppts or 0.0) > 0.0:
                            tm = str(((sleeper_index.get(str(pid)) or {}).get("team")) or "").upper()
                            if tm:
                                teams_played.add(tm)

                wk_ovr: dict[int, dict[str, float]] = {}
                for g in games:
                    if not isinstance(g, dict) or g.get("roster_id") is None:
                        continue
                    rid = int(g["roster_id"])
                    banked = float(g.get("points") or 0.0)
                    rem_mu = 0.0
                    rem_var = 0.0
                    rem_cnt = 0
                    for pid, spts in zip(g.get("starters") or [], g.get("starters_points") or []):
                        if float(spts or 0.0) != 0.0 or not pid or str(pid) == "0":
                            continue
                        rec = sleeper_index.get(str(pid)) or {}
                        nfl_tm = str(rec.get("team") or "").upper()
                        inj = str(rec.get("injury_status") or "").lower()
                        pos = str(rec.get("position") or "").upper()
                        if (not nfl_tm) or (nfl_tm in teams_played) or inj in ("out", "ir", "pup", "sus"):
                            continue
                        if pos == "K":
                            rem_mu += 8.2
                            rem_var += 3.8 ** 2
                            rem_cnt += 1
                        elif pos == "DEF":
                            rem_mu += 7.8
                            rem_var += 4.5 ** 2
                            rem_cnt += 1
                        elif pos in ("QB", "RB", "WR", "TE"):
                            v = _resolve_val(str(pid), sleeper_index, val_universe)
                            rem_mu += float(v["thesisPpg"]) if v else 5.5
                            rem_var += (float(v["weeklySd"]) if v else 3.5) ** 2
                            rem_cnt += 1
                    wk_ovr[rid] = {
                        "banked": round(banked, 2),
                        "remMu": round(rem_mu, 2),
                        "remSd": round(math.sqrt(rem_var), 2) if rem_var > 0 else 0.0,
                        "remCount": rem_cnt,
                        "week": w,
                    }
                live_overrides[idx] = wk_ovr

        if not pairs and len(roster_ids) >= 2:
            # Deterministic round-robin rotation fallback
            rot = roster_ids[idx % len(roster_ids) :] + roster_ids[: idx % len(roster_ids)]
            for i in range(0, len(rot) - 1, 2):
                pairs.append((rot[i], rot[i + 1]))
        if pairs:
            schedule.append(pairs)
    return schedule, live_overrides, live_week


def _build_remaining_schedule(
    league_id: str,
    roster_ids: list[int],
    current_week: int,
    playoff_start: int,
) -> list[list[tuple[int, int]]]:
    """Fetch scheduled matchups for remaining regular-season weeks (or synthesize round-robin)."""
    sched, _, _ = _build_remaining_schedule_with_live(league_id, roster_ids, current_week, playoff_start)
    return sched


def _fetch_transactions_summary(
    league_id: str,
    max_week: int,
    roster_labels: dict[int, str],
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[int, dict[str, int]]]:
    """Fetch completed trades & activity counts across weeks 1..max_week."""
    weeks = list(range(1, max(2, min(18, max_week + 1))))
    activity: dict[int, dict[str, int]] = {rid: {"trades": 0, "waivers": 0} for rid in roster_labels}
    trades: list[dict[str, Any]] = []
    market_idx = val_universe.get("marketIndex") or {}

    def _one(w: int):
        try:
            return w, cached_sleeper_json(f"/league/{league_id}/transactions/{w}", ttl=900)
        except Exception:
            return w, []

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_one, weeks))

    for wk, txs in results:
        if not isinstance(txs, list):
            continue
        for t in txs:
            if not isinstance(t, dict) or t.get("status") != "complete":
                continue
            ttype = t.get("type")
            rids = [int(r) for r in (t.get("roster_ids") or []) if r is not None]
            if ttype in ("waiver", "free_agent"):
                for r in rids:
                    if r in activity:
                        activity[r]["waivers"] += 1
            elif ttype == "trade":
                for r in rids:
                    if r in activity:
                        activity[r]["trades"] += 1
                sides: dict[int, list[dict[str, Any]]] = {r: [] for r in rids}
                adds = t.get("adds") or {}
                for pid, to_rid in adds.items():
                    rid = int(to_rid)
                    v = _resolve_val(str(pid), sleeper_index, val_universe)
                    rec = (sleeper_index or {}).get(str(pid)) or {}
                    sides.setdefault(rid, []).append(
                        {
                            "kind": "player",
                            "sleeperId": str(pid),
                            "gsisId": v["gsisId"] if v else "",
                            "name": v["name"] if v else rec.get("name") or f"id {pid}",
                            "intrinsic": v["intrinsicValue"] if v else 0,
                            "market": v["marketValue"] if v and v.get("marketValue") else 0,
                        }
                    )
                for dp in t.get("draft_picks") or []:
                    to_rid = int(dp.get("owner_id") or 0)
                    season = str(dp.get("season") or "2027")
                    rnd = int(dp.get("round") or 1)
                    if rnd > 5:
                        continue  # skip startup draft slot swaps
                    pv = pick_market_value(market_idx, season, rnd, "Mid")
                    sides.setdefault(to_rid, []).append(
                        {
                            "kind": "pick",
                            "name": f"{season} Rd {rnd}",
                            "intrinsic": pv,
                            "market": pv,
                        }
                    )
                non_empty = [(r, items) for r, items in sides.items() if items]
                if len(non_empty) >= 2:
                    (r1, s1), (r2, s2) = non_empty[0], non_empty[1]
                    t1_int = sum(x["intrinsic"] for x in s1)
                    t2_int = sum(x["intrinsic"] for x in s2)
                    t1_mkt = sum(x["market"] for x in s1)
                    t2_mkt = sum(x["market"] for x in s2)
                    s1_txt = ", ".join(x["name"] for x in s1[:4])
                    s2_txt = ", ".join(x["name"] for x in s2[:4])
                    diff_int = t1_int - t2_int
                    trades.append(
                        {
                            "week": wk,
                            "teamA": roster_labels.get(r1, f"Roster {r1}"),
                            "teamB": roster_labels.get(r2, f"Roster {r2}"),
                            "sideA": s1,
                            "sideB": s2,
                            "sideAIntrinsic": t1_int,
                            "sideBIntrinsic": t2_int,
                            "sideAMarket": t1_mkt,
                            "sideBMarket": t2_mkt,
                            "summary": f"{roster_labels.get(r1, r1)} got {s1_txt} ⇄ {roster_labels.get(r2, r2)} got {s2_txt}",
                            "deltaLabel": f"DCF {t1_int:,} vs {t2_int:,} · Mkt {t1_mkt:,} vs {t2_mkt:,}",
                            "gsisIds": [x["gsisId"] for x in (s1 + s2) if x.get("gsisId")],
                            "sleeperIds": [x["sleeperId"] for x in (s1 + s2) if x.get("sleeperId")],
                            "diffIntrinsic": diff_int,
                        }
                    )

    trades.sort(key=lambda x: -x["week"])
    return trades, activity


def get_cached_league_intelligence(
    league_id: str,
    mine_ids: list[int] | None,
    val_universe: dict[str, Any],
    *,
    current_week: int = 13,
    draws: int = 2000,
) -> dict[str, Any] | None:
    prefix = f"{league_id}|{tuple(mine_ids or [])}|{id(val_universe)}|{current_week}|{draws}"
    now_ts = time.time()
    with _LOCK:
        for k, (ts, val) in _INTEL_CACHE.items():
            if k == prefix or k.startswith(prefix + "|"):
                if (now_ts - ts) < SLEEPER_TTL:
                    return val
    return None


def _score_team_roster(
    pids: list[str],
    *,
    scoring: LeagueScoring,
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
    reserve_ids: set[str],
    taxi_ids: set[str],
    picks: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute optimal lineup projection, auditable per-player asset table, and equity totals."""
    mu, sd, opt_starters = optimal_lineup_stats(
        pids, scoring, sleeper_index, val_universe, reserve_ids=reserve_ids
    )
    starter_map = {s["sleeperId"]: s for s in opt_starters if s.get("sleeperId")}
    player_intrinsic = 0
    player_market = 0
    pos_intrinsic: dict[str, int] = {"QB": 0, "RB": 0, "WR": 0, "TE": 0}
    ages: list[float] = []
    assets: list[dict[str, Any]] = []
    seen_pid: set[str] = set()

    for pid in pids:
        pid_s = str(pid)
        if pid_s in seen_pid:
            continue
        seen_pid.add(pid_s)
        v = _resolve_val(pid_s, sleeper_index, val_universe)
        srec = (sleeper_index or {}).get(pid_s) or {}
        if not v:
            continue
        iv = int(v["intrinsicValue"])
        mv = int(v["marketValue"]) if v.get("marketValue") else 0
        player_intrinsic += iv
        player_market += mv
        if v["pos"] in pos_intrinsic:
            pos_intrinsic[v["pos"]] += iv
        if v.get("age"):
            ages.append(float(v["age"]))

        st_row = starter_map.get(pid_s)
        if st_row:
            slot_tag = "STARTER"
            opt_slot = st_row["slot"]
            avail = st_row["avail"]
            eff_ppg = st_row["ppg"]
            eff_sd = st_row["sd"]
        else:
            slot_tag = "IR" if pid_s in reserve_ids else ("TAXI" if pid_s in taxi_ids else "BENCH")
            opt_slot = ""
            inj_s = str(srec.get("injury_status") or "").lower()
            intel_r = float(v.get("rosAvailabilityRatio") if v.get("rosAvailabilityRatio") is not None else 1.0)
            avail = 0.0 if (pid_s in reserve_ids or inj_s in ("out", "ir", "pup", "sus") or intel_r <= 0.05) else round(intel_r, 2)
            eff_ppg = round(float(v["thesisPpg"]) * avail, 2)
            eff_sd = round(float(v["weeklySd"]) * (1.0 if avail > 0 else 0.0), 2)

        pl = v.get("pillars") or {}
        assets.append(
            {
                "sleeperId": pid_s,
                "gsisId": v["gsisId"],
                "name": v["name"],
                "pos": v["pos"],
                "team": v["team"],
                "age": v["age"],
                "slotTag": slot_tag,
                "optSlot": opt_slot,
                "rawPpg": round(float(v["thesisPpg"]), 2),
                "avail": round(avail, 2),
                "effPpg": eff_ppg,
                "sd": eff_sd,
                "intrinsic": iv,
                "comps": (pl.get("comps") or {}).get("mid"),
                "market": v.get("marketValue"),
                "cost": (pl.get("cost") or {}).get("mid"),
                "mispricing": v.get("mispricing"),
                "mispricingPct": v.get("mispricingPct"),
                "signal": v.get("signal"),
                "ppg": round(float(v["thesisPpg"]), 2),
                "injury": srec.get("injury_status") or (v.get("injury") or ""),
            }
        )

    role_order = {"STARTER": 0, "BENCH": 1, "TAXI": 2, "IR": 3}
    assets.sort(key=lambda x: (role_order.get(x["slotTag"], 9), -x["intrinsic"]))
    picks_val = sum(int(p.get("value") or 0) for p in picks)
    pos_intrinsic["PICK"] = picks_val
    tot_intrinsic = player_intrinsic + picks_val
    tot_market = player_market + picks_val
    avg_age = round(sum(ages) / len(ages), 1) if ages else 26.0
    return {
        "mu": mu,
        "sd": sd,
        "optStarters": opt_starters,
        "assets": assets,
        "playerIntrinsic": player_intrinsic,
        "playerMarket": player_market,
        "picksValue": picks_val,
        "intrinsicValue": tot_intrinsic,
        "marketValue": tot_market,
        "netEdge": tot_intrinsic - tot_market,
        "posIntrinsic": pos_intrinsic,
        "avgAge": avg_age,
    }


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _slot_allows_pos(slot: str, pos: str) -> bool:
    s = (slot or "").upper()
    p = (pos or "").upper()
    if s == p:
        return True
    if s == "SUPER_FLEX":
        return p in ("QB", "RB", "WR", "TE")
    if s == "FLEX":
        return p in ("RB", "WR", "TE")
    if s == "REC_FLEX":
        return p in ("WR", "TE")
    return False


def build_weekly_matchup_audit(
    *,
    my_team: dict[str, Any],
    teams_enriched: list[dict[str, Any]],
    snapshot: dict[str, Any],
    scoring: LeagueScoring,
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
    league_id: str,
    audit_week: int,
    remaining_schedule: list[list[tuple[int, int]]],
    live_week: int | None = None,
    live_week_overrides: dict[int, dict[int, dict[str, float]]] | None = None,
    matchups_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compare your ACTUAL Sleeper starting lineup against Razzle's Optimal Lineup and this week's opponent."""
    my_rid = int(my_team["roster_id"])
    by_rid = {int(t["roster_id"]): t for t in teams_enriched}
    is_live = live_week is not None and int(live_week) == int(audit_week)

    # Pull weekly matchup payload (usually already RAM-cached from schedule builder)
    matchups: list[dict[str, Any]] = []
    if matchups_override is not None:
        matchups = list(matchups_override)
    elif league_id and not str(league_id).startswith("unit_"):
        try:
            raw_m = cached_sleeper_json(f"/league/{league_id}/matchups/{audit_week}", ttl=300)
            if isinstance(raw_m, list):
                matchups = raw_m
        except Exception:
            matchups = []

    my_m_row = next((g for g in matchups if isinstance(g, dict) and int(g.get("roster_id") or -1) == my_rid), None)
    opp_m_row = None
    opp_rid: int | None = None
    if my_m_row and my_m_row.get("matchup_id") is not None:
        mid = my_m_row["matchup_id"]
        opp_m_row = next(
            (g for g in matchups if isinstance(g, dict) and g.get("matchup_id") == mid and int(g.get("roster_id") or -1) != my_rid),
            None,
        )
        if opp_m_row and opp_m_row.get("roster_id") is not None:
            opp_rid = int(opp_m_row["roster_id"])
    if opp_rid is None and remaining_schedule:
        for a, b in remaining_schedule[0]:
            if a == my_rid:
                opp_rid = b
                break
            if b == my_rid:
                opp_rid = a
                break

    opp_team = by_rid.get(opp_rid) if opp_rid is not None else None
    opp_label = opp_team["label"] if opp_team else "Bye / Open"

    # Resolve actual Sleeper starter IDs for my team (weekly matchup starters -> fallback snapshot starters)
    snap_team = next((t for t in (snapshot.get("teams") or []) if int(t.get("roster_id") or -1) == my_rid), None)
    if my_m_row and isinstance(my_m_row.get("starters"), list) and my_m_row["starters"]:
        actual_starter_ids = [str(p or "0") for p in my_m_row["starters"]]
    elif snap_team:
        actual_starter_ids = [str(e[0]) for e in (snap_team.get("starters") or []) if isinstance(e, tuple) and e[0]]
    else:
        actual_starter_ids = [str(s["sleeperId"]) for s in (my_team.get("optStarters") or []) if s.get("sleeperId")]

    starter_slots = [p for p in scoring.roster_positions if p not in ("BN", "IR", "TAXI")]
    reserve_set = set(my_team.get("reserveIds") or [])

    def _score_slot_player(pid_s: str, slot_lbl: str) -> dict[str, Any]:
        if not pid_s or pid_s == "0":
            return {
                "sleeperId": "",
                "gsisId": "",
                "name": f"Empty {slot_lbl} Slot",
                "pos": slot_lbl,
                "slot": slot_lbl,
                "ppg": 0.0,
                "sd": 0.0,
                "injury": "Empty",
                "empty": True,
                "synthetic": False,
            }
        rec = (sleeper_index or {}).get(pid_s) or {}
        pos = str(rec.get("position") or "").upper()
        v = _resolve_val(pid_s, sleeper_index, val_universe)
        if v:
            pos = v["pos"]
        if pos == "K" or slot_lbl == "K":
            return {
                "sleeperId": pid_s,
                "gsisId": "",
                "name": rec.get("name") or "League K Baseline",
                "pos": "K",
                "slot": "K",
                "ppg": 8.2,
                "sd": 3.8,
                "injury": rec.get("injury_status") or "",
                "empty": False,
                "synthetic": True,
            }
        if pos == "DEF" or slot_lbl == "DEF":
            return {
                "sleeperId": pid_s,
                "gsisId": "",
                "name": rec.get("name") or "League DEF Baseline",
                "pos": "DEF",
                "slot": "DEF",
                "ppg": 7.8,
                "sd": 4.5,
                "injury": "",
                "empty": False,
                "synthetic": True,
            }
        inj = str(rec.get("injury_status") or (v.get("injury") if v else "") or "")
        inj_l = inj.lower()
        v_intel = (v.get("intel") or {}) if v else {}
        intel_ratio = float(v_intel.get("rosAvailabilityRatio", 1.0)) if v_intel else 1.0
        sev = str(v_intel.get("severity") or "ok")
        ov_active = bool(v_intel.get("hasOverride")) and str(v_intel.get("status") or "").lower() == "active"
        if ov_active and pid_s not in reserve_set:
            avail = max(0.85, intel_ratio)
            inj = ""
        elif pid_s in reserve_set or inj_l in ("out", "ir", "pup", "sus", "season-ending ir") or intel_ratio <= 0.05:
            avail = 0.0
        elif inj_l == "doubtful":
            avail = min(0.45, intel_ratio)
        elif inj_l == "questionable":
            avail = min(0.85, intel_ratio)
        elif sev in ("warn", "danger"):
            avail = min(1.0, intel_ratio)
        else:
            avail = 1.0
        raw_ppg = round(float(v["thesisPpg"]) if v else 4.5, 1)
        eff_ppg = round(raw_ppg * avail, 1)
        eff_sd = round((float(v["weeklySd"]) if v else 3.2) * (1.0 if avail > 0 else 0.0), 2)
        return {
            "sleeperId": pid_s,
            "gsisId": v["gsisId"] if v else "",
            "name": v["name"] if v else (rec.get("name") or f"id {pid_s}"),
            "pos": pos or slot_lbl,
            "slot": slot_lbl,
            "ppg": eff_ppg,
            "sd": eff_sd,
            "injury": inj,
            "empty": False,
            "synthetic": False,
        }

    actual_starters: list[dict[str, Any]] = []
    for idx_s, pid_s in enumerate(actual_starter_ids):
        slot_lbl = starter_slots[idx_s] if idx_s < len(starter_slots) else "FLEX"
        actual_starters.append(_score_slot_player(pid_s, slot_lbl))

    # If Sleeper starters didn't include synthetic K/DEF that optimal_lineup_stats added (e.g., offline snapshot),
    # pad matching synthetic K/DEF slots so actual vs optimal stays strictly apples-to-apples
    opt_starters = list(my_team.get("optStarters") or [])
    opt_k = sum(1 for s in opt_starters if s.get("slot") == "K")
    act_k = sum(1 for s in actual_starters if s.get("slot") == "K")
    for _ in range(max(0, opt_k - act_k)):
        actual_starters.append({"sleeperId": "", "gsisId": "", "name": "League K Baseline", "pos": "K", "slot": "K", "ppg": 8.2, "sd": 3.8, "injury": "", "empty": False, "synthetic": True})
    opt_d = sum(1 for s in opt_starters if s.get("slot") == "DEF")
    act_d = sum(1 for s in actual_starters if s.get("slot") == "DEF")
    for _ in range(max(0, opt_d - act_d)):
        actual_starters.append({"sleeperId": "", "gsisId": "", "name": "League DEF Baseline", "pos": "DEF", "slot": "DEF", "ppg": 7.8, "sd": 4.5, "injury": "", "empty": False, "synthetic": True})

    my_actual_proj = round(sum(s["ppg"] for s in actual_starters), 1)
    my_actual_sd = round(math.sqrt(max(16.0, sum(s["sd"] ** 2 for s in actual_starters))), 2)
    my_optimal_proj = round(float(my_team["weeklyMu"]), 1)
    pts_left = round(max(0.0, my_optimal_proj - my_actual_proj), 1)

    # Identify concrete Start/Sit swaps (Bench players inside optStarters vs Actual starters outside optStarters)
    def _pkey(item: dict[str, Any]) -> str:
        return str(item.get("gsisId") or item.get("sleeperId") or item.get("name") or "")

    actual_keys = {_pkey(s) for s in actual_starters if not s.get("synthetic") and not s.get("empty")}
    opt_keys = {_pkey(s) for s in opt_starters if not s.get("synthetic")}

    bench_in = [s for s in opt_starters if not s.get("synthetic") and _pkey(s) not in actual_keys]
    starters_out = [s for s in actual_starters if not s.get("synthetic") and (s.get("empty") or _pkey(s) not in opt_keys)]
    bench_in.sort(key=lambda x: -float(x.get("ppg") or 0.0))
    starters_out.sort(key=lambda x: (0 if (x.get("empty") or str(x.get("injury") or "").lower() in ("out", "ir", "pup", "sus", "season-ending ir")) else 1, float(x.get("ppg") or 0.0)))

    swaps: list[dict[str, Any]] = []
    used_out: set[int] = set()
    for b in bench_in:
        best_j = None
        for j, st in enumerate(starters_out):
            if j in used_out:
                continue
            if _slot_allows_pos(st["slot"], b["pos"]):
                best_j = j
                break
        if best_j is None:
            for j, st in enumerate(starters_out):
                if j not in used_out:
                    best_j = j
                    break
        if best_j is None:
            continue
        st = starters_out[best_j]
        gain = round(float(b["ppg"]) - float(st["ppg"]), 1)
        st_inj = str(st.get("injury") or "")
        severe = st.get("empty") or st_inj.lower() in ("out", "ir", "pup", "sus", "doubtful", "season-ending ir")
        if gain < 0.5 and not severe:
            continue
        used_out.add(best_j)
        if st.get("empty"):
            reason = f"Fill empty {st['slot']} slot with {b['name']} ({b['ppg']:.1f} PPG)"
        elif severe:
            reason = f"{st['name']} is listed {st_inj} — start healthy {b['name']} ({b['ppg']:.1f} PPG)"
        else:
            reason = f"Bench {b['name']} ({b['ppg']:.1f} PPG) out-projects {st['name']} ({st['ppg']:.1f} PPG) by +{gain:.1f} PPG"
        swaps.append(
            {
                "benchName": b["name"],
                "benchGsis": b.get("gsisId") or "",
                "benchPos": b["pos"],
                "benchPpg": round(float(b["ppg"]), 1),
                "starterName": st["name"],
                "starterGsis": st.get("gsisId") or "",
                "starterSlot": st["slot"],
                "starterPpg": round(float(st["ppg"]), 1),
                "starterInjury": st_inj,
                "gainPpg": gain,
                "reason": reason,
            }
        )

    # Actionable alerts
    alerts: list[str] = []
    for st in actual_starters:
        if st.get("empty"):
            alerts.append(f"Empty {st['slot']} starting slot — fill before kickoff.")
        elif str(st.get("injury") or "").lower() in ("out", "ir", "pup", "sus", "season-ending ir", "doubtful", "questionable"):
            alerts.append(f"Medical watch: Starter {st['name']} ({st['pos']}) is listed {st['injury']}.")
    if pts_left >= 1.0 and swaps:
        alerts.append(f"{pts_left:.1f} projected PPG left on your bench across {len(swaps)} recommended swap(s).")
    if scoring.best_ball:
        alerts.append("Best Ball league — Sleeper automatically optimizes your highest weekly scorers.")
    if not alerts:
        alerts.append("Optimal lineup locked — active starters match Razzle's top projected lineup.")

    # Live points & win / median probabilities
    wk0_live = (live_week_overrides or {}).get(0) or {}
    my_lv = wk0_live.get(my_rid) if is_live else None
    opp_lv = wk0_live.get(opp_rid) if (is_live and opp_rid is not None) else None

    my_actual_pts = round(float(my_lv["banked"]), 1) if my_lv else (round(float(my_m_row.get("points") or 0.0), 1) if my_m_row else 0.0)
    opp_actual_pts = round(float(opp_lv["banked"]), 1) if opp_lv else (round(float(opp_m_row.get("points") or 0.0), 1) if opp_m_row else 0.0)

    if my_lv:
        my_eff_proj = round(my_lv["banked"] + my_lv["remMu"], 1)
        my_eff_sd = float(my_lv["remSd"])
    else:
        my_eff_proj = my_actual_proj if my_actual_proj > 0 else my_optimal_proj
        my_eff_sd = my_actual_sd

    if opp_lv:
        opp_proj = round(opp_lv["banked"] + opp_lv["remMu"], 1)
        opp_eff_sd = float(opp_lv["remSd"])
    elif opp_team:
        opp_proj = round(float(opp_team["weeklyMu"]), 1)
        opp_eff_sd = float(opp_team["weeklySd"])
    else:
        opp_proj = 0.0
        opp_eff_sd = 18.0

    if opp_rid is None:
        win_prob = 100.0
    elif is_live and my_eff_sd <= 0.01 and opp_eff_sd <= 0.01:
        win_prob = 100.0 if my_eff_proj > opp_proj + 1e-6 else (0.0 if my_eff_proj < opp_proj - 1e-6 else 50.0)
    else:
        comb_sd = math.sqrt(max(4.0, my_eff_sd ** 2 + opp_eff_sd ** 2))
        win_prob = round(max(1.0, min(99.0, 100.0 * _norm_cdf((my_eff_proj - opp_proj) / comb_sd))), 1)

    # Weekly League Median beat probability
    other_projs = []
    for t in teams_enriched:
        rid_t = int(t["roster_id"])
        if rid_t == my_rid:
            continue
        lv_t = wk0_live.get(rid_t) if is_live else None
        other_projs.append(round(lv_t["banked"] + lv_t["remMu"], 1) if lv_t else float(t["weeklyMu"]))
    league_med_proj = round(statistics.median(other_projs), 1) if other_projs else my_eff_proj
    med_sd = max(6.0, math.sqrt(my_eff_sd ** 2 + 49.0))
    median_beat_pct = round(max(1.0, min(99.0, 100.0 * _norm_cdf((my_eff_proj - league_med_proj) / med_sd))), 1)

    return {
        "week": int(audit_week),
        "isLive": bool(is_live),
        "opponentLabel": opp_label,
        "opponentRid": opp_rid,
        "myActualPts": my_actual_pts,
        "myActualProj": my_actual_proj,
        "myOptimalProj": my_optimal_proj,
        "myEffectiveProj": my_eff_proj,
        "oppActualPts": opp_actual_pts,
        "oppProj": opp_proj,
        "leagueMedianProj": league_med_proj,
        "winProbPct": win_prob,
        "medianBeatPct": median_beat_pct,
        "leagueAverageMatch": bool(scoring.league_average_match),
        "bestBall": bool(scoring.best_ball),
        "pointsLeftOnBench": pts_left,
        "swaps": swaps,
        "alerts": alerts[:5],
        "myActualStarters": actual_starters,
    }


def build_league_intelligence(
    snapshot: dict[str, Any],
    sleeper_index: dict[str, dict[str, Any]] | None,
    val_universe: dict[str, Any],
    *,
    current_week: int = 13,
    draws: int = 2000,
) -> dict[str, Any]:
    """Build full Sleeper Portfolio Desk, Monte Carlo Odds, Bureau profiles, precedent trades, and roster flags."""
    league = snapshot.get("league") or {}
    league_id = str(league.get("league_id") or "")
    scoring = compile_sleeper_scoring(league)
    cache_key = (
        f"{league_id}|{tuple(snapshot.get('mine') or [])}|{id(val_universe)}"
        f"|{current_week}|{draws}|{scoring.last_scored_leg}|{int(scoring.league_average_match)}"
    )
    with _LOCK:
        hit = _INTEL_CACHE.get(cache_key)
        if hit and (time.time() - hit[0]) < SLEEPER_TTL:
            return hit[1]
    market_idx = val_universe.get("marketIndex") or {}

    # Traded future picks (for dynasty portfolio net worth)
    try:
        traded_picks = cached_sleeper_json(f"/league/{league_id}/traded_picks", ttl=900) or []
    except Exception:
        traded_picks = []

    roster_ids = [int(t["roster_id"]) for t in (snapshot.get("teams") or [])]
    roster_labels = {int(t["roster_id"]): t.get("label") or f"Roster {t['roster_id']}" for t in (snapshot.get("teams") or [])}

    # Estimate each team's owned 2027-2028 R1-R3 picks in dynasty
    pick_counts: dict[int, list[dict[str, Any]]] = {rid: [] for rid in roster_ids}
    if scoring.is_dynasty:
        # Start with baseline 2027 & 2028 Rd 1-3 owned by each roster, then apply traded_picks
        owned: dict[tuple[str, int, int], int] = {}
        for yr in ("2027", "2028"):
            for rnd in (1, 2, 3):
                for orig_rid in roster_ids:
                    owned[(yr, rnd, orig_rid)] = orig_rid
        for tp in traded_picks:
            if not isinstance(tp, dict):
                continue
            yr = str(tp.get("season") or "")
            rnd = int(tp.get("round") or 0)
            orig = int(tp.get("roster_id") or 0)
            owner = int(tp.get("owner_id") or 0)
            if (yr, rnd, orig) in owned and owner in pick_counts:
                owned[(yr, rnd, orig)] = owner
        for (yr, rnd, _orig), owner in owned.items():
            pv = pick_market_value(market_idx, yr, rnd, "Mid")
            pick_counts[owner].append({"season": yr, "round": rnd, "label": f"{yr} Rd {rnd}", "value": pv})

    precedent_trades, activity = _fetch_transactions_summary(
        league_id, current_week, roster_labels, sleeper_index, val_universe
    )

    teams_enriched = []
    for team in snapshot.get("teams") or []:
        rid = int(team["roster_id"])
        rec_str = str(team.get("record") or "0-0")
        parts = rec_str.split("-")
        wins = int(team["wins"]) if team.get("wins") is not None else (int(parts[0]) if parts and parts[0].isdigit() else 0)
        losses = int(team["losses"]) if team.get("losses") is not None else (int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0)
        ties = int(team["ties"]) if team.get("ties") is not None else (int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0)
        pf = float(team.get("pf") or 0.0)
        reserve_ids = [str(x) for x in (team.get("reserve_ids") or []) if x]
        taxi_ids = [str(x) for x in (team.get("taxi_ids") or []) if x]

        all_entries = (team.get("starters") or []) + (team.get("bench") or [])
        pids = [str(e[0]) for e in all_entries if isinstance(e, tuple) and e[0]]

        team_picks = pick_counts.get(rid, [])
        scored = _score_team_roster(
            pids,
            scoring=scoring,
            sleeper_index=sleeper_index,
            val_universe=val_universe,
            reserve_ids=set(reserve_ids),
            taxi_ids=set(taxi_ids),
            picks=team_picks,
        )
        mu = scored["mu"]
        sd = scored["sd"]
        opt_starters = scored["optStarters"]
        assets = scored["assets"]
        picks_val = scored["picksValue"]
        tot_intrinsic = scored["intrinsicValue"]
        tot_market = scored["marketValue"]
        avg_age = scored["avgAge"]

        act = activity.get(rid, {"trades": 0, "waivers": 0})
        games_played = max(1.0, wins + losses + ties)
        win_pct = (wins + 0.5 * ties) / games_played
        # Bureau archetype & pressure score (0..100)
        if act["trades"] >= 3:
            archetype = "AGGRESSIVE"
        elif scoring.is_dynasty and avg_age <= 24.8 and win_pct < 0.45:
            archetype = "REBUILDING"
        elif win_pct >= 0.55 and avg_age >= 26.2:
            archetype = "WIN-NOW"
        elif act["waivers"] >= 14:
            archetype = "ACTIVE WIRE"
        else:
            archetype = "STEADY"

        # Bubble teams (win% 0.35-0.60) & aggressive traders have highest trade pressure
        bubble_tension = max(0.0, 1.0 - abs(win_pct - 0.50) * 3.2) * 45.0
        activity_tension = min(35.0, act["trades"] * 10.0 + act["waivers"] * 0.9)
        win_now_tension = 20.0 if (win_pct >= 0.55 and avg_age >= 26.0) else (10.0 if win_pct < 0.35 else 5.0)
        pressure = int(round(min(98.0, max(12.0, bubble_tension + activity_tension + win_now_tension))))
        pressure_tier = "Desperate" if pressure >= 70 else ("Motivated" if pressure >= 45 else "Comfortable")
        window_reason = (
            "Win-now veteran core (Win% ≥ 55%, avg age ≥ 26)"
            if (win_pct >= 0.55 and avg_age >= 26.0)
            else ("Rebuild window (Win% < 35%)" if win_pct < 0.35 else "Balanced contender window")
        )
        bubble_pts = round(bubble_tension, 1)
        activity_pts = round(activity_tension, 1)
        window_pts = round(win_now_tension, 1)
        pressure_breakdown = {
            "winPct": round(win_pct, 3),
            "gamesPlayed": int(wins + losses + ties),
            "trades": int(act["trades"]),
            "waivers": int(act["waivers"]),
            "avgAge": avg_age,
            "bubblePts": bubble_pts,
            "activityPts": activity_pts,
            "windowPts": window_pts,
            "windowReason": window_reason,
            "rawTotal": round(bubble_tension + activity_tension + win_now_tension, 1),
            "total": pressure,
            "tier": pressure_tier,
            "formula": (
                f"clamp({bubble_pts:.1f} bubble + {activity_pts:.1f} activity "
                f"+ {window_pts:.1f} window, 12..98) = {pressure}/100"
            ),
        }

        teams_enriched.append(
            {
                "roster_id": rid,
                "label": team.get("label") or f"Roster {rid}",
                "record": rec_str,
                "wins": wins,
                "losses": losses,
                "ties": ties,
                "h2hRecord": team.get("h2h_record"),
                "medianRecord": team.get("median_record"),
                "pf": round(pf, 1),
                "weeklyMu": mu,
                "weeklySd": sd,
                "optStarters": opt_starters,
                "playerIds": pids,
                "reserveIds": reserve_ids,
                "taxiIds": taxi_ids,
                "assets": assets,
                "picks": team_picks,
                "picksValue": picks_val,
                "playerIntrinsic": scored["playerIntrinsic"],
                "playerMarket": scored["playerMarket"],
                "posIntrinsic": scored["posIntrinsic"],
                "intrinsicValue": tot_intrinsic,
                "marketValue": tot_market,
                "netEdge": tot_intrinsic - tot_market,
                "avgAge": avg_age,
                "tradesCount": act["trades"],
                "waiversCount": act["waivers"],
                "archetype": archetype,
                "pressure": pressure,
                "pressureTier": pressure_tier,
                "pressureBreakdown": pressure_breakdown,
                "isMine": rid in set(snapshot.get("mine") or []),
            }
        )

    # Real-league Monte Carlo championship odds (honoring League Median, live scores, reseeding, and W15-W17 brackets)!
    start_wk = (scoring.last_scored_leg + 1) if scoring.last_scored_leg > 0 else current_week
    in_playoffs = start_wk >= scoring.playoff_week_start
    playoff_bracket: list[dict[str, Any]] | None = None
    if in_playoffs and league_id and not str(league_id).startswith("unit_"):
        try:
            wb = cached_sleeper_json(f"/league/{league_id}/winners_bracket", ttl=300)
            if isinstance(wb, list) and wb:
                playoff_bracket = wb
        except Exception:
            playoff_bracket = None

    rem_sched, live_ovr, live_week = _build_remaining_schedule_with_live(
        league_id,
        roster_ids,
        start_wk,
        scoring.playoff_week_start if not in_playoffs else (start_wk + 1),
        sleeper_index=sleeper_index,
        val_universe=val_universe,
    )
    mc_odds = simulate_league_odds(
        teams_enriched,
        remaining_matchups=[] if playoff_bracket else rem_sched,
        playoff_teams=scoring.playoff_teams,
        league_average_match=scoring.league_average_match,
        playoff_seed_type=scoring.playoff_seed_type,
        live_week_overrides=live_ovr,
        playoff_bracket=playoff_bracket,
        draws=draws,
    )
    wk0_ovr = live_ovr.get(0) or {}
    for t in teams_enriched:
        rid_t = t["roster_id"]
        o = mc_odds.get(rid_t, {"titlePct": 0.0, "playoffPct": 0.0, "byePct": 0.0, "expWins": float(t["wins"]), "expMedWins": 0.0})
        t["titlePct"] = o["titlePct"]
        t["playoffPct"] = o["playoffPct"]
        t["byePct"] = o.get("byePct", 0.0)
        t["expWins"] = o["expWins"]
        t["expMedWins"] = o.get("expMedWins", 0.0)
        lv = wk0_ovr.get(rid_t)
        if lv:
            t["liveWeekPts"] = lv["banked"]
            t["liveWeekProj"] = round(lv["banked"] + lv["remMu"], 1)
            t["liveRemStarters"] = lv["remCount"]
        else:
            t["liveWeekPts"] = None
            t["liveWeekProj"] = None
            t["liveRemStarters"] = 0

    teams_enriched.sort(
        key=lambda x: (
            -x["titlePct"],
            -x["playoffPct"],
            -(x["wins"] + 0.5 * x["ties"]),
            -x["pf"],
            -x["intrinsicValue"],
        )
    )

    # Roster flags, What-Changes-Your-Calculus sensitivity, Matchup Audit, & League Trade Targets
    mine_teams = [t for t in teams_enriched if t["isMine"]]
    flags: list[dict[str, Any]] = []
    targets: list[dict[str, Any]] = []
    weekly_audit: dict[str, Any] | None = None
    if mine_teams:
        my = mine_teams[0]
        my["sensitivity"] = _compute_team_sensitivity(
            teams_enriched,
            int(my["roster_id"]),
            remaining_matchups=[] if playoff_bracket else rem_sched,
            playoff_teams=scoring.playoff_teams,
            league_average_match=scoring.league_average_match,
            playoff_seed_type=scoring.playoff_seed_type,
            live_week_overrides=live_ovr,
            playoff_bracket=playoff_bracket,
            base_playoff_pct=float(my["playoffPct"]),
            base_title_pct=float(my["titlePct"]),
            base_bye_pct=float(my["byePct"]),
            base_mu=float(my["weeklyMu"]),
            draws=min(400, max(100, int(draws))),
        )
        audit_wk = live_week if live_week is not None else start_wk
        weekly_audit = build_weekly_matchup_audit(
            my_team=my,
            teams_enriched=teams_enriched,
            snapshot=snapshot,
            scoring=scoring,
            sleeper_index=sleeper_index,
            val_universe=val_universe,
            league_id=league_id,
            audit_week=audit_wk,
            remaining_schedule=rem_sched,
            live_week=live_week,
            live_week_overrides=live_ovr,
        )
        # 1. Undervalued cornerstone on your roster
        under = [a for a in my["assets"] if (a.get("mispricingPct") or 0) >= 12.0 and a["intrinsic"] >= 2000]
        under.sort(key=lambda x: -(x.get("mispricing") or 0))
        if under:
            a = under[0]
            flags.append(
                {
                    "kind": "edge-pos",
                    "tag": "Hold / Undervalued",
                    "player": a["name"],
                    "gsisId": a["gsisId"],
                    "detail": f"Your DCF ({a['intrinsic']:,}) sits {a['mispricingPct']:+.1f}% above market ({a['market']:,}).",
                }
            )
        # 2. Overvalued asset on your roster (market paying a premium vs your thesis)
        over = [a for a in my["assets"] if (a.get("mispricingPct") or 0) <= -12.0 and (a.get("market") or 0) >= 2500]
        over.sort(key=lambda x: (x.get("mispricing") or 0))
        if over:
            a = over[0]
            flags.append(
                {
                    "kind": "edge-neg",
                    "tag": "Market Premium",
                    "player": a["name"],
                    "gsisId": a["gsisId"],
                    "detail": f"Market ({a['market']:,}) prices him above your DCF ({a['intrinsic']:,}, {a['mispricingPct']:+.1f}%).",
                }
            )
        # 3. Injury exposure
        inj = [a for a in my["assets"] if a.get("injury")]
        if inj:
            a = inj[0]
            flags.append(
                {
                    "kind": "edge-warn",
                    "tag": f"Medical · {a['injury']}",
                    "player": a["name"],
                    "gsisId": a["gsisId"],
                    "detail": f"Listed {a['injury']} on Sleeper wire — impacts your optimal lineup ({my['weeklyMu']:.1f} proj pts).",
                }
            )

        # League-wide trade targets on rival rosters (mispriced under YOUR thesis + manager pressure!)
        for rival in teams_enriched:
            if rival["isMine"]:
                continue
            for a in rival["assets"]:
                if (a.get("mispricingPct") or 0) >= 12.0 and a["intrinsic"] >= 2800 and a.get("market"):
                    targets.append(
                        {
                            "player": a["name"],
                            "gsisId": a["gsisId"],
                            "pos": a["pos"],
                            "owner": rival["label"],
                            "ownerRid": rival["roster_id"],
                            "ownerArchetype": rival["archetype"],
                            "ownerPressure": rival["pressure"],
                            "intrinsic": a["intrinsic"],
                            "market": a["market"],
                            "edge": a["mispricing"],
                            "edgePct": a["mispricingPct"],
                        }
                    )
        targets.sort(key=lambda x: -(x["edge"] * (1.0 + x["ownerPressure"] / 200.0)))

    rem_week_nums = [] if playoff_bracket else list(range(max(1, start_wk), max(1, scoring.playoff_week_start)))[: len(rem_sched)]
    odds_math = {
        "draws": int(draws),
        "remainingWeeks": 0 if playoff_bracket else len(rem_sched),
        "remainingWeekNumbers": rem_week_nums,
        "gamesPerWeek": 2 if scoring.league_average_match else 1,
        "leagueAverageMatch": bool(scoring.league_average_match),
        "bestBall": bool(scoring.best_ball),
        "playoffTeams": int(scoring.playoff_teams),
        "playoffWeekStart": int(scoring.playoff_week_start),
        "inPlayoffs": bool(playoff_bracket),
        "reseed": bool(scoring.playoff_seed_type == 1),
        "reseedLabel": (
            "Re-seeded (#1 faces lowest surviving seed)"
            if scoring.playoff_seed_type == 1
            else "Fixed bracket"
        ),
        "liveWeek": live_week,
        "medianExplainer": (
            "Dual-win Median scoring: every team plays 2 games per week — 1 head-to-head matchup plus "
            "1 game against the weekly league median score. Steady, high-floor rosters gain an extra edge."
            if scoring.league_average_match
            else "Standard head-to-head scoring: 1 matchup win per week, with Points For (PF) breaking playoff tiebreakers."
        ),
    }

    out = {
        "leagueId": league_id,
        "leagueName": scoring.name,
        "scoring": scoring,
        "teams": teams_enriched,
        "mine": mine_teams[0] if mine_teams else None,
        "remainingSchedule": rem_sched,
        "playoffBracket": playoff_bracket,
        "liveWeek": live_week,
        "liveWeekOverrides": live_ovr,
        "oddsMath": odds_math,
        "weeklyAudit": weekly_audit,
        "precedentTrades": precedent_trades,
        "flags": flags,
        "tradeTargets": targets[:8],
        "draws": draws,
        "currentWeek": current_week,
    }
    with _LOCK:
        if len(_INTEL_CACHE) > 20:
            _INTEL_CACHE.clear()
        _INTEL_CACHE[cache_key] = (time.time(), out)
    return out


def evaluate_trade_sandbox(
    *,
    side_a_keys: list[str],
    side_b_keys: list[str],
    val_universe: dict[str, Any],
    league_intel: dict[str, Any] | None = None,
    team_a_rid: int | None = None,
    team_b_rid: int | None = None,
    sleeper_index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate a multi-asset (players + draft picks) trade across all 4 pillars + league MC odds delta."""
    market_idx = val_universe.get("marketIndex") or {}
    players_by_gsis = val_universe.get("players") or {}

    def resolve_asset(key: str) -> dict[str, Any] | None:
        k = (key or "").strip()
        if not k:
            return None
        if k.startswith("PICK:"):
            # Format: PICK:2027:1:Mid
            parts = k.split(":")
            season = parts[1] if len(parts) > 1 else "2027"
            rnd = int(parts[2]) if len(parts) > 2 else 1
            tier = parts[3] if len(parts) > 3 else "Mid"
            pv = pick_market_value(market_idx, season, rnd, tier)
            rnd_lbl = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}.get(rnd, f"{rnd}th")
            return {
                "kind": "pick",
                "key": k,
                "name": f"{season} {rnd_lbl} ({tier})",
                "pos": "PICK",
                "income": pv,
                "comps": pv,
                "precedent": pv,
                "cost": pv,
                "gsisId": "",
                "sleeperId": "",
                "injury": "",
            }
        v = players_by_gsis.get(k)
        if not v:
            return None
        p = v["pillars"]
        sid = v.get("sleeperId") or ""
        inj = ((sleeper_index or {}).get(sid) or {}).get("injury_status") or ""
        return {
            "kind": "player",
            "key": k,
            "name": v["name"],
            "pos": v["pos"],
            "team": v["team"],
            "gsisId": v["gsisId"],
            "sleeperId": sid,
            "income": p["income"]["mid"],
            "comps": p["comps"]["mid"] or p["income"]["mid"],
            "precedent": p["precedent"]["mid"] or p["comps"]["mid"] or p["income"]["mid"],
            "cost": p["cost"]["mid"],
            "ppg": v["thesisPpg"],
            "injury": inj,
        }

    assets_a = [a for a in (resolve_asset(k) for k in side_a_keys) if a]
    assets_b = [a for a in (resolve_asset(k) for k in side_b_keys) if a]

    def totals(items: list[dict[str, Any]]) -> dict[str, int]:
        return {
            "income": sum(int(x["income"]) for x in items),
            "comps": sum(int(x["comps"]) for x in items),
            "precedent": sum(int(x["precedent"]) for x in items),
            "cost": sum(int(x["cost"]) for x in items),
        }

    tot_a = totals(assets_a)
    tot_b = totals(assets_b)

    # League Monte Carlo championship-odds impact if teams selected
    odds_deltas: list[dict[str, Any]] = []
    if league_intel and team_a_rid and team_b_rid and team_a_rid != team_b_rid and (assets_a or assets_b):
        scoring = league_intel["scoring"]
        orig_teams = league_intel["teams"]
        a_sids = {x["sleeperId"] for x in assets_a if x.get("sleeperId")}
        b_sids = {x["sleeperId"] for x in assets_b if x.get("sleeperId")}

        mod_teams = []
        for t in orig_teams:
            rid = t["roster_id"]
            pids = list(t["playerIds"])
            if rid == team_a_rid:
                # Team A receives Side B, sends Side A
                pids = [p for p in pids if p not in a_sids] + [p for p in b_sids if p not in pids]
            elif rid == team_b_rid:
                # Team B receives Side A, sends Side B
                pids = [p for p in pids if p not in b_sids] + [p for p in a_sids if p not in pids]
            mu, sd, _ = optimal_lineup_stats(
                pids,
                scoring,
                sleeper_index,
                val_universe,
                reserve_ids=set(t.get("reserveIds") or []),
            )
            mod_teams.append({**t, "weeklyMu": mu, "weeklySd": sd})

        after_odds = simulate_league_odds(
            mod_teams,
            remaining_matchups=[] if league_intel.get("playoffBracket") else league_intel["remainingSchedule"],
            playoff_teams=scoring.playoff_teams,
            league_average_match=scoring.league_average_match,
            playoff_seed_type=scoring.playoff_seed_type,
            live_week_overrides=league_intel.get("liveWeekOverrides"),
            playoff_bracket=league_intel.get("playoffBracket"),
            draws=league_intel.get("draws", 2000),
        )
        for t in orig_teams:
            rid = t["roster_id"]
            aft = after_odds.get(rid, {})
            d_title = round((aft.get("titlePct") or 0.0) - t["titlePct"], 1)
            d_playoff = round((aft.get("playoffPct") or 0.0) - t["playoffPct"], 1)
            if rid in (team_a_rid, team_b_rid) or abs(d_title) >= 0.3:
                odds_deltas.append(
                    {
                        "roster_id": rid,
                        "label": t["label"],
                        "involved": rid in (team_a_rid, team_b_rid),
                        "beforeTitle": t["titlePct"],
                        "afterTitle": aft.get("titlePct", t["titlePct"]),
                        "deltaTitle": d_title,
                        "beforePlayoff": t["playoffPct"],
                        "afterPlayoff": aft.get("playoffPct", t["playoffPct"]),
                        "deltaPlayoff": d_playoff,
                    }
                )
        odds_deltas.sort(key=lambda x: (not x["involved"], -abs(x["deltaTitle"])))

    return {
        "sideA": assets_a,
        "sideB": assets_b,
        "totalsA": tot_a,
        "totalsB": tot_b,
        "deltaIncome": tot_b["income"] - tot_a["income"],
        "deltaPrecedent": tot_b["precedent"] - tot_a["precedent"],
        "deltaComps": tot_b["comps"] - tot_a["comps"],
        "deltaCost": tot_b["cost"] - tot_a["cost"],
        "oddsDeltas": odds_deltas,
    }


def simulate_league_moves(
    league_intel: dict[str, Any],
    moves: list[dict[str, Any]],
    val_universe: dict[str, Any],
    sleeper_index: dict[str, dict[str, Any]] | None = None,
    *,
    draws: int = 2000,
) -> dict[str, Any]:
    """Apply arbitrary player/pick moves across any teams/waivers and re-run league Monte Carlo."""
    scoring: LeagueScoring = league_intel["scoring"]
    market_idx = val_universe.get("marketIndex") or {}
    orig_teams = league_intel.get("teams") or []
    by_rid = {int(t["roster_id"]): t for t in orig_teams}

    state_pids: dict[int, list[str]] = {rid: list(t.get("playerIds") or []) for rid, t in by_rid.items()}
    state_res: dict[int, set[str]] = {rid: set(t.get("reserveIds") or []) for rid, t in by_rid.items()}
    state_taxi: dict[int, set[str]] = {rid: set(t.get("taxiIds") or []) for rid, t in by_rid.items()}
    state_picks: dict[int, list[dict[str, Any]]] = {rid: [dict(p) for p in (t.get("picks") or [])] for rid, t in by_rid.items()}
    touched_rids: set[int] = set()
    applied_count = 0

    for mv in moves or []:
        if not isinstance(mv, dict):
            continue
        kind = str(mv.get("kind") or "player")
        try:
            from_rid = int(mv.get("fromRid") or 0)
            to_rid = int(mv.get("toRid") or 0)
        except (TypeError, ValueError):
            continue
        if from_rid == to_rid:
            continue

        if kind == "pick":
            label = str(mv.get("label") or "").strip()
            season = str(mv.get("season") or "")
            rnd = int(mv.get("round") or 0)
            moved_pick = None
            if from_rid in state_picks:
                for idx_p, pk in enumerate(state_picks[from_rid]):
                    if (label and pk.get("label") == label) or (
                        season and rnd and str(pk.get("season")) == season and int(pk.get("round") or 0) == rnd
                    ):
                        moved_pick = state_picks[from_rid].pop(idx_p)
                        touched_rids.add(from_rid)
                        break
            elif from_rid == 0 and season and rnd:
                pv = pick_market_value(market_idx, season, rnd, "Mid")
                moved_pick = {"season": season, "round": rnd, "label": label or f"{season} Rd {rnd}", "value": pv}
            if moved_pick is not None:
                applied_count += 1
                if to_rid in state_picks:
                    state_picks[to_rid].append(moved_pick)
                    touched_rids.add(to_rid)
        else:
            sid = str(mv.get("sleeperId") or "").strip()
            gid = str(mv.get("gsisId") or "").strip()
            pid_key = sid or (f"GSIS:{gid}" if gid else "")
            if not pid_key:
                # Resolve via gsis lookup if only gsisId or name provided
                continue
            aliases = {x for x in (sid, gid, f"GSIS:{gid}" if gid else "") if x}
            if from_rid in state_pids:
                before_len = len(state_pids[from_rid])
                state_pids[from_rid] = [p for p in state_pids[from_rid] if p not in aliases]
                state_res[from_rid] -= aliases
                state_taxi[from_rid] -= aliases
                if len(state_pids[from_rid]) != before_len:
                    touched_rids.add(from_rid)
            if to_rid in state_pids:
                if not any(p in aliases for p in state_pids[to_rid]):
                    state_pids[to_rid].append(pid_key)
                touched_rids.add(to_rid)
            elif to_rid == 0 and from_rid in by_rid:
                pass
            applied_count += 1

    mod_teams_in = []
    scored_by_rid: dict[int, dict[str, Any]] = {}
    for t in orig_teams:
        rid = int(t["roster_id"])
        sc_res = _score_team_roster(
            state_pids[rid],
            scoring=scoring,
            sleeper_index=sleeper_index,
            val_universe=val_universe,
            reserve_ids=state_res[rid],
            taxi_ids=state_taxi[rid],
            picks=state_picks[rid],
        )
        scored_by_rid[rid] = sc_res
        mod_teams_in.append({**t, "weeklyMu": sc_res["mu"], "weeklySd": sc_res["sd"]})

    after_odds = simulate_league_odds(
        mod_teams_in,
        remaining_matchups=[] if league_intel.get("playoffBracket") else (league_intel.get("remainingSchedule") or []),
        playoff_teams=scoring.playoff_teams,
        league_average_match=scoring.league_average_match,
        playoff_seed_type=scoring.playoff_seed_type,
        live_week_overrides=league_intel.get("liveWeekOverrides"),
        playoff_bracket=league_intel.get("playoffBracket"),
        draws=draws,
    )

    sim_teams: list[dict[str, Any]] = []
    for t in orig_teams:
        rid = int(t["roster_id"])
        sc_res = scored_by_rid[rid]
        aft = after_odds.get(rid, {})
        aft_title = float(aft.get("titlePct", t["titlePct"]))
        aft_playoff = float(aft.get("playoffPct", t["playoffPct"]))
        aft_bye = float(aft.get("byePct", t.get("byePct", 0.0)))
        aft_expw = float(aft.get("expWins", t["expWins"]))

        old_starter_keys = {s.get("gsisId") or s.get("sleeperId") or s["name"] for s in (t.get("optStarters") or []) if not s.get("synthetic")}
        new_starter_keys = {s.get("gsisId") or s.get("sleeperId") or s["name"] for s in sc_res["optStarters"] if not s.get("synthetic")}
        added_starters = [
            f"{s['slot']}: {s['name']} ({s['ppg']:.1f})"
            for s in sc_res["optStarters"]
            if (not s.get("synthetic")) and (s.get("gsisId") or s.get("sleeperId") or s["name"]) not in old_starter_keys
        ]
        dropped_starters = [
            f"{s['slot']}: {s['name']} ({s['ppg']:.1f})"
            for s in (t.get("optStarters") or [])
            if (not s.get("synthetic")) and (s.get("gsisId") or s.get("sleeperId") or s["name"]) not in new_starter_keys
        ]

        sim_teams.append(
            {
                "roster_id": rid,
                "label": t["label"],
                "isMine": t["isMine"],
                "record": t["record"],
                "h2hRecord": t.get("h2hRecord"),
                "medianRecord": t.get("medianRecord"),
                "pf": t["pf"],
                "archetype": t["archetype"],
                "pressure": t["pressure"],
                "pressureTier": t["pressureTier"],
                "pressureBreakdown": t.get("pressureBreakdown"),
                "beforeTitle": t["titlePct"],
                "afterTitle": aft_title,
                "deltaTitle": round(aft_title - t["titlePct"], 1),
                "beforePlayoff": t["playoffPct"],
                "afterPlayoff": aft_playoff,
                "deltaPlayoff": round(aft_playoff - t["playoffPct"], 1),
                "beforeBye": t.get("byePct", 0.0),
                "afterBye": aft_bye,
                "deltaBye": round(aft_bye - t.get("byePct", 0.0), 1),
                "beforeExpWins": t["expWins"],
                "afterExpWins": aft_expw,
                "deltaExpWins": round(aft_expw - t["expWins"], 1),
                "beforeMu": t["weeklyMu"],
                "afterMu": sc_res["mu"],
                "deltaMu": round(sc_res["mu"] - t["weeklyMu"], 2),
                "beforeSd": t["weeklySd"],
                "afterSd": sc_res["sd"],
                "beforeIntrinsic": t["intrinsicValue"],
                "afterIntrinsic": sc_res["intrinsicValue"],
                "deltaIntrinsic": sc_res["intrinsicValue"] - t["intrinsicValue"],
                "beforeMarket": t["marketValue"],
                "afterMarket": sc_res["marketValue"],
                "deltaMarket": sc_res["marketValue"] - t["marketValue"],
                "playerIntrinsic": sc_res["playerIntrinsic"],
                "playerMarket": sc_res["playerMarket"],
                "picksValue": sc_res["picksValue"],
                "posIntrinsic": sc_res["posIntrinsic"],
                "optStarters": sc_res["optStarters"],
                "assets": sc_res["assets"],
                "picks": state_picks[rid],
                "addedStarters": added_starters,
                "droppedStarters": dropped_starters,
                "touched": rid in touched_rids,
            }
        )

    sim_teams.sort(key=lambda x: (-x["afterTitle"], -x["afterPlayoff"], -x["afterIntrinsic"]))

    # Grounded staff verdict (zero AI/LLM/chatbot copy)
    verdict: list[dict[str, str]] = []
    if touched_rids:
        touched_list = [x for x in sim_teams if x["touched"]]
        biggest_title = max(touched_list, key=lambda x: x["deltaTitle"])
        biggest_eq = max(touched_list, key=lambda x: x["deltaIntrinsic"])
        fmt_note = " Dual-win Median scoring magnifies every +PPG starter bump." if scoring.league_average_match else ""
        verdict.append(
            {
                "staff": "Razzle",
                "tone": "razzle",
                "body": (
                    f"{biggest_title['label']} gains the sharpest championship push ({biggest_title['beforeTitle']:.1f}% → "
                    f"{biggest_title['afterTitle']:.1f}%, {biggest_title['deltaTitle']:+.1f} pp) across {applied_count} staged move(s).{fmt_note}"
                ),
            }
        )
        verdict.append(
            {
                "staff": "Octo",
                "tone": "octo",
                "body": (
                    f"Net DCF shift leader: {biggest_eq['label']} ({biggest_eq['deltaIntrinsic']:+,} Intrinsic, "
                    f"{biggest_eq['deltaMarket']:+,} Market, {biggest_eq['deltaMu']:+.1f} starter PPG)."
                ),
            }
        )
        rivals = [x for x in touched_list if not x["isMine"]]
        if rivals:
            r0 = max(rivals, key=lambda x: x["pressure"])
            verdict.append(
                {
                    "staff": "Bones",
                    "tone": "bones",
                    "body": f"{r0['label']} sits at {r0['pressure']}/100 pressure ({r0['archetype']}) — {r0['deltaPlayoff']:+.1f} pp playoff swing under these moves.",
                }
            )
    else:
        verdict.append(
            {
                "staff": "Razzle",
                "tone": "razzle",
                "body": "Move players, draft picks, or waivers between any teams below to see live lineup math and championship odds shift.",
            }
        )

    return {
        "leagueId": league_intel["leagueId"],
        "leagueName": league_intel["leagueName"],
        "formatBadge": scoring.format_badge,
        "isDynasty": scoring.is_dynasty,
        "leagueAverageMatch": scoring.league_average_match,
        "movesApplied": applied_count,
        "movedTeamRids": sorted(touched_rids),
        "teams": sim_teams,
        "verdict": verdict,
    }
