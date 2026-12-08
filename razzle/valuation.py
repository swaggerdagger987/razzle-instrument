"""Four-pillar CBV valuation engine powered by 8 niche football levers + live 2015–2026 accounting."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
import threading
from pathlib import Path
from typing import Any

from razzle.headshots import headshot_url_for_player, resolve_sleeper_player
from razzle.intel import get_all_intel_summaries
from razzle.market import load_market_index, lookup_market, norm_name
from razzle.scoring import LeagueScoring, default_scoring
from razzle.stats_sync import resolve_nfl_data_file
from razzle.thesis import UserThesis

ROOT = Path(__file__).resolve().parents[1]
NFL_DATA = ROOT / "screener" / "data" / "nfl"
ENGINE_DATA = ROOT / "screener" / "data" / "engine"

_CACHE_LOCK = threading.Lock()
_BASE_DATA: dict[str, Any] | None = None
_VAL_CACHE: dict[str, dict[str, Any]] = {}


def clear_valuation_cache() -> None:
    with _CACHE_LOCK:
        _VAL_CACHE.clear()


def reload_base_accounting() -> None:
    """Drop cached NFL accounting packs and valuations so newly synced weekly files load immediately."""
    global _BASE_DATA
    with _CACHE_LOCK:
        _BASE_DATA = None
        _VAL_CACHE.clear()

# Positional aging curve parameters: (peak_age, pre_peak_slope, post_peak_decay)
AGE_CURVE = {
    "QB": (28.0, 0.025, 0.012),
    "RB": (24.5, 0.030, 0.048),
    "WR": (27.0, 0.032, 0.020),
    "TE": (27.0, 0.035, 0.022),
}

DURABILITY_GAMES = {"QB": 15.8, "RB": 14.3, "WR": 15.2, "TE": 15.0}

POS_VALUE_SCALE = {
    "dynasty_sf": {"QB": 1.24, "RB": 1.04, "WR": 1.08, "TE": 0.92},
    "dynasty_1qb": {"QB": 0.72, "RB": 1.08, "WR": 1.12, "TE": 0.96},
    "redraft_sf": {"QB": 1.15, "RB": 1.08, "WR": 1.04, "TE": 0.90},
    "redraft_1qb": {"QB": 0.68, "RB": 1.12, "WR": 1.08, "TE": 0.92},
}


def _safe_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _load_base_accounting() -> dict[str, Any]:
    global _BASE_DATA
    with _CACHE_LOCK:
        if _BASE_DATA is not None:
            return _BASE_DATA

    p26 = _safe_json(resolve_nfl_data_file("2026.json")).get("players") or []
    p25 = _safe_json(NFL_DATA / "2025.json").get("players") or []
    p24 = _safe_json(NFL_DATA / "2024.json").get("players") or []
    w26 = _safe_json(resolve_nfl_data_file("2026-weeks.json")).get("weeks") or {}
    w25 = _safe_json(NFL_DATA / "2025-weeks.json").get("weeks") or {}
    meta = _safe_json(NFL_DATA / "player-meta.json").get("players") or {}
    eng_snap = _safe_json(ENGINE_DATA / "screener.json").get("players") or {}
    eng_det = _safe_json(ENGINE_DATA / "player-details.json").get("players") or {}

    by26 = {r["gsisId"]: r for r in p26 if r.get("gsisId")}
    by25 = {r["gsisId"]: r for r in p25 if r.get("gsisId")}
    by24 = {r["gsisId"]: r for r in p24 if r.get("gsisId")}

    weekly_ppr: dict[str, list[float]] = {}
    for weeks_dict in (w25, w26):
        for rows in weeks_dict.values():
            for row in rows:
                gid = row.get("gsisId")
                val = row.get("ppr")
                if gid and val is not None:
                    weekly_ppr.setdefault(gid, []).append(float(val))

    team_ppr: dict[str, float] = {}
    for row in p26 or p25:
        tm = str(row.get("team") or "").upper()
        if tm:
            team_ppr[tm] = team_ppr.get(tm, 0.0) + float(row.get("ppr") or 0.0)

    universe: dict[str, dict[str, Any]] = {}
    for gid, row in by26.items():
        universe[gid] = dict(row)
    for gid, erow in eng_snap.items():
        if gid not in universe:
            r25 = by25.get(gid) or {}
            universe[gid] = {
                "gsisId": gid,
                "name": erow.get("name") or r25.get("name") or gid,
                "pos": erow.get("pos") or r25.get("pos") or "",
                "team": erow.get("team") or r25.get("team") or "",
                "age": r25.get("age"),
                "gp": 0,
                "ppr": 0.0,
                "ppg": 0.0,
            }
    for gid, r25 in by25.items():
        if gid not in universe and float(r25.get("ppr") or 0) >= 25.0:
            universe[gid] = {
                "gsisId": gid,
                "name": r25.get("name") or gid,
                "pos": r25.get("pos") or "",
                "team": r25.get("team") or "",
                "age": (int(r25["age"]) + 1) if r25.get("age") is not None else None,
                "gp": 0,
                "ppr": 0.0,
                "ppg": 0.0,
            }

    bundle = {
        "universe": universe,
        "by26": by26,
        "by25": by25,
        "by24": by24,
        "w26": w26,
        "weeklyPpr": weekly_ppr,
        "teamPpr": team_ppr,
        "meta": meta,
        "engSnap": eng_snap,
        "engDet": eng_det,
    }
    with _CACHE_LOCK:
        _BASE_DATA = bundle
    return bundle


def age_multiplier(pos: str, age: float, *, rb_cliff: int = 0) -> float:
    """Positional aging curve factor at a given age, modulated by user's RB Cliff lever."""
    p = pos.upper()
    peak, pre_slope, post_decay = AGE_CURVE.get(p, (26.0, 0.03, 0.03))
    if p == "RB" and rb_cliff != 0:
        # -100 = harsh Age 24 cliff (peak 22.5, decay 0.088); +100 = Marathon (peak 26.5, decay 0.022)
        t = rb_cliff / 100.0
        peak = 24.5 + 2.0 * t
        post_decay = max(0.020, 0.048 * (1.0 - 0.62 * t))
    diff = float(age) - peak
    if diff <= 0:
        return max(0.76, min(1.06, 1.0 + 0.012 * abs(diff) - pre_slope * 0.25 * max(0.0, abs(diff) - 2.0)))
    return max(0.16, math.exp(-post_decay * (diff ** 1.65)))


def _draft_capital_score(draft_pick: int | None, pos: str) -> float:
    if draft_pick is None or draft_pick <= 0:
        base = 18.0
    else:
        base = max(16.0, min(100.0, 100.0 * math.exp(-0.0125 * (float(draft_pick) - 1.0))))
    if pos == "QB" and draft_pick and draft_pick <= 32:
        base = min(100.0, base * 1.06)
    return round(base, 1)


def _cost_approach_range(
    draft_pick: int | None,
    years_exp: int | None,
    pos: str,
    blended_ppg: float,
    rep_ppg: float,
    is_dynasty: bool,
    is_superflex: bool,
    draft_faith: int = 0,
) -> dict[str, Any]:
    if draft_pick is not None and draft_pick > 0:
        nfl_cap_val = 8200.0 * math.exp(-0.0175 * (float(draft_pick) - 1.0)) + 450.0
        if pos == "QB" and is_superflex and draft_pick <= 32:
            nfl_cap_val *= 1.18
        elif pos == "QB" and not is_superflex:
            nfl_cap_val *= 0.72
        cap_label = f"NFL Pick #{int(draft_pick)}"
    else:
        nfl_cap_val = 750.0
        cap_label = "UDFA / Day 3 floor"

    par_pg = max(0.0, blended_ppg - rep_ppg)
    sf_qb = 1.28 if (pos == "QB" and is_superflex) else (0.75 if pos == "QB" else 1.0)
    fantasy_replace = min(10200.0, max(350.0, (900.0 + (par_pg ** 1.28) * 520.0) * sf_qb))

    yoe = max(0, int(years_exp)) if years_exp is not None else 3
    if is_dynasty:
        base_wt = max(0.18, 0.72 * math.exp(-0.32 * yoe))
        # Modulate NFL capital weight by user's Draft Pedigree Faith lever
        nfl_weight = max(0.05, min(0.88, base_wt * (1.0 + 0.55 * (draft_faith / 100.0))))
    else:
        nfl_weight = 0.12

    mid = nfl_weight * nfl_cap_val + (1.0 - nfl_weight) * fantasy_replace
    lo = min(nfl_cap_val, fantasy_replace) * 0.90 if abs(nfl_cap_val - fantasy_replace) > 600 else mid * 0.85
    hi = max(nfl_cap_val, fantasy_replace) * 1.06 if abs(nfl_cap_val - fantasy_replace) > 600 else mid * 1.15
    lo = max(150.0, min(mid * 0.92, max(mid * 0.62, lo)))
    hi = min(11000.0, max(mid * 1.08, min(mid * 1.38, hi)))
    return {
        "low": int(round(lo)),
        "mid": int(round(mid)),
        "high": int(round(hi)),
        "nflCapitalVal": int(round(nfl_cap_val)),
        "replacementVal": int(round(fantasy_replace)),
        "nflCapitalWeight": round(nfl_weight, 2),
        "label": cap_label,
    }


def _sticky_ppg_and_konami(row: dict[str, Any], sc: LeagueScoring, pos: str) -> tuple[float | None, float | None, float]:
    """Return (actual_ppg, td_regressed_ppg, qb_rush_share) for an accounting row."""
    gp = float(row.get("gp") or 0)
    if gp <= 0:
        return None, None, 0.0
    actual_pts = sc.score_stat_row(row)
    actual_ppg = actual_pts / gp

    # Expected TD points from sticky yardage & touches instead of observed TD spikes
    py = float(row.get("py") or 0)
    ry = float(row.get("ry") or 0)
    rey = float(row.get("rey") or 0)
    rec = float(row.get("rec") or 0)
    tgt = float(row.get("tgt") or 0)
    car = float(row.get("car") or 0)
    ptd = float(row.get("ptd") or 0)
    rtd = float(row.get("rtd") or 0)
    retd = float(row.get("retd") or 0)

    actual_td_pts = ptd * sc.pass_td + rtd * sc.rush_td + retd * sc.rec_td
    if pos == "QB":
        exp_td_pts = (py / 155.0) * sc.pass_td + (ry / 115.0 + car * 0.035) * sc.rush_td
    elif pos == "RB":
        exp_td_pts = (ry / 145.0 + car * 0.025) * sc.rush_td + (rey / 180.0 + tgt * 0.02) * sc.rec_td
    else:
        exp_td_pts = (rey / 155.0 + tgt * 0.032) * sc.rec_td + (ry / 140.0) * sc.rush_td

    regressed_ppg = max(0.0, (actual_pts - actual_td_pts + exp_td_pts) / gp)

    # Konami Code rushing share for QBs
    rush_share = 0.0
    if pos == "QB" and actual_pts > 1.0:
        rush_pts = ry * sc.rush_yd + rtd * sc.rush_td
        rush_share = max(0.0, min(0.75, rush_pts / actual_pts))
    return actual_ppg, regressed_ppg, rush_share


def _player_volume_and_eff(row26: dict[str, Any], row25: dict[str, Any], pos: str) -> tuple[float, float]:
    gp26 = float(row26.get("gp") or 0)
    gp25 = float(row25.get("gp") or 0)
    w26 = gp26 / (gp26 + 5.0) if gp26 > 0 else 0.0
    w25 = (1.0 - w26) * (gp25 / (gp25 + 6.0)) if gp25 > 0 else 0.0
    wtot = w26 + w25

    def per_game(r: dict[str, Any], key: str) -> float:
        gp = float(r.get("gp") or 0)
        return float(r.get(key) or 0) / gp if gp > 0 else 0.0

    def blended(key: str) -> float:
        if wtot <= 0:
            return 0.0
        return (w26 * per_game(row26, key) + w25 * per_game(row25, key)) / wtot

    if pos == "QB":
        att_pg, car_pg, py_pg, ry_pg = blended("att"), blended("car"), blended("py"), blended("ry")
        return round(att_pg + car_pg * 1.8, 2), round((py_pg / max(1.0, att_pg)) + 0.15 * ry_pg, 2)
    if pos == "RB":
        car_pg, tgt_pg, ry_pg, rey_pg = blended("car"), blended("tgt"), blended("ry"), blended("rey")
        return round(car_pg + tgt_pg * 1.65, 2), round((ry_pg + rey_pg) / max(1.0, car_pg + tgt_pg), 2)
    tgt_pg, rec_pg, rey_pg = blended("tgt"), blended("rec"), blended("rey")
    return round(tgt_pg + blended("car") * 0.8, 2), round(rey_pg / max(1.0, tgt_pg) + 1.5 * (rec_pg / max(1.0, tgt_pg)), 2)


def _run_bayesian_overlay(thesis: UserThesis) -> dict[str, dict[str, float]]:
    if not (thesis.team_theses or thesis.gut_calls or thesis.player_nudges):
        return {}
    try:
        from razzle.engine.service import get_workbook_bundle, run_with_config

        bundle = get_workbook_bundle()
        cfg = thesis.to_engine_config(bundle.config)
        cfg.simulation_draws = 500
        result = run_with_config(cfg)
        return {
            gsis: {
                "proj": scr.thesis_pts,
                "projDefault": scr.default_pts,
                "sd": scr.thesis_sd,
                "ros": scr.ros_thesis,
                "rosDefault": scr.ros_default,
                "titleOddsPp": scr.title_odds_pp,
                "deltaRatio": (scr.thesis_pts / scr.default_pts) if scr.default_pts > 0.1 else 1.0,
            }
            for gsis, scr in result.screener.items()
        }
    except Exception:
        return {}


def _pct_ranks(values: dict[str, float]) -> dict[str, int]:
    if not values:
        return {}
    ordered = sorted(values.values())
    n = len(ordered)
    return {
        k: (max(1, min(99, int(round(100.0 * sum(1 for x in ordered if x < v) / max(1, n - 1))))) if n > 1 else 50)
        for k, v in values.items()
    }


def _compute_empirical_weekly_vorp(
    w26: dict[str, list[dict[str, Any]]],
    sc: LeagueScoring,
) -> tuple[dict[str, float], dict[str, list[dict[str, Any]]], dict[str, int]]:
    """Compute week-by-week empirical replacement R_{pos,w}, weekly VORP, and positional Z-scores from 2026 box scores."""
    cutoffs = sc.positional_starter_cutoffs()
    static_rep = sc.positional_replacement_ppg()
    emp_week_reps: dict[str, list[float]] = {"QB": [], "RB": [], "WR": [], "TE": []}
    player_weeks: dict[str, list[dict[str, Any]]] = {}

    week_keys = sorted((k for k in (w26 or {}).keys() if str(k).isdigit()), key=lambda x: int(x))
    for wk_str in week_keys:
        wk_num = int(wk_str)
        rows = w26.get(wk_str) or []
        by_pos: dict[str, list[tuple[str, float]]] = {"QB": [], "RB": [], "WR": [], "TE": []}
        for row in rows:
            pos = str(row.get("pos") or "").upper()
            gid = str(row.get("gsisId") or "").strip()
            if pos not in by_pos or not gid:
                continue
            pts = sc.score_stat_row(row)
            touched = (
                float(row.get("att") or 0) > 0
                or float(row.get("car") or 0) > 0
                or float(row.get("tgt") or 0) > 0
                or float(row.get("rec") or 0) > 0
                or abs(pts) > 0.01
            )
            if not touched:
                continue
            by_pos[pos].append((gid, pts))

        for pos, entries in by_pos.items():
            if not entries:
                continue
            scores_desc = sorted((pts for _, pts in entries), reverse=True)
            rk = cutoffs[pos]
            rep_w = scores_desc[min(len(scores_desc) - 1, rk - 1)]
            emp_week_reps[pos].append(rep_w)
            mu_w = statistics.mean(scores_desc)
            sd_w = statistics.pstdev(scores_desc) if len(scores_desc) > 1 else 4.0
            sd_safe = max(1.0, sd_w)
            for gid, pts in entries:
                player_weeks.setdefault(gid, []).append(
                    {
                        "week": wk_num,
                        "pts": round(pts, 1),
                        "repPts": round(rep_w, 1),
                        "vorp": round(pts - rep_w, 1),
                        "z": round((pts - mu_w) / sd_safe, 2),
                    }
                )

    rep_map: dict[str, float] = {}
    for pos in ("QB", "RB", "WR", "TE"):
        base_r = static_rep[pos]
        if emp_week_reps[pos]:
            raw_emp = statistics.mean(emp_week_reps[pos])
            # Safely bound empirical replacement to protect extreme/sparse custom leagues
            bounded = max(base_r * 0.72, min(base_r * 1.28, raw_emp))
            rep_map[pos] = round(bounded, 2)
        else:
            rep_map[pos] = round(base_r, 2)

    return rep_map, player_weeks, cutoffs


def _session_intel_digest(session_intel: dict[str, dict[str, Any]] | None) -> str:
    if not session_intel:
        return ""
    compact = [
        (
            gid,
            str(s.get("status") or ""),
            float(s.get("rosAvailabilityRatio", 1.0)),
            float(s.get("rosPpgDeltaPct", 0.0)),
            float(s.get("year1RecoveryPct", 0.0)),
            int(s.get("activeEventCount") or 0),
            str(s.get("updatedAt") or ""),
            str(s.get("headline") or "")[:80],
        )
        for gid, s in sorted(session_intel.items())
    ]
    raw = json.dumps(compact, separators=(",", ":")).encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:16]


def compute_valuations(
    thesis: UserThesis | None = None,
    scoring: LeagueScoring | None = None,
    *,
    sleeper_index: dict[str, dict[str, Any]] | None = None,
    session_intel: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute the full four-pillar valuation universe under all 8 niche football levers."""
    th = thesis or UserThesis()
    is_dyn = th.mode == "dynasty"
    sc = scoring or default_scoring(is_dynasty=is_dyn, is_superflex=th.superflex)
    effective_dynasty = (sc.is_dynasty if scoring is not None else is_dyn) and (th.mode != "redraft")
    effective_sf = sc.is_superflex if scoring is not None else th.superflex
    num_qbs = 2 if effective_sf else 1

    sess_hash = _session_intel_digest(session_intel)
    sc_sig = f"{sc.format_badge}|{sc.pass_td}|{sc.pass_int}|{sc.bonus_fd_pass}|{sc.bonus_fd_rush}|{sc.bonus_fd_rec}|{int(sc.best_ball)}|{tuple(sorted(sc.starting_slots.items()))}"
    cache_key = f"{th.to_json()}|{sc_sig}|{effective_dynasty}|{num_qbs}|{int(sc.league_average_match)}|{sess_hash}"
    with _CACHE_LOCK:
        hit = _VAL_CACHE.get(cache_key)
        if hit is not None:
            return hit

    base = _load_base_accounting()
    intel_summaries = get_all_intel_summaries()
    market_idx = load_market_index(
        is_dynasty=effective_dynasty, num_qbs=num_qbs, num_teams=sc.num_teams, ppr=sc.rec
    )
    eng_overlay = _run_bayesian_overlay(th)

    gsis_to_sleeper: dict[str, str] = {}
    if sleeper_index:
        for sid, srec in sleeper_index.items():
            gid = srec.get("gsis_id")
            if gid:
                gsis_to_sleeper[gid] = str(sid)

    rep_map, player_weeks_26, starter_cutoffs = _compute_empirical_weekly_vorp(base.get("w26") or {}, sc)
    scale_key = f"{'dynasty' if effective_dynasty else 'redraft'}_{'sf' if effective_sf else '1qb'}"
    pos_scales = POS_VALUE_SCALE[scale_key]
    horizon = th.effective_horizon if effective_dynasty else 1
    r_mid = th.effective_discount

    # Precompute lever scalars (-1.0 .. +1.0)
    t_recency = th.recency_tilt / 100.0
    t_td = th.td_skeptic / 100.0
    t_konami = th.konami_qb / 100.0
    t_ceil = th.ceiling_floor / 100.0
    t_ve = th.vol_vs_eff / 100.0
    t_draft = th.draft_faith / 100.0
    t_rb = th.rb_cliff / 100.0

    # Step 1: Gather raw accounting & apply Recency, TD Skepticism, Konami Code, Team σ, Player Aura
    raw_records: dict[str, dict[str, Any]] = {}
    pos_buckets: dict[str, list[str]] = {"QB": [], "RB": [], "WR": [], "TE": []}

    for gid, urow in base["universe"].items():
        pos = str(urow.get("pos") or "").upper()
        if pos not in ("QB", "RB", "WR", "TE"):
            continue
        r26 = base["by26"].get(gid) or {}
        r25 = base["by25"].get(gid) or {}
        r24 = base["by24"].get(gid) or {}
        meta = base["meta"].get(gid) or {}
        eng_base = base["engSnap"].get(gid) or {}
        eng_ov = eng_overlay.get(gid) or {}

        name = str(urow.get("name") or meta.get("name") or gid)
        team = str(r26.get("team") or eng_base.get("team") or urow.get("team") or meta.get("team") or "").upper()
        sid = gsis_to_sleeper.get(gid, "")
        sl_rec = resolve_sleeper_player(gsis_id=gid, name=name, pos=pos, sleeper_id=sid)
        if not sid and sl_rec and sl_rec.get("sleeper_id"):
            sid = str(sl_rec["sleeper_id"])
        mkt = lookup_market(market_idx, sleeper_id=sid, name=name, pos=pos)
        if not sid and mkt and mkt.get("sleeperId"):
            sid = str(mkt["sleeperId"])
        p_intel = (session_intel.get(gid) if session_intel else None) or intel_summaries.get(gid) or {
            "status": "Active",
            "severity": "ok",
            "bodyPart": "",
            "returnWeek": None,
            "returnLabel": "Active · 4/4 ROS games",
            "weekPlayProbs": {"14": 1.0, "15": 1.0, "16": 1.0, "17": 1.0},
            "expectedRosGames": 4.0,
            "rosGamesTotal": 4,
            "rosAvailabilityRatio": 1.0,
            "rosPpgDeltaPct": 0.0,
            "year1RecoveryPct": 0.0,
            "headline": "",
            "hasOverride": False,
            "hasSessionOverlay": False,
            "hasSessionOverride": False,
            "sessionEventCount": 0,
            "activeEventCount": 0,
        }

        age = r26.get("age")
        if age is None and mkt and mkt.get("age"):
            age = float(mkt["age"])
        elif age is None and r25.get("age") is not None:
            age = float(r25["age"]) + 1.0
        elif age is None:
            age = 25.0
        else:
            age = float(age)

        draft_pick = meta.get("draftPick")
        if draft_pick is None and mkt and mkt.get("draftPick"):
            draft_pick = mkt.get("draftPick")
        years_exp = meta.get("yearsExp")
        if years_exp is None and mkt and mkt.get("yoe") is not None:
            years_exp = mkt.get("yoe")

        gp26, gp25, gp24 = float(r26.get("gp") or 0), float(r25.get("gp") or 0), float(r24.get("gp") or 0)
        act26, reg26, kon26 = _sticky_ppg_and_konami(r26, sc, pos)
        act25, reg25, kon25 = _sticky_ppg_and_konami(r25, sc, pos)
        act24, reg24, kon24 = _sticky_ppg_and_konami(r24, sc, pos)

        # Lever 3: TD Luck Skepticism (-1 Fade TD Spikes -> regressed PPG; +1 Ride Hot TDs)
        def td_blend(act: float | None, reg: float | None) -> float | None:
            if act is None or reg is None:
                return act
            if t_td < 0:
                alpha = min(0.85, -t_td * 0.85)
                return act * (1.0 - alpha) + reg * alpha
            if t_td > 0:
                td_excess = act - reg
                return max(0.0, act + td_excess * (t_td * 0.45))
            return act

        ppg26 = td_blend(act26, reg26)
        ppg25 = td_blend(act25, reg25)
        ppg24 = td_blend(act24, reg24)

        # Blended QB rushing share for Konami Code lever
        qb_rush_share = 0.0
        if pos == "QB":
            k_num = (kon26 * gp26 if act26 is not None else 0.0) + (kon25 * gp25 * 0.7 if act25 is not None else 0.0) + (kon24 * gp24 * 0.4 if act24 is not None else 0.0)
            k_den = (gp26 if act26 is not None else 0.0) + (gp25 * 0.7 if act25 is not None else 0.0) + (gp24 * 0.4 if act24 is not None else 0.0)
            qb_rush_share = (k_num / k_den) if k_den > 0 else 0.0

        pos_mult = sc.scoring_multiplier_vs_ppr(pos)
        eng_proj = eng_ov.get("proj") if eng_ov else eng_base.get("proj")
        if eng_proj is not None:
            eng_proj = float(eng_proj) * pos_mult

        # Lever 4: Recency vs Track Record (-1 = 3-yr body of work; +1 = 2026 hot hand)
        w_eng_mult = 1.0 - 0.30 * t_recency
        w26_mult = max(0.25, 1.0 + 1.35 * t_recency)
        w25_mult = max(0.20, 1.0 - 0.65 * t_recency)
        w24_mult = max(0.0, 1.0 - 0.95 * t_recency)

        num, den = 0.0, 0.0
        num_no_td = 0.0
        w_eng = w26 = w25 = w24 = 0.0
        if eng_proj is not None and eng_proj > 0:
            # Decay preseason prior gracefully as live 2026 sample grows (4.5 at 0 gp -> 1.8 at 12+ gp)
            eng_base_w = max(1.8, 4.5 - 0.225 * min(12.0, gp26))
            w_eng = eng_base_w * w_eng_mult
            num += eng_proj * w_eng
            num_no_td += eng_proj * w_eng
            den += w_eng
        if ppg26 is not None and gp26 > 0:
            w26 = min(13.0, gp26) * 0.85 * w26_mult
            num += ppg26 * w26
            num_no_td += (act26 if act26 is not None else ppg26) * w26
            den += w26
        if ppg25 is not None and gp25 > 0:
            w25 = min(14.0, gp25) * 0.42 * w25_mult
            num += ppg25 * w25
            num_no_td += (act25 if act25 is not None else ppg25) * w25
            den += w25
        if ppg24 is not None and gp24 >= 6 and w24_mult > 0:
            w24 = min(14.0, gp24) * (0.34 if gp25 < 10 else 0.18) * w24_mult
            num += ppg24 * w24
            num_no_td += (act24 if act24 is not None else ppg24) * w24
            den += w24

        dc_score = _draft_capital_score(draft_pick, pos)
        if den > 0:
            base_ppg = num / den
            base_ppg_no_td = num_no_td / den
            td_adj_pct = round(100.0 * (base_ppg - base_ppg_no_td) / max(0.5, base_ppg_no_td), 2)
        else:
            base_ppg = rep_map[pos] * (0.65 + 0.55 * (dc_score / 100.0))
            td_adj_pct = 0.0

        # Lever 2: Konami Code (QB rushing premium vs pocket purist)
        konami_mult = 1.0
        if pos == "QB" and abs(t_konami) >= 0.05:
            # League avg QB rush share ~0.16; dual-threat stars ~0.30-0.42; pocket ~0.04-0.08
            rush_edge = qb_rush_share - 0.16
            konami_mult = max(0.76, min(1.28, 1.0 + t_konami * rush_edge * 1.15))

        # Team σ thesis
        team_mult = 1.0
        t_knobs = th.team_theses.get(team)
        if t_knobs:
            off_z = float(t_knobs.get("off_z") or 0.0)
            pass_z = float(t_knobs.get("pass_z") or 0.0)
            if eng_ov and abs(eng_ov.get("deltaRatio", 1.0) - 1.0) > 1e-4:
                team_mult = 1.0 + 0.35 * (eng_ov["deltaRatio"] - 1.0)
            else:
                off_lift = 0.085 * off_z
                pass_lift = (0.065 if pos in ("QB", "WR", "TE") else -0.035) * pass_z
                team_mult = max(0.60, min(1.50, 1.0 + off_lift + pass_lift))

        nudge_mult = 1.0
        p_nudge = th.player_nudges.get(gid)
        if p_nudge:
            nudge_mult = max(0.65, min(1.35, 1.0 + float(p_nudge.get("boost_pct") or 0.0) / 100.0))

        thesis_ppg = base_ppg * konami_mult * team_mult * nudge_mult

        wk_vals = base["weeklyPpr"].get(gid) or []
        if eng_ov.get("sd") is not None:
            weekly_sd = float(eng_ov["sd"]) * pos_mult
        elif eng_base.get("sd") is not None:
            weekly_sd = float(eng_base["sd"]) * pos_mult
        elif len(wk_vals) >= 4:
            weekly_sd = statistics.pstdev(wk_vals) * pos_mult
        else:
            weekly_sd = max(3.0, thesis_ppg * 0.42)

        vol_pg, eff_idx = _player_volume_and_eff(r26, r25, pos)
        consistency_raw = max(0.0, 1.0 - (weekly_sd / max(4.0, thesis_ppg + 2.0)))

        raw_records[gid] = {
            "gsisId": gid,
            "sleeperId": sid,
            "name": name,
            "pos": pos,
            "team": team,
            "age": round(age, 1),
            "draftPick": draft_pick,
            "yearsExp": years_exp,
            "basePpg": round(base_ppg, 2),
            "thesisPpg": round(thesis_ppg, 2),
            "weeklySd": round(weekly_sd, 2),
            "qbRushShare": round(qb_rush_share, 3),
            "teamMult": round(team_mult, 3),
            "nudgeMult": round(nudge_mult, 3),
            "volPg": vol_pg,
            "effIdx": eff_idx,
            "dcScore": dc_score,
            "consistencyRaw": round(consistency_raw, 3),
            "market": mkt,
            "intel": p_intel,
            "jerseyNumber": (sl_rec or {}).get("number"),
            "headshotUrl": headshot_url_for_player(gid, sleeper_id=sid, name=name, pos=pos, team=team),
            "engSnap": eng_base,
            "engOv": eng_ov,
            "r26": r26,
            "r25": r25,
            "meta": meta,
            "_ppgMeta": {
                "season26": {
                    "ppg": round(ppg26, 2) if ppg26 is not None else None,
                    "rawPpg": round(act26, 2) if act26 is not None else None,
                    "gp": int(round(gp26)),
                    "weight": round(w26 / den, 4) if den > 0 else 0.0,
                    "rawWeight": round(w26, 2),
                },
                "season25": {
                    "ppg": round(ppg25, 2) if ppg25 is not None else None,
                    "rawPpg": round(act25, 2) if act25 is not None else None,
                    "gp": int(round(gp25)),
                    "weight": round(w25 / den, 4) if den > 0 else 0.0,
                    "rawWeight": round(w25, 2),
                },
                "season24": {
                    "ppg": round(ppg24, 2) if ppg24 is not None else None,
                    "rawPpg": round(act24, 2) if act24 is not None else None,
                    "gp": int(round(gp24)),
                    "weight": round(w24 / den, 4) if den > 0 else 0.0,
                    "rawWeight": round(w24, 2),
                },
                "enginePrior": {
                    "ppg": round(eng_proj, 2) if (eng_proj is not None and eng_proj > 0) else None,
                    "weight": round(w_eng / den, 4) if den > 0 else 0.0,
                    "rawWeight": round(w_eng, 2),
                },
                "posMult": round(pos_mult, 4),
                "tdAdjPct": td_adj_pct,
                "konamiMult": round(konami_mult, 4),
                "teamMultExact": round(team_mult, 4),
                "nudgeMultExact": round(nudge_mult, 4),
                "fallbackUsed": den <= 0,
            },
        }
        pos_buckets[pos].append(gid)

    # Step 2: Positional percentile ranks & avg positional SD
    pos_percentiles: dict[str, dict[str, int]] = {gid: {} for gid in raw_records}
    pos_avg_sd: dict[str, float] = {}
    for pos, gids in pos_buckets.items():
        if not gids:
            continue
        pos_avg_sd[pos] = statistics.mean(raw_records[g]["weeklySd"] for g in gids)
        p_prod = _pct_ranks({g: raw_records[g]["thesisPpg"] for g in gids})
        p_vol = _pct_ranks({g: raw_records[g]["volPg"] for g in gids})
        p_eff = _pct_ranks({g: raw_records[g]["effIdx"] for g in gids})
        p_cons = _pct_ranks({g: raw_records[g]["consistencyRaw"] for g in gids})
        p_age = _pct_ranks({g: age_multiplier(pos, raw_records[g]["age"] + 2.5, rb_cliff=th.rb_cliff) for g in gids})
        p_dc = _pct_ranks({g: raw_records[g]["dcScore"] for g in gids})
        for g in gids:
            pos_percentiles[g] = {
                "production": p_prod[g],
                "volume": p_vol[g],
                "efficiency": p_eff[g],
                "consistency": p_cons[g],
                "ageRunway": p_age[g],
                "draftCapital": p_dc[g],
            }

    # Step 3: Pillar 1 (Income DCF) + Pillar 4 (Cost Approach) + Empirical Leverage
    valuations: dict[str, dict[str, Any]] = {}
    for gid, rec in raw_records.items():
        pos = rec["pos"]
        pcts = pos_percentiles[gid]
        rep = rep_map[pos]
        games_base = DURABILITY_GAMES[pos]

        # Lever 6: Volume vs Big-Play Efficiency tilt
        ve_tilt = 1.0 + t_ve * ((pcts["efficiency"] - pcts["volume"]) / 100.0) * 0.24
        # Lever 5: Ceiling vs Floor + League Median floor/consistency scoring premium
        sd_delta = rec["weeklySd"] - pos_avg_sd.get(pos, 7.0)
        median_cf_adj = (-0.28 * 0.42 * sd_delta) if sc.league_average_match else 0.0
        cf_ppg_adj = t_ceil * 0.42 * sd_delta
        eff_ppg0 = max(0.5, rec["thesisPpg"] + median_cf_adj + cf_ppg_adj)

        # Lever 1: RB Cliff positional macro tilt (Zero-RB discounts RB relative to WR)
        pos_macro = 1.0
        if pos == "RB":
            pos_macro = 1.0 + 0.14 * t_rb
        elif pos == "WR" and t_rb < 0:
            pos_macro = 1.0 + 0.08 * (-t_rb)

        factor_tilt = max(0.68, min(1.42, ve_tilt * pos_macro))

        age0 = rec["age"]
        cur_age_mult = max(0.35, age_multiplier(pos, age0, rb_cliff=th.rb_cliff))
        p_intel = rec["intel"]
        ros_avail = max(0.0, min(1.0, float(p_intel.get("rosAvailabilityRatio", 1.0))))
        ros_news_pct = float(p_intel.get("rosPpgDeltaPct", 0.0))
        y1_rec_pct = float(p_intel.get("year1RecoveryPct", 0.0))
        ros_news_mult = max(0.55, min(1.35, 1.0 + ros_news_pct / 100.0))
        y1_rec_mult = max(0.75, min(1.0, 1.0 + y1_rec_pct / 100.0))

        # Year 0 = Rest of 2026 (W14-W17, 4 playoff-weighted games)
        # In Redraft: Year 0 is the ENTIRE cash-flow stream (4.0 expected games).
        # In Dynasty: Year 0 represents remaining 2026 playoff-weighted stretch (~35% of a full season).
        r_low = min(0.45, r_mid + 0.05)
        r_high = max(0.03, r_mid - 0.04)

        def _project_pv(
            base_ppg_in: float,
            avail_ratio: float,
            news_mult: float,
            rec_mult: float,
            record_flows: bool = False,
        ) -> tuple[float, float, float, list[dict[str, Any]], list[dict[str, Any]]]:
            flows: list[dict[str, Any]] = []
            mb_flows: list[dict[str, Any]] = []
            pm = pl = ph = 0.0
            for yr_idx in range(horizon):
                age_t = age0 + yr_idx
                rel_age = age_multiplier(pos, age_t, rb_cliff=th.rb_cliff) / cur_age_mult
                dev_bump = 1.0 + (0.045 * yr_idx if (age_t <= AGE_CURVE[pos][0] and yr_idx <= 2 and rec["dcScore"] >= 60) else 0.0)
                if yr_idx == 0:
                    season_mult = news_mult
                    proj_ppg_t = base_ppg_in * rel_age * dev_bump * news_mult
                    yr_games = (4.0 * avail_ratio) if (not effective_dynasty) else (games_base * 0.35 * avail_ratio)
                elif yr_idx == 1:
                    season_mult = rec_mult
                    proj_ppg_t = base_ppg_in * rel_age * dev_bump * rec_mult
                    yr_games = games_base
                else:
                    season_mult = 1.0
                    proj_ppg_t = base_ppg_in * rel_age * dev_bump
                    yr_games = games_base
                raw_par_pg = proj_ppg_t - rep
                par_pg = raw_par_pg if raw_par_pg > 0 else max(0.0, (proj_ppg_t - rep * 0.72) * 0.25)
                ann_par = par_pg * yr_games
                df_mid = 1.0 / ((1.0 + r_mid) ** yr_idx)
                pv_t = ann_par * df_mid
                pm += pv_t
                pl += max(0.0, ann_par * 0.86) / ((1.0 + r_low) ** yr_idx)
                ph += (ann_par * 1.14) / ((1.0 + r_high) ** yr_idx)
                if record_flows:
                    lbl = "2026 ROS" if yr_idx == 0 else str(2026 + yr_idx)
                    flows.append(
                        {
                            "year": 2026 + yr_idx,
                            "label": lbl,
                            "age": round(age_t, 1),
                            "games": round(yr_games, 1),
                            "ppg": round(proj_ppg_t, 1),
                            "par": round(ann_par, 1),
                            "ageFactor": round(rel_age, 2),
                            "discountFactor": round(df_mid, 3),
                            "pvPar": round(pv_t, 1),
                        }
                    )
                    mb_flows.append(
                        {
                            "year": 2026 + yr_idx,
                            "label": lbl,
                            "age": round(age_t, 1),
                            "ageMult": round(rel_age, 4),
                            "devMult": round(dev_bump, 4),
                            "seasonMult": round(season_mult, 4),
                            "projPpg": round(proj_ppg_t, 2),
                            "repPpg": round(rep, 2),
                            "parPg": round(par_pg, 2),
                            "games": round(yr_games, 2),
                            "annualPar": round(ann_par, 2),
                            "discFactor": round(df_mid, 4),
                            "pvPar": round(pv_t, 3),
                        }
                    )
            return pm, pl, ph, flows, mb_flows

        # Normalize anchors cleanly for Dynasty (with 0.35 Year-0 ROS slice) and Redraft (4.0 ROS games)
        norm_anchor = (470.0 * (horizon / 5.0) ** 0.72) if effective_dynasty else 46.0
        pos_scale = pos_scales[pos]
        draft_opt_scale = max(0.0, 1.0 + 1.2 * t_draft)
        option_val = (rec["dcScore"] * 10.0 * draft_opt_scale) if (effective_dynasty and age0 <= 25.0) else 0.0
        if not effective_dynasty:
            option_note = "0 in Redraft (youth draft-pedigree option applies to Dynasty only)"
        elif option_val > 0:
            pk_lbl = f"NFL Pick #{int(rec['draftPick'])}" if rec.get("draftPick") else "UDFA floor"
            option_note = f"Youth draft-pedigree option: Age {age0:.0f} ≤ 25 · {pk_lbl} (DC {rec['dcScore']:.0f}, Draft Faith {th.draft_faith:+d})"
        else:
            option_note = f"0 (Age {age0:.0f} > 25; youth draft-pedigree option tapers off after age 25)"

        def to_equity(pv_val: float, *, allow_zero: bool = False) -> int:
            if allow_zero and pv_val <= 1e-6:
                return 0
            raw = ((max(0.0, pv_val) / max(15.0, norm_anchor)) ** 0.88) * 8600.0 * pos_scale * factor_tilt + option_val
            if raw > 9500.0:
                raw = 9500.0 + 2200.0 * (1.0 - math.exp(-(raw - 9500.0) / 3500.0))
            floor_val = 0.0 if allow_zero else 100.0
            return int(round(max(floor_val, raw)))

        # Step-by-step auditable CPA Valuation Bridge (reconciles to the exact point!)
        eff_ppg_no_gut = max(0.5, rec["basePpg"] * (rec["thesisPpg"] / max(0.01, rec["basePpg"] * rec["teamMult"] * rec["nudgeMult"])) + median_cf_adj)
        pv_base_healthy, _, _, _, _ = _project_pv(eff_ppg_no_gut, 1.0, 1.0, 1.0, record_flows=False)
        pv_gut_healthy, _, _, _, _ = _project_pv(eff_ppg0, 1.0, 1.0, 1.0, record_flows=False)
        pv_after_avail, _, _, _, _ = _project_pv(eff_ppg0, ros_avail, 1.0, y1_rec_mult, record_flows=False)
        pv_mid, pv_low, pv_high, cash_flows, mb_cash_flows = _project_pv(eff_ppg0, ros_avail, ros_news_mult, y1_rec_mult, record_flows=True)

        allow_zero = (not effective_dynasty) and (ros_avail <= 0.001)
        eq_healthy_base = to_equity(pv_base_healthy, allow_zero=False)
        eq_after_gut = to_equity(pv_gut_healthy, allow_zero=False)
        eq_after_avail = to_equity(pv_after_avail, allow_zero=allow_zero)
        dcf_mid = to_equity(pv_mid, allow_zero=allow_zero)
        dcf_low = 0 if allow_zero else max(0, min(dcf_mid - 150, to_equity(pv_low, allow_zero=allow_zero)))
        dcf_high = 0 if allow_zero else max(dcf_mid + 150, to_equity(pv_high, allow_zero=allow_zero))

        raw_pre_cap = (
            0.0
            if (allow_zero and pv_mid <= 1e-6)
            else (((max(0.0, pv_mid) / max(15.0, norm_anchor)) ** 0.88) * 8600.0 * pos_scale * factor_tilt + option_val)
        )
        pv_total_exact = round(sum(cf["pvPar"] for cf in mb_cash_flows), 3)
        year_curve = []
        for yr_idx in range(8):
            age_t = age0 + yr_idx
            rel_age = age_multiplier(pos, age_t, rb_cliff=th.rb_cliff) / cur_age_mult
            dev_bump = 1.0 + (0.045 * yr_idx if (age_t <= AGE_CURVE[pos][0] and yr_idx <= 2 and rec["dcScore"] >= 60) else 0.0)
            season_m = ros_news_mult if yr_idx == 0 else (y1_rec_mult if yr_idx == 1 else 1.0)
            year_curve.append(
                {
                    "year": 2026 + yr_idx,
                    "label": "2026 ROS" if yr_idx == 0 else str(2026 + yr_idx),
                    "age": round(age_t, 1),
                    "ageMult": round(rel_age, 4),
                    "devMult": round(dev_bump, 4),
                    "seasonMult": round(season_m, 4),
                }
            )
        ppg_meta = rec["_ppgMeta"]
        sunday_ppg = round(rec["thesisPpg"] * ros_news_mult, 2)
        adj_bits = []
        if abs(median_cf_adj) >= 0.01:
            adj_bits.append(f"League Median floor {median_cf_adj:+.2f}")
        if abs(cf_ppg_adj) >= 0.01:
            adj_bits.append(f"Ceiling/Floor lever {cf_ppg_adj:+.2f}")
        math_breakdown = {
            "ppgSteps": {
                "season26": ppg_meta["season26"],
                "season25": ppg_meta["season25"],
                "season24": ppg_meta["season24"],
                "enginePrior": ppg_meta["enginePrior"],
                "posMult": ppg_meta["posMult"],
                "tdAdjPct": ppg_meta["tdAdjPct"],
                "konamiMult": ppg_meta["konamiMult"],
                "medianFloorAdj": round(median_cf_adj, 3),
                "ceilingFloorAdj": round(cf_ppg_adj, 3),
                "teamMult": ppg_meta["teamMultExact"],
                "nudgeMult": ppg_meta["nudgeMultExact"],
                "rosNewsMult": round(ros_news_mult, 4),
                "basePpg": rec["basePpg"],
                "rawThesisPpg": rec["thesisPpg"],
                "sundayPpg": sunday_ppg,
                "finalPpg": round(eff_ppg0, 3),
                "adjSummary": " · ".join(adj_bits),
                "fallbackUsed": ppg_meta["fallbackUsed"],
            },
            "dcfModel": {
                "effectiveDynasty": bool(effective_dynasty),
                "horizonYears": int(horizon),
                "discountRate": round(r_mid, 4),
                "replacementPpg": round(rep, 2),
                "starterCutoff": int(starter_cutoffs[pos]),
                "durabilityGames": round(games_base, 2),
                "rosGamesTotal": int(p_intel.get("rosGamesTotal", 4)),
                "rosExpectedGames": round(float(p_intel.get("expectedRosGames", 4.0)), 2),
                "rosAvailRatio": round(ros_avail, 4),
                "rosNewsPct": round(ros_news_pct, 2),
                "y1RecoveryPct": round(y1_rec_pct, 2),
                "posScale": round(pos_scale, 4),
                "factorTilt": round(factor_tilt, 6),
                "optionVal": round(option_val, 4),
                "optionNote": option_note,
                "normAnchor": round(norm_anchor, 4),
                "allowZero": bool(allow_zero),
                "pvTotal": pv_total_exact,
                "finalIntrinsic": dcf_mid,
                "rawPreCap": round(raw_pre_cap, 2),
                "yearCurve": year_curve,
            },
            "cashFlows": mb_cash_flows,
            "pillarNotes": {},
        }

        bridge = {
            "healthyBase": eq_healthy_base,
            "gutDelta": eq_after_gut - eq_healthy_base,
            "availabilityDelta": eq_after_avail - eq_after_gut,
            "newsDelta": dcf_mid - eq_after_avail,
            "finalIntrinsic": dcf_mid,
            "rosExpectedGames": float(p_intel.get("expectedRosGames", 4.0)),
            "rosTotalGames": int(p_intel.get("rosGamesTotal", 4)),
            "status": str(p_intel.get("status") or "Active"),
            "severity": str(p_intel.get("severity") or "ok"),
            "bodyPart": str(p_intel.get("bodyPart") or ""),
            "returnWeek": p_intel.get("returnWeek"),
            "returnLabel": str(p_intel.get("returnLabel") or "Active · 4/4 ROS games"),
            "year1RecoveryPct": y1_rec_pct,
            "rosPpgDeltaPct": ros_news_pct,
            "headline": str(p_intel.get("headline") or ""),
            "hasOverride": bool(p_intel.get("hasOverride")),
            "activeEventCount": int(p_intel.get("activeEventCount") or 0),
        }

        cost = _cost_approach_range(
            rec["draftPick"], rec["yearsExp"], pos, rec["thesisPpg"] * ros_news_mult, rep, effective_dynasty, effective_sf, th.draft_faith
        )
        if not effective_dynasty and ros_avail < 1.0:
            cost["low"] = int(round(cost["low"] * ros_avail))
            cost["mid"] = int(round(cost["mid"] * ros_avail))
            cost["high"] = int(round(cost["high"] * ros_avail))

        mkt = rec["market"]
        precedent = (
            {
                "low": mkt["low"],
                "mid": mkt["value"],
                "high": mkt["high"],
                "trend30Day": mkt["trend30Day"],
                "overallRank": mkt["overallRank"],
                "positionRank": mkt["positionRank"],
                "tier": mkt["tier"],
                "tradeFreq": mkt["tradeFreq"],
                "rosterPct": mkt["rosterPct"],
                "available": True,
            }
            if mkt and mkt.get("value")
            else {"low": None, "mid": None, "high": None, "trend30Day": None, "overallRank": None, "positionRank": None, "tier": None, "tradeFreq": None, "rosterPct": None, "available": False}
        )

        tm_tot = base["teamPpr"].get(rec["team"], 0.0)
        p_tot = float((rec["r26"] or {}).get("ppr") or 0.0)
        team_share = (p_tot / tm_tot) if tm_tot > 20.0 else 0.14
        lev_score = int(round(max(12.0, min(98.0, 0.42 * pcts["volume"] + 0.28 * min(100.0, team_share * 320.0) + 0.30 * pcts["production"]))))
        lev_tier = "High Leverage" if lev_score >= 75 else ("Core" if lev_score >= 48 else "Depth / Spec")

        valuations[gid] = {
            "gsisId": gid,
            "sleeperId": rec["sleeperId"],
            "name": rec["name"],
            "pos": pos,
            "team": rec["team"],
            "age": rec["age"],
            "draftPick": rec["draftPick"],
            "yearsExp": rec["yearsExp"],
            "jerseyNumber": rec.get("jerseyNumber"),
            "headshotUrl": rec.get("headshotUrl") or "",
            "injury": bridge["status"] if bridge["status"] != "Active" else None,
            "intel": p_intel,
            "valuationBridge": bridge,
            "mathBreakdown": math_breakdown,
            "relativeDominance": {},
            "thesisPpg": round(rec["thesisPpg"] * ros_news_mult, 2),
            "basePpg": rec["basePpg"],
            "weeklySd": rec["weeklySd"],
            "qbRushShare": rec["qbRushShare"],
            "teamMult": rec["teamMult"],
            "nudgeMult": rec["nudgeMult"],
            "factorTilt": round(factor_tilt, 3),
            "volPg": rec["volPg"],
            "effIdx": rec["effIdx"],
            "dcScore": rec["dcScore"],
            "radar": pcts,
            "leverage": {
                "score": lev_score,
                "tier": lev_tier,
                "teamSharePct": round(team_share * 100.0, 1),
                "note": f"{rec['name']} accounts for {team_share * 100:.1f}% of {rec['team'] or 'team'} skill scoring (P{pcts['volume']} {pos} volume, P{pcts['production']} production).",
            },
            "pillars": {
                "income": {"low": 0 if allow_zero else max(50, dcf_low), "mid": dcf_mid, "high": dcf_high, "pvPar": round(pv_mid, 1), "cashFlows": cash_flows},
                "comps": {"low": None, "mid": None, "high": None, "peers": []},
                "precedent": precedent,
                "cost": cost,
            },
            "engineTitlePp": rec["engOv"].get("titleOddsPp") if rec["engOv"] else (rec["engSnap"].get("titleOddsPp") if rec["engSnap"] else None),
            "engineRos": rec["engOv"].get("ros") if rec["engOv"] else (rec["engSnap"].get("ros") if rec["engSnap"] else None),
        }

    # Step 4: Pillar 2 — Comparable Players (Trading Comps)
    for pos, gids in pos_buckets.items():
        priced = [g for g in gids if valuations[g]["pillars"]["precedent"]["available"]]
        if not priced:
            continue

        def _stats(vals: list[float]) -> tuple[float, float]:
            m = statistics.mean(vals)
            s = statistics.pstdev(vals) if len(vals) > 1 else 1.0
            return m, max(0.5, s)

        ppg_m, ppg_s = _stats([valuations[g]["thesisPpg"] for g in priced])
        age_m, age_s = _stats([valuations[g]["age"] for g in priced])
        vol_m, vol_s = _stats([valuations[g]["volPg"] for g in priced])
        dc_m, dc_s = _stats([valuations[g]["dcScore"] for g in priced])

        for g in gids:
            me = valuations[g]
            z_ppg = (me["thesisPpg"] - ppg_m) / ppg_s
            z_age = (me["age"] - age_m) / age_s
            z_vol = (me["volPg"] - vol_m) / vol_s
            z_dc = (me["dcScore"] - dc_m) / dc_s
            scored_peers = []
            for p in priced:
                if p == g:
                    continue
                pr = valuations[p]
                d_ppg = (z_ppg - (pr["thesisPpg"] - ppg_m) / ppg_s) * 2.1
                d_age = (z_age - (pr["age"] - age_m) / age_s) * (1.55 if effective_dynasty else 0.35)
                d_vol = (z_vol - (pr["volPg"] - vol_m) / vol_s) * 1.15
                d_dc = (z_dc - (pr["dcScore"] - dc_m) / dc_s) * (0.70 if effective_dynasty else 0.20)
                dist = math.sqrt(d_ppg * d_ppg + d_age * d_age + d_vol * d_vol + d_dc * d_dc)
                sim = max(1, min(99, int(round(100.0 * math.exp(-0.28 * dist)))))
                scored_peers.append((dist, sim, p))
            scored_peers.sort(key=lambda x: x[0])
            top = scored_peers[:6]
            if top:
                core_peers = top[:4]
                peer_vals = sorted(valuations[p]["pillars"]["precedent"]["mid"] for _, _, p in core_peers)
                w_sum_c = sum(max(1, sim) for _, sim, _ in core_peers)
                w_avg_c = sum(max(1, sim) * valuations[p]["pillars"]["precedent"]["mid"] for _, sim, p in core_peers) / max(1, w_sum_c)
                p25 = peer_vals[0]
                med = int(round(w_avg_c))
                p75 = peer_vals[-1]
                if p75 - p25 < 450:
                    p25 = max(100, med - 350)
                    p75 = med + 350
                me_avail = float((me.get("intel") or {}).get("rosAvailabilityRatio", 1.0))
                comp_scale = me_avail if (not effective_dynasty and me_avail < 1.0) else 1.0
                me["pillars"]["comps"] = {
                    "low": int(round(p25 * comp_scale)),
                    "mid": int(round(med * comp_scale)),
                    "high": int(round(p75 * comp_scale)),
                    "peers": [
                        {
                            "gsisId": p,
                            "name": valuations[p]["name"],
                            "team": valuations[p]["team"],
                            "age": valuations[p]["age"],
                            "similarity": sim,
                            "marketValue": valuations[p]["pillars"]["precedent"]["mid"],
                            "intrinsicValue": valuations[p]["pillars"]["income"]["mid"],
                        }
                        for _, sim, p in top
                    ],
                }

    # Step 5: Composite & Mispricing Edge
    for gid, v in valuations.items():
        inc = v["pillars"]["income"]["mid"]
        cmp_val = v["pillars"]["comps"]["mid"]
        prec_val = v["pillars"]["precedent"]["mid"]
        cost_val = v["pillars"]["cost"]["mid"]
        mkt_bench = prec_val if prec_val is not None else cmp_val
        parts = [(0.50, inc), (0.12, cost_val)]
        if cmp_val is not None:
            parts.append((0.18, cmp_val))
        if prec_val is not None:
            parts.append((0.20, prec_val))
        composite = int(round(sum(w * val for w, val in parts) / sum(w for w, _ in parts)))

        if not effective_dynasty and float((v.get("intel") or {}).get("rosAvailabilityRatio", 1.0)) <= 0.001:
            edge = inc - (mkt_bench or 0) if mkt_bench else None
            edge_pct = -100.0 if (mkt_bench and mkt_bench > 0) else None
            signal = "IR / Out (Drop in Redraft)"
        elif mkt_bench is not None and mkt_bench > 0:
            edge = inc - mkt_bench
            edge_pct = round(100.0 * edge / max(400.0, float(mkt_bench)), 1)
            signal = "Undervalued" if edge_pct >= 12.0 else ("Overvalued" if edge_pct <= -12.0 else "Fair Value")
        else:
            edge = edge_pct = None
            signal = "Unpriced"

        v["intrinsicValue"] = inc
        v["marketValue"] = mkt_bench
        v["compsValue"] = cmp_val
        v["costValue"] = cost_val
        v["compositeValue"] = composite
        v["mispricing"] = edge
        v["mispricingPct"] = edge_pct
        v["signal"] = signal

        # Populate plain-English pillar notes now that all 4 pillars (including comps) are finalized
        dm = v["mathBreakdown"]["dcfModel"]
        pos_v = v["pos"]
        if dm["allowZero"]:
            inc_note = "Season-ending absence leaves 0 expected 2026 ROS games, valuing Redraft cash flow at 0."
        elif dm["effectiveDynasty"]:
            inc_note = (
                f"{dm['horizonYears']}-year discounted PAR ({dm['pvTotal']:.1f} PV pts at "
                f"{int(round(dm['discountRate'] * 100))}% discount) above {dm['replacementPpg']:.1f} {pos_v} replacement."
            )
        else:
            inc_note = (
                f"Rest-of-season PAR across {dm['rosExpectedGames']:.1f}/{dm['rosGamesTotal']} expected games "
                f"above {dm['replacementPpg']:.1f} {pos_v} replacement."
            )
        peers_v = v["pillars"]["comps"].get("peers") or []
        if cmp_val is not None and peers_v:
            peer_names = ", ".join(p["name"] for p in peers_v[:3])
            comps_note = f"Similarity-weighted market price of closest {pos_v} lookalikes ({peer_names})."
        else:
            comps_note = f"Not enough market-priced {pos_v} peers to anchor a comparable range."

        prec_p = v["pillars"]["precedent"]
        if prec_p.get("available"):
            fmt_lbl = f"{'Dynasty' if effective_dynasty else 'Redraft'} {'SF' if effective_sf else '1QB'}"
            ov_r = prec_p.get("overallRank")
            pr_r = prec_p.get("positionRank")
            rank_bit = f" (#{ov_r} overall, {pos_v}{pr_r})" if (ov_r and pr_r) else ""
            prec_note = f"Live {fmt_lbl} consensus trade value{rank_bit}."
        else:
            prec_note = "No live consensus trade quote available; market benchmark falls back to Peer Comps."

        cost_p = v["pillars"]["cost"]
        nfl_wt_pct = int(round(float(cost_p.get("nflCapitalWeight") or 0.0) * 100))
        cost_note = (
            f"Blends {cost_p.get('label') or 'draft pedigree'} ({nfl_wt_pct}% wt) with "
            f"fantasy replacement cost ({int(cost_p.get('replacementVal') or 0):,})."
        )
        v["mathBreakdown"]["pillarNotes"] = {
            "income": inc_note,
            "comps": comps_note,
            "precedent": prec_note,
            "cost": cost_note,
        }

    ranked = sorted(valuations.values(), key=lambda x: (-x["intrinsicValue"], x["name"]))
    pos_cnt: dict[str, int] = {}
    for idx, row in enumerate(ranked, start=1):
        row["intrinsicRank"] = idx
        p = row["pos"]
        pos_cnt[p] = pos_cnt.get(p, 0) + 1
        row["intrinsicPosRank"] = pos_cnt[p]

    # Step 6: Populate Empirical Weekly VORP ("Relative Dominance") per player & positional ranks
    for pos, gids in pos_buckets.items():
        if not gids:
            continue
        rep_pos = rep_map[pos]
        cutoff_n = int(starter_cutoffs[pos])
        metrics_by_g: dict[str, dict[str, Any]] = {}
        for g in gids:
            wks = player_weeks_26.get(g) or []
            if wks:
                w_avg = round(statistics.mean(w["vorp"] for w in wks), 2)
                w_tot = round(sum(w["vorp"] for w in wks), 1)
                pos_rate = round(100.0 * sum(1 for w in wks if w["vorp"] > 0.0) / len(wks), 1)
                z_avg = round(statistics.mean(w["z"] for w in wks), 2)
            else:
                w_avg = round(valuations[g]["thesisPpg"] - rep_pos, 2)
                w_tot = 0.0
                pos_rate = 0.0
                z_avg = 0.0
            metrics_by_g[g] = {
                "weeklyVorpAvg": w_avg,
                "weeklyVorpTotal": w_tot,
                "positiveVorpRate": pos_rate,
                "avgWeeklyZ": z_avg,
                "empiricalRepPpg": rep_pos,
                "starterCutoff": cutoff_n,
                "weeksPlayed": len(wks),
                "weeks": wks,
            }

        # Rank players with 3+ 2026 games ahead of small samples, then by weeklyVorpAvg
        ordered = sorted(
            gids,
            key=lambda g: (
                2 if metrics_by_g[g]["weeksPlayed"] >= 3 else (1 if metrics_by_g[g]["weeksPlayed"] >= 1 else 0),
                metrics_by_g[g]["weeklyVorpAvg"],
                metrics_by_g[g]["weeklyVorpTotal"],
            ),
            reverse=True,
        )
        active_total = max(1, sum(1 for g in gids if metrics_by_g[g]["weeksPlayed"] >= 1))
        total_at_pos = len(ordered)
        for rk, g in enumerate(ordered, start=1):
            m = metrics_by_g[g]
            denom_rk = active_total if m["weeksPlayed"] >= 1 else total_at_pos
            top_pct = max(1, min(99, int(round(100.0 * min(rk, denom_rk) / max(1, denom_rk)))))
            if m["weeksPlayed"] >= 1:
                if top_pct <= 25:
                    badge = f"{m['weeklyVorpAvg']:+.1f} VORP/wk · Top {top_pct}% {pos} ({pos}{rk})"
                else:
                    badge = f"{m['weeklyVorpAvg']:+.1f} VORP/wk · {pos}{rk} ({m['positiveVorpRate']:.0f}% starter wks)"
            else:
                badge = f"0 wks in 2026 · Proj {m['weeklyVorpAvg']:+.1f} vs {pos}{cutoff_n} repl"
            valuations[g]["relativeDominance"] = {
                **m,
                "relativePosRank": rk,
                "totalAtPos": denom_rk,
                "topPct": top_pct,
                "badgeText": badge,
            }

    if effective_dynasty:
        thesis_summary = th.active_summary()
    else:
        raw_sum = th.active_summary()
        if th.is_default():
            thesis_summary = ["Redraft ROS (W14–W17 · Empirical VORP)"]
        else:
            # Strip Dynasty-only horizon/draft phrases if user switched into a Redraft league
            cleaned = [s for s in raw_sum if "5y DCF" not in s and "Forever" not in s and "Win-Now" not in s]
            thesis_summary = ["Redraft ROS (W14–W17)"] + cleaned

    result = {
        "players": valuations,
        "bySleeper": {v["sleeperId"]: v for v in valuations.values() if v.get("sleeperId")},
        "byName": {norm_name(v["name"]): v for v in valuations.values()},
        "marketIndex": market_idx,
        "scoring": sc.to_dict(),
        "empiricalReplacement": dict(rep_map),
        "starterCutoffs": dict(starter_cutoffs),
        "thesis": thesis_summary,
        "shareToken": th.to_share_token(),
        "mode": "dynasty" if effective_dynasty else "redraft",
        "superflex": effective_sf,
        "leagueAverageMatch": sc.league_average_match,
    }
    with _CACHE_LOCK:
        if len(_VAL_CACHE) > 24:
            _VAL_CACHE.clear()
        _VAL_CACHE[cache_key] = result
    return result
