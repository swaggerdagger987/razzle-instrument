"""Four-pillar CBV valuation engine (Income DCF, Peer Comps, Precedent Transactions, Cost Approach)."""

from __future__ import annotations

import json
import math
import statistics
import threading
from pathlib import Path
from typing import Any

from razzle.market import load_market_index, lookup_market, norm_name
from razzle.scoring import LeagueScoring, default_scoring
from razzle.thesis import UserThesis

ROOT = Path(__file__).resolve().parents[1]
NFL_DATA = ROOT / "screener" / "data" / "nfl"
ENGINE_DATA = ROOT / "screener" / "data" / "engine"

_CACHE_LOCK = threading.Lock()
_BASE_DATA: dict[str, Any] | None = None
_VAL_CACHE: dict[str, dict[str, Any]] = {}

# Positional aging curve parameters: (peak_age, pre_peak_slope, post_peak_decay)
AGE_CURVE = {
    "QB": (28.0, 0.025, 0.012),
    "RB": (24.0, 0.030, 0.058),
    "WR": (26.0, 0.032, 0.028),
    "TE": (27.0, 0.035, 0.024),
}

# Positional durability / expected games played baseline out of 17
DURABILITY_GAMES = {"QB": 15.8, "RB": 14.3, "WR": 15.2, "TE": 15.0}

# Positional DCF scaling constants onto the unified 0..10,000 equity scale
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
    """Load 2024-2026 nflverse season & week files, player-meta, and baseline engine snapshot."""
    global _BASE_DATA
    with _CACHE_LOCK:
        if _BASE_DATA is not None:
            return _BASE_DATA

    p26 = _safe_json(NFL_DATA / "2026.json").get("players") or []
    p25 = _safe_json(NFL_DATA / "2025.json").get("players") or []
    p24 = _safe_json(NFL_DATA / "2024.json").get("players") or []
    w26 = _safe_json(NFL_DATA / "2026-weeks.json").get("weeks") or {}
    w25 = _safe_json(NFL_DATA / "2025-weeks.json").get("weeks") or {}
    meta = _safe_json(NFL_DATA / "player-meta.json").get("players") or {}
    eng_snap = _safe_json(ENGINE_DATA / "screener.json").get("players") or {}
    eng_det = _safe_json(ENGINE_DATA / "player-details.json").get("players") or {}

    by26 = {r["gsisId"]: r for r in p26 if r.get("gsisId")}
    by25 = {r["gsisId"]: r for r in p25 if r.get("gsisId")}
    by24 = {r["gsisId"]: r for r in p24 if r.get("gsisId")}

    # Compute weekly scoring history per player for empirical volatility (SD) & floor
    weekly_ppr: dict[str, list[float]] = {}
    for weeks_dict in (w25, w26):
        for rows in weeks_dict.values():
            for row in rows:
                gid = row.get("gsisId")
                val = row.get("ppr")
                if gid and val is not None:
                    weekly_ppr.setdefault(gid, []).append(float(val))

    # Compute team skill PPR totals for empirical leverage / concentration ratio
    team_ppr: dict[str, float] = {}
    for row in p26 or p25:
        tm = str(row.get("team") or "").upper()
        if tm:
            team_ppr[tm] = team_ppr.get(tm, 0.0) + float(row.get("ppr") or 0.0)

    # Universe of active skill players: union of 2026, engine, and 2025 top players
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
        "weeklyPpr": weekly_ppr,
        "teamPpr": team_ppr,
        "meta": meta,
        "engSnap": eng_snap,
        "engDet": eng_det,
    }
    with _CACHE_LOCK:
        _BASE_DATA = bundle
    return bundle


def age_multiplier(pos: str, age: float, decay_scale: float = 1.0) -> float:
    """Positional aging curve factor at a given age (peaks near 1.0)."""
    peak, pre_slope, post_decay = AGE_CURVE.get(pos.upper(), (26.0, 0.03, 0.03))
    diff = float(age) - peak
    if diff <= 0:
        # Youth runway: slightly below peak early, rapidly approaching peak
        return max(0.76, min(1.06, 1.0 + 0.012 * abs(diff) - pre_slope * 0.25 * max(0.0, abs(diff) - 2.0)))
    return max(0.18, math.exp(-post_decay * decay_scale * (diff ** 1.65)))


def _draft_capital_score(draft_pick: int | None, years_exp: int | None, pos: str) -> float:
    """Normalized 0..100 NFL draft capital investment score."""
    if draft_pick is None or draft_pick <= 0:
        base = 18.0  # UDFA baseline
    else:
        base = 100.0 * math.exp(-0.0125 * (float(draft_pick) - 1.0))
        base = max(16.0, min(100.0, base))
    # Slight boost for R1 QBs/WRs where franchise runway is longest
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
) -> dict[str, Any]:
    """Pillar 4 — Cost Approach: NFL draft capital + fantasy replacement acquisition cost."""
    # 1. NFL franchise acquisition capital mapped onto 0..10,000 scale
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

    # 2. Fantasy replacement cost (what pick/startup capital replaces this PAR tier)
    par_pg = max(0.0, blended_ppg - rep_ppg)
    sf_qb = 1.28 if (pos == "QB" and is_superflex) else (0.75 if pos == "QB" else 1.0)
    fantasy_replace = (900.0 + (par_pg ** 1.28) * 520.0) * sf_qb
    fantasy_replace = min(10200.0, max(350.0, fantasy_replace))

    # Amortize NFL draft capital weight as NFL sample accumulates (high for rookies/Year 1-2)
    yoe = max(0, int(years_exp)) if years_exp is not None else 3
    if is_dynasty:
        nfl_weight = max(0.18, 0.72 * math.exp(-0.32 * yoe))
    else:
        nfl_weight = 0.12

    mid = nfl_weight * nfl_cap_val + (1.0 - nfl_weight) * fantasy_replace
    lo = min(nfl_cap_val, fantasy_replace) * 0.90 if abs(nfl_cap_val - fantasy_replace) > 600 else mid * 0.85
    hi = max(nfl_cap_val, fantasy_replace) * 1.06 if abs(nfl_cap_val - fantasy_replace) > 600 else mid * 1.15
    # Keep sensible width on Football Field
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


def _player_volume_and_eff(row26: dict[str, Any], row25: dict[str, Any], pos: str) -> tuple[float, float]:
    """Compute per-game opportunity volume and efficiency index from accounting rows."""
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
        att_pg = blended("att")
        car_pg = blended("car")
        py_pg = blended("py")
        ry_pg = blended("ry")
        vol = att_pg + car_pg * 1.8
        eff = (py_pg / max(1.0, att_pg)) + 0.15 * ry_pg
        return round(vol, 2), round(eff, 2)
    if pos == "RB":
        car_pg = blended("car")
        tgt_pg = blended("tgt")
        ry_pg = blended("ry")
        rey_pg = blended("rey")
        vol = car_pg + tgt_pg * 1.65
        eff = (ry_pg + rey_pg) / max(1.0, car_pg + tgt_pg)
        return round(vol, 2), round(eff, 2)
    # WR / TE
    tgt_pg = blended("tgt")
    rec_pg = blended("rec")
    rey_pg = blended("rey")
    vol = tgt_pg + blended("car") * 0.8
    eff = rey_pg / max(1.0, tgt_pg) + 1.5 * (rec_pg / max(1.0, tgt_pg))
    return round(vol, 2), round(eff, 2)


def _run_bayesian_overlay(thesis: UserThesis) -> dict[str, dict[str, float]]:
    """Run the workbook Bayesian engine if team/gut/player theses are active; return thesis deltas."""
    if not (thesis.team_theses or thesis.gut_calls or thesis.player_nudges):
        return {}
    try:
        from razzle.engine.service import get_workbook_bundle, run_with_config

        bundle = get_workbook_bundle()
        cfg = thesis.to_engine_config(bundle.config)
        cfg.simulation_draws = 500  # fast overlay for player projections; league MC runs separately
        result = run_with_config(cfg)
        out: dict[str, dict[str, float]] = {}
        for gsis, scr in result.screener.items():
            out[gsis] = {
                "proj": scr.thesis_pts,
                "projDefault": scr.default_pts,
                "sd": scr.thesis_sd,
                "ros": scr.ros_thesis,
                "rosDefault": scr.ros_default,
                "titleOddsPp": scr.title_odds_pp,
                "deltaRatio": (scr.thesis_pts / scr.default_pts) if scr.default_pts > 0.1 else 1.0,
            }
        return out
    except Exception:
        return {}


def _pct_ranks(values: dict[str, float]) -> dict[str, int]:
    if not values:
        return {}
    ordered = sorted(values.values())
    n = len(ordered)
    out: dict[str, int] = {}
    for k, v in values.items():
        below = sum(1 for x in ordered if x < v)
        out[k] = max(1, min(99, int(round(100.0 * below / max(1, n - 1))))) if n > 1 else 50
    return out


def compute_valuations(
    thesis: UserThesis | None = None,
    scoring: LeagueScoring | None = None,
    *,
    sleeper_index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute the full four-pillar valuation universe for all NFL skill players."""
    th = thesis or UserThesis()
    is_dyn = th.mode == "dynasty"
    sc = scoring or default_scoring(is_dynasty=is_dyn, is_superflex=th.superflex)
    # Respect thesis mode override while keeping compiled Sleeper scoring rules
    effective_dynasty = is_dyn
    effective_sf = sc.is_superflex if scoring is not None else th.superflex
    num_qbs = 2 if effective_sf else 1

    cache_key = f"{th.to_json()}|{sc.format_badge}|{effective_dynasty}|{num_qbs}"
    with _CACHE_LOCK:
        hit = _VAL_CACHE.get(cache_key)
        if hit is not None:
            return hit

    base = _load_base_accounting()
    market_idx = load_market_index(
        is_dynasty=effective_dynasty,
        num_qbs=num_qbs,
        num_teams=sc.num_teams,
        ppr=sc.rec,
    )
    eng_overlay = _run_bayesian_overlay(th)

    # Reverse map gsis_id -> sleeper_id if sleeper_index provided
    gsis_to_sleeper: dict[str, str] = {}
    if sleeper_index:
        for sid, srec in sleeper_index.items():
            gid = srec.get("gsis_id")
            if gid:
                gsis_to_sleeper[gid] = str(sid)

    rep_map = sc.positional_replacement_ppg()
    scale_key = f"{'dynasty' if effective_dynasty else 'redraft'}_{'sf' if effective_sf else '1qb'}"
    pos_scales = POS_VALUE_SCALE[scale_key]
    horizon = th.horizon_years if effective_dynasty else 1

    # Step 1: Collect raw metrics per player across the universe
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
        mkt = lookup_market(market_idx, sleeper_id=sid, name=name, pos=pos)
        if not sid and mkt and mkt.get("sleeperId"):
            sid = str(mkt["sleeperId"])

        # Age & draft capital (best available across nflverse, meta, and FantasyCalc)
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

        # Score 2026, 2025, 2024 under compiled league scoring rules
        gp26 = float(r26.get("gp") or 0)
        gp25 = float(r25.get("gp") or 0)
        gp24 = float(r24.get("gp") or 0)
        ppg26 = (sc.score_stat_row(r26) / gp26) if gp26 > 0 else None
        ppg25 = (sc.score_stat_row(r25) / gp25) if gp25 > 0 else None
        ppg24 = (sc.score_stat_row(r24) / gp24) if gp24 > 0 else None

        pos_mult = sc.scoring_multiplier_vs_ppr(pos)
        eng_proj = eng_ov.get("proj") if eng_ov else eng_base.get("proj")
        if eng_proj is not None:
            eng_proj = float(eng_proj) * pos_mult

        # Blend Bayesian engine + 2026 actuals + 2025 actuals + 2024 multi-year anchor
        num, den = 0.0, 0.0
        if eng_proj is not None and eng_proj > 0:
            num += eng_proj * 4.5
            den += 4.5
        if ppg26 is not None and gp26 > 0:
            w = min(6.0, gp26) * 0.85
            num += ppg26 * w
            den += w
        if ppg25 is not None and gp25 > 0:
            w = min(14.0, gp25) * 0.40
            num += ppg25 * w
            den += w
        if ppg24 is not None and gp24 >= 6:
            w = min(14.0, gp24) * (0.32 if gp25 < 10 else 0.16)
            num += ppg24 * w
            den += w

        if den > 0:
            base_ppg = num / den
        else:
            # Rookie/injury prior anchored to draft capital
            dc = _draft_capital_score(draft_pick, years_exp, pos)
            base_ppg = rep_map[pos] * (0.65 + 0.55 * (dc / 100.0))

        # Apply explicit Team Thesis σ & Player Aura Nudge even outside workbook 406
        team_mult = 1.0
        t_knobs = th.team_theses.get(team)
        if t_knobs:
            off_z = float(t_knobs.get("off_z") or 0.0)
            pass_z = float(t_knobs.get("pass_z") or 0.0)
            # If Bayesian engine already applied team_overrides for this player, apply residual only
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

        thesis_ppg = base_ppg * team_mult * nudge_mult

        # Weekly volatility SD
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
        dc_score = _draft_capital_score(draft_pick, years_exp, pos)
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
            "ppg26": round(ppg26, 2) if ppg26 is not None else None,
            "ppg25": round(ppg25, 2) if ppg25 is not None else None,
            "basePpg": round(base_ppg, 2),
            "thesisPpg": round(thesis_ppg, 2),
            "weeklySd": round(weekly_sd, 2),
            "teamMult": round(team_mult, 3),
            "nudgeMult": round(nudge_mult, 3),
            "volPg": vol_pg,
            "effIdx": eff_idx,
            "dcScore": dc_score,
            "consistencyRaw": round(consistency_raw, 3),
            "market": mkt,
            "engSnap": eng_base,
            "engOv": eng_ov,
            "r26": r26,
            "r25": r25,
            "meta": meta,
        }
        pos_buckets[pos].append(gid)

    # Step 2: Positional percentile ranks (for 6-axis Radar chart & open factor weight tilts)
    pos_percentiles: dict[str, dict[str, int]] = {gid: {} for gid in raw_records}
    for pos, gids in pos_buckets.items():
        if not gids:
            continue
        p_prod = _pct_ranks({g: raw_records[g]["thesisPpg"] for g in gids})
        p_vol = _pct_ranks({g: raw_records[g]["volPg"] for g in gids})
        p_eff = _pct_ranks({g: raw_records[g]["effIdx"] for g in gids})
        p_cons = _pct_ranks({g: raw_records[g]["consistencyRaw"] for g in gids})
        # Age runway: higher age_multiplier 3 years out = better dynasty runway
        p_age = _pct_ranks({g: age_multiplier(pos, raw_records[g]["age"] + 2.5, th.age_decay_scale) for g in gids})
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
    dcf_raw_by_gid: dict[str, float] = {}
    valuations: dict[str, dict[str, Any]] = {}

    weight_sum = max(
        1.0,
        th.w_production + th.w_volume + th.w_efficiency + th.w_age + th.w_draft_capital + th.w_consistency,
    )

    for gid, rec in raw_records.items():
        pos = rec["pos"]
        pcts = pos_percentiles[gid]
        rep = rep_map[pos]
        games_base = DURABILITY_GAMES[pos]

        # Open factor-weight tilt: compares user's custom factor weights vs balanced baseline
        # When user sets a weight to 0%, that factor's contribution is completely removed.
        user_factor_score = (
            th.w_production * pcts["production"]
            + th.w_volume * pcts["volume"]
            + th.w_efficiency * pcts["efficiency"]
            + th.w_age * pcts["ageRunway"]
            + th.w_draft_capital * pcts["draftCapital"]
            + th.w_consistency * pcts["consistency"]
        ) / weight_sum
        base_factor_score = (
            100 * pcts["production"]
            + 100 * pcts["volume"]
            + 100 * pcts["efficiency"]
            + 100 * pcts["ageRunway"]
            + 100 * pcts["draftCapital"]
            + 50 * pcts["consistency"]
        ) / 550.0
        # Tilt centered at 1.0; visibly moves rankings when weights shift or zero out
        factor_tilt = max(0.62, min(1.48, 1.0 + (user_factor_score - base_factor_score) * 0.0085))

        # Project Year 1..H cash flows (expected PAR discounted by user discount_rate)
        age0 = rec["age"]
        cur_age_mult = max(0.35, age_multiplier(pos, age0, th.age_decay_scale))
        cash_flows = []
        pv_mid = 0.0
        pv_low = 0.0
        pv_high = 0.0
        r_mid = th.discount_rate
        r_low = min(0.45, r_mid + 0.05)
        r_high = max(0.03, r_mid - 0.04)

        for yr_idx in range(horizon):
            age_t = age0 + yr_idx
            rel_age = age_multiplier(pos, age_t, th.age_decay_scale) / cur_age_mult
            # Young pre-peak players with high draft capital get modest developmental curve
            dev_bump = 1.0 + (0.045 * yr_idx if (age_t <= AGE_CURVE[pos][0] and yr_idx <= 2 and rec["dcScore"] >= 60) else 0.0)
            proj_ppg_t = rec["thesisPpg"] * rel_age * dev_bump
            # Include soft floor above replacement so bench upside isn't zeroed abruptly
            raw_par_pg = proj_ppg_t - rep
            par_pg = raw_par_pg if raw_par_pg > 0 else max(0.0, (proj_ppg_t - rep * 0.72) * 0.25)
            ann_par = par_pg * games_base
            df_mid = 1.0 / ((1.0 + r_mid) ** yr_idx)
            df_low = 1.0 / ((1.0 + r_low) ** yr_idx)
            df_high = 1.0 / ((1.0 + r_high) ** yr_idx)
            pv_t = ann_par * df_mid
            pv_mid += pv_t
            pv_low += max(0.0, ann_par * 0.86) * df_low
            pv_high += (ann_par * 1.14) * df_high
            cash_flows.append(
                {
                    "year": 2026 + yr_idx,
                    "age": round(age_t, 1),
                    "ppg": round(proj_ppg_t, 1),
                    "par": round(ann_par, 1),
                    "ageFactor": round(rel_age, 2),
                    "discountFactor": round(df_mid, 3),
                    "pvPar": round(pv_t, 1),
                }
            )

        # Convert PV(PAR) onto unified 0..10,000+ equity scale with smooth elite tail (no flat cap)
        norm_anchor = (560.0 * (horizon / 5.0) ** 0.72) if effective_dynasty else 175.0
        pos_scale = pos_scales[pos]
        # Blend slight draft-capital option value for young/rookie players in dynasty
        option_val = (rec["dcScore"] * 10.0 * (th.w_draft_capital / 100.0)) if (effective_dynasty and age0 <= 24.5) else 0.0

        def to_equity(pv_val: float) -> int:
            raw = ((max(0.0, pv_val) / max(45.0, norm_anchor)) ** 0.88) * 8600.0 * pos_scale * factor_tilt + option_val
            if raw > 9500.0:
                raw = 9500.0 + 2200.0 * (1.0 - math.exp(-(raw - 9500.0) / 3500.0))
            return int(round(max(100.0, raw)))

        dcf_mid = to_equity(pv_mid)
        dcf_low = min(dcf_mid - 150, to_equity(pv_low))
        dcf_high = max(dcf_mid + 150, to_equity(pv_high))
        dcf_raw_by_gid[gid] = pv_mid

        # Pillar 4: Cost Approach
        cost = _cost_approach_range(
            rec["draftPick"],
            rec["yearsExp"],
            pos,
            rec["thesisPpg"],
            rep,
            effective_dynasty,
            effective_sf,
        )

        # Pillar 3: Precedent Transactions (FantasyCalc live trade values)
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
            else {
                "low": None,
                "mid": None,
                "high": None,
                "trend30Day": None,
                "overallRank": None,
                "positionRank": None,
                "tier": None,
                "tradeFreq": None,
                "rosterPct": None,
                "available": False,
            }
        )

        # Empirical Leverage Index (derived from team scoring share + usage concentration + scarcity)
        tm_tot = base["teamPpr"].get(rec["team"], 0.0)
        p_tot = float((rec["r26"] or {}).get("ppr") or 0.0)
        team_share = (p_tot / tm_tot) if tm_tot > 20.0 else 0.14
        lev_score = int(
            round(
                max(
                    12.0,
                    min(
                        98.0,
                        0.42 * pcts["volume"]
                        + 0.28 * min(100.0, team_share * 320.0)
                        + 0.30 * pcts["production"],
                    ),
                )
            )
        )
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
            "thesisPpg": rec["thesisPpg"],
            "basePpg": rec["basePpg"],
            "weeklySd": rec["weeklySd"],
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
                "note": (
                    f"{rec['name']} accounts for {team_share * 100:.1f}% of {rec['team'] or 'team'} skill scoring "
                    f"(P{pcts['volume']} {pos} volume, P{pcts['production']} production)."
                ),
            },
            "pillars": {
                "income": {
                    "low": max(50, dcf_low),
                    "mid": dcf_mid,
                    "high": dcf_high,
                    "pvPar": round(pv_mid, 1),
                    "cashFlows": cash_flows,
                },
                "comps": {"low": None, "mid": None, "high": None, "peers": []},
                "precedent": precedent,
                "cost": cost,
            },
            "engineTitlePp": (
                rec["engOv"].get("titleOddsPp")
                if rec["engOv"]
                else (rec["engSnap"].get("titleOddsPp") if rec["engSnap"] else None)
            ),
            "engineRos": (
                rec["engOv"].get("ros")
                if rec["engOv"]
                else (rec["engSnap"].get("ros") if rec["engSnap"] else None)
            ),
        }

    # Step 4: Pillar 2 — Comparable Players (Trading Comps) using real metric z-scores within position
    for pos, gids in pos_buckets.items():
        priced = [g for g in gids if valuations[g]["pillars"]["precedent"]["available"]]
        if not priced:
            continue
        # Compute positional mean/sd over priced peers so elite tiers compare to elite peers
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
                me["pillars"]["comps"] = {
                    "low": int(p25),
                    "mid": int(med),
                    "high": int(p75),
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

    # Step 5: Compute Razzle Composite & Mispricing Edge
    for gid, v in valuations.items():
        inc = v["pillars"]["income"]["mid"]
        cmp_val = v["pillars"]["comps"]["mid"]
        prec_val = v["pillars"]["precedent"]["mid"]
        cost_val = v["pillars"]["cost"]["mid"]

        # Market benchmark prefers Precedent Transactions (real trades), falls back to Peer Comps
        mkt_bench = prec_val if prec_val is not None else cmp_val
        parts = [(0.50, inc), (0.12, cost_val)]
        if cmp_val is not None:
            parts.append((0.18, cmp_val))
        if prec_val is not None:
            parts.append((0.20, prec_val))
        w_sum = sum(w for w, _ in parts)
        composite = int(round(sum(w * val for w, val in parts) / w_sum))

        if mkt_bench is not None and mkt_bench > 0:
            edge = inc - mkt_bench
            edge_pct = round(100.0 * edge / max(400.0, float(mkt_bench)), 1)
            signal = "Undervalued" if edge_pct >= 12.0 else ("Overvalued" if edge_pct <= -12.0 else "Fair Value")
        else:
            edge = None
            edge_pct = None
            signal = "Unpriced"

        v["intrinsicValue"] = inc
        v["marketValue"] = mkt_bench
        v["compsValue"] = cmp_val
        v["costValue"] = cost_val
        v["compositeValue"] = composite
        v["mispricing"] = edge
        v["mispricingPct"] = edge_pct
        v["signal"] = signal

    # Overall ranks by intrinsic value
    ranked = sorted(valuations.values(), key=lambda x: (-x["intrinsicValue"], x["name"]))
    pos_cnt: dict[str, int] = {}
    for idx, row in enumerate(ranked, start=1):
        row["intrinsicRank"] = idx
        p = row["pos"]
        pos_cnt[p] = pos_cnt.get(p, 0) + 1
        row["intrinsicPosRank"] = pos_cnt[p]

    result = {
        "players": valuations,
        "bySleeper": {v["sleeperId"]: v for v in valuations.values() if v.get("sleeperId")},
        "byName": {norm_name(v["name"]): v for v in valuations.values()},
        "marketIndex": market_idx,
        "scoring": sc.to_dict(),
        "thesis": th.active_summary(),
        "mode": "dynasty" if effective_dynasty else "redraft",
        "superflex": effective_sf,
    }
    with _CACHE_LOCK:
        if len(_VAL_CACHE) > 24:
            _VAL_CACHE.clear()
        _VAL_CACHE[cache_key] = result
    return result
