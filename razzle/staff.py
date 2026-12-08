"""Six-staff film-room intelligence engine (Razzle, Octo, Hawkeye, Dr. Dolphin, Bones, Atlas).

Strict Voice Law (design/VOICE.md): zero "AI", "LLM", or "chatbot" phrasing in user-facing copy.
Works 100% live out of the box via deterministic evidence-packet synthesis, and seamlessly
upgrades to model-backed prose when RAZZLE_MODEL_KEY is set.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

STAFF_ROSTER = {
    "razzle": {"name": "Razzle", "icon": "🐯", "role": "Chief of Staff", "tone": "razzle"},
    "octo": {"name": "Octo", "icon": "🐙", "role": "Quant · Valuation", "tone": "octo"},
    "hawkeye": {"name": "Hawkeye", "icon": "🎯", "role": "Scout · Usage", "tone": "hawk"},
    "dolphin": {"name": "Dr. Dolphin", "icon": "🐬", "role": "Medical · Risk", "tone": "dolphin"},
    "bones": {"name": "Bones", "icon": "🦴", "role": "Diplomat · Market", "tone": "bones"},
    "atlas": {"name": "Atlas", "icon": "📚", "role": "Historian · Ledger", "tone": "atlas"},
}

MODEL_URL_DEFAULT = "https://api.openai.com/v1/chat/completions"
MODEL_NAME_DEFAULT = "gpt-4o-mini"

STAFF_SYSTEM_PROMPT = (
    "You are Razzle's six-person fantasy football film-room staff (Razzle Chief of Staff, "
    "Octo Quant, Hawkeye Scout, Dr. Dolphin Medical, Bones Diplomat, Atlas Historian). "
    "Ground every number strictly in the supplied evidence packet (Football Field pillars, "
    "Sleeper league rosters, manager pressure map, and active thesis). "
    "Never hedge with 'consider' or 'might'. Never mention software, models, or bots. "
    "Present expected outcomes, valuation spreads, and trade leverage like a sharp front-office desk."
)


def player_desk_notes(
    val: dict[str, Any] | None,
    bio: dict[str, Any] | None,
    league_owners: list[str] | None = None,
    league_intel: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Generate 4 grounded staff desk notes for a player tear sheet."""
    if not val:
        return []
    notes: list[dict[str, str]] = []
    name = val.get("name") or "Player"
    pos = val.get("pos") or ""
    p = val.get("pillars") or {}
    inc = (p.get("income") or {}).get("mid")
    prec = (p.get("precedent") or {}).get("mid")
    cmp_v = (p.get("comps") or {}).get("mid")
    cost = (p.get("cost") or {}).get("mid")
    edge_pct = val.get("mispricingPct")
    radar = val.get("radar") or {}
    lev = val.get("leverage") or {}

    # 1. Octo — Quant / Valuation Football Field spread
    if inc is not None and prec is not None:
        gap = inc - prec
        stance = (
            f"trades at a {abs(edge_pct):.1f}% market discount ({inc:,} DCF vs {prec:,} precedent trades)"
            if (edge_pct or 0) >= 8
            else (
                f"carries a {abs(edge_pct):.1f}% market premium ({prec:,} trades vs {inc:,} DCF)"
                if (edge_pct or 0) <= -8
                else f"is priced right on intrinsic value ({inc:,} DCF vs {prec:,} trades)"
            )
        )
        comp_txt = f" Peer comps cluster around {cmp_v:,}." if cmp_v else ""
        notes.append(
            {
                **STAFF_ROSTER["octo"],
                "staff": "Octo",
                "body": f"Under your active thesis, {name} {stance} ({gap:+,} equity spread).{comp_txt}",
            }
        )
    elif inc is not None:
        notes.append(
            {
                **STAFF_ROSTER["octo"],
                "staff": "Octo",
                "body": f"Intrinsic DCF marks {name} at {inc:,} (PV(PAR) {(p.get('income') or {}).get('pvPar', 0):.1f}; cost anchor {cost:,}).",
            }
        )

    # 2. Hawkeye — Scout / Usage, Efficiency & Weekly VORP
    rd = val.get("relativeDominance") or {}
    vorp_txt = (
        f" Relative Dominance: {rd['badgeText']} (avg weekly z {rd.get('avgWeeklyZ', 0.0):+.2f})."
        if rd.get("badgeText")
        else ""
    )
    notes.append(
        {
            **STAFF_ROSTER["hawkeye"],
            "staff": "Hawkeye",
            "body": (
                f"P{radar.get('volume', 50)} {pos} opportunity, P{radar.get('efficiency', 50)} efficiency, "
                f"and {lev.get('teamSharePct', 0):.1f}% of {val.get('team') or 'team'} skill scoring "
                f"(Empirical Leverage {lev.get('score', 50)} · {lev.get('tier', 'Core')}).{vorp_txt}"
            ),
        }
    )

    # 3. Dr. Dolphin — Medical / Volatility & Availability (grounded in live MacBook Intel Store)
    bridge = val.get("valuationBridge") or {}
    intel = val.get("intel") or {}
    status = str(bridge.get("status") or (bio or {}).get("injury_status") or "Active")
    body_part = str(bridge.get("bodyPart") or intel.get("bodyPart") or "")
    avail_delta = int(bridge.get("availabilityDelta") or 0)
    y1_rec = float(bridge.get("year1RecoveryPct") or 0.0)
    ros_exp = float(bridge.get("rosExpectedGames") if bridge.get("rosExpectedGames") is not None else 4.0)
    sd = val.get("weeklySd") or 0
    ppg = val.get("thesisPpg") or 0
    if status != "Active":
        bp_txt = f" ({body_part})" if body_part else ""
        rec_txt = f" Year+1 recovery discount: {y1_rec:+.1f}%." if y1_rec < 0 else ""
        med_body = (
            f"Live desk status: {status}{bp_txt} — {ros_exp:.1f}/4 expected ROS games "
            f"({avail_delta:+,} equity impact in Valuation Bridge).{rec_txt} "
            f"When active, weekly distribution runs {ppg:.1f} ± {sd:.1f} PPG."
        )
    else:
        med_body = f"Clean wire status (4/4 expected ROS games). Weekly distribution is {ppg:.1f} ± {sd:.1f} PPG (P{radar.get('consistency', 50)} floor stability; P{radar.get('ageRunway', 50)} age runway at {val.get('age')} yrs)."
    notes.append({**STAFF_ROSTER["dolphin"], "staff": "Dr. Dolphin", "body": med_body})

    # 4. Bones — Diplomat / League Market & Ownership Context
    if league_owners and league_intel:
        owner_name = league_owners[0]
        owner_row = next((t for t in league_intel.get("teams") or [] if t["label"] == owner_name), None)
        if owner_row:
            bones_body = (
                f"Rostered by {owner_name} ({owner_row['record']}, {owner_row['archetype']}, "
                f"pressure {owner_row['pressure']}/100 — {owner_row['pressureTier']}). "
                f"{'High-leverage negotiation window.' if owner_row['pressure'] >= 65 else 'Owner has breathing room; lead with package structure.'}"
            )
        else:
            bones_body = f"Rostered by {owner_name} in your saved league."
    else:
        tr_30 = (p.get("precedent") or {}).get("trend30Day")
        tr_txt = f"30-day trade market trend is {tr_30:+,}." if tr_30 is not None else "Watching trade velocity across Dynasty markets."
        bones_body = f"{tr_txt} Draft capital cost anchor sits at {cost:,} ({(p.get('cost') or {}).get('label', 'pick curve')})."
    notes.append({**STAFF_ROSTER["bones"], "staff": "Bones", "body": bones_body})
    return notes


def trade_desk_notes(trade_eval: dict[str, Any], league_intel: dict[str, Any] | None = None) -> list[dict[str, str]]:
    """Generate Octo, Bones, and Dr. Dolphin notes for a Trade Sandbox package."""
    notes: list[dict[str, str]] = []
    if not trade_eval or (not trade_eval["sideA"] and not trade_eval["sideB"]):
        return notes

    d_inc = trade_eval["deltaIncome"]
    d_mkt = trade_eval["deltaPrecedent"]
    winner = "Side B (Receiving)" if d_inc > 0 else ("Side A (Sending)" if d_inc < 0 else "Dead Even")
    odds_txt = ""
    if trade_eval.get("oddsDeltas"):
        inv = [o for o in trade_eval["oddsDeltas"] if o["involved"]]
        if inv:
            odds_txt = " Title odds move: " + ", ".join(f"{o['label']} {o['deltaTitle']:+.1f} pp" for o in inv) + "."

    notes.append(
        {
            **STAFF_ROSTER["octo"],
            "staff": "Octo",
            "body": (
                f"Intrinsic DCF leans {winner} by {abs(d_inc):,} equity points "
                f"(Side A {trade_eval['totalsA']['income']:,} vs Side B {trade_eval['totalsB']['income']:,}); "
                f"Precedent market gap is {d_mkt:+,}.{odds_txt}"
            ),
        }
    )

    # Check market vs intrinsic arb
    arb = d_inc - d_mkt
    if abs(arb) >= 600:
        arb_txt = (
            f"Classic voting-vs-weighing spread: Side B gains {arb:+,} more in your DCF than the market charges in precedent trades."
            if arb > 0
            else f"Market prices Side B {abs(arb):,} richer than your DCF — check if you can extract an extra pick."
        )
    else:
        arb_txt = "Your intrinsic valuation and precedent market trades are tightly aligned on this structure."
    notes.append({**STAFF_ROSTER["bones"], "staff": "Bones", "body": arb_txt})

    injured = [a for a in (trade_eval["sideA"] + trade_eval["sideB"]) if a.get("injury")]
    if injured:
        inj_str = ", ".join(f"{a['name']} ({a['injury']})" for a in injured)
        notes.append(
            {
                **STAFF_ROSTER["dolphin"],
                "staff": "Dr. Dolphin",
                "body": f"Active medical flags in this package: {inj_str}. Discount near-term playoff availability accordingly.",
            }
        )
    return notes


def build_war_room_briefing(
    league_intel: dict[str, Any] | None,
    val_universe: dict[str, Any],
    thesis_summary: list[str],
) -> list[dict[str, Any]]:
    """Build real-data opening staff thread grounded in connected Sleeper league + Football Field."""
    messages: list[dict[str, Any]] = []
    mode_label = (val_universe.get("mode") or "dynasty").title()
    thesis_txt = " · ".join(thesis_summary) if thesis_summary else "Razzle Baseline"

    if not league_intel or not league_intel.get("mine"):
        top3 = sorted(
            (v for v in (val_universe.get("players") or {}).values() if v.get("mispricingPct") is not None and (v.get("marketValue") or 0) >= 3500),
            key=lambda x: -(x.get("mispricing") or 0),
        )[:3]
        top_txt = ", ".join(f"{p['name']} ({p['mispricingPct']:+.1f}%)" for p in top3) if top3 else "screener loaded"
        messages.extend(
            [
                {
                    "staff": "Razzle 🐯 · Chief of Staff",
                    "tone": "razzle",
                    "urgent": False,
                    "body": f"Film room is live ({mode_label} desk · {thesis_txt}). Connect a Sleeper username on Home to pull your real rosters, Monte Carlo odds, and in-league trades.",
                },
                {
                    "staff": "Octo 🐙 · Quant",
                    "tone": "octo",
                    "urgent": False,
                    "body": f"Biggest Football Field discounts on the board right now: {top_txt}. Ask me about any player, matchup, or trade package.",
                },
            ]
        )
        return messages

    my = league_intel["mine"]
    lg_name = league_intel["leagueName"]
    sc = league_intel["scoring"]
    fmt = sc.format_badge
    teams = league_intel["teams"]
    rank_odds = next((i + 1 for i, t in enumerate(teams) if t["roster_id"] == my["roster_id"]), 1)
    teams_by_val = sorted(teams, key=lambda x: -x["intrinsicValue"])
    rank_val = next((i + 1 for i, t in enumerate(teams_by_val) if t["roster_id"] == my["roster_id"]), 1)
    rec_txt = my["record"]
    if sc.league_average_match and my.get("h2hRecord") and my.get("medianRecord"):
        rec_txt += f" ({my['h2hRecord']} H2H · {my['medianRecord']} vs Median)"
    med_note = " Dual-win Median scoring rewards weekly floor consistency." if sc.league_average_match else ""

    messages.append(
        {
            "staff": "Razzle 🐯 · Chief of Staff",
            "tone": "razzle",
            "urgent": False,
            "body": (
                f"{lg_name} ({fmt}) is on the board. {my['label']} ({rec_txt}) sits #{rank_odds} in simulated "
                f"title odds ({my['titlePct']:.1f}%, playoff {my['playoffPct']:.1f}%, exp {my['expWins']:.1f} W) and #{rank_val} in Intrinsic Portfolio Value "
                f"({my['intrinsicValue']:,} vs {my['marketValue']:,} market).{med_note} Active thesis: {thesis_txt}."
            ),
        }
    )

    # Dr. Dolphin — urgent medical check on user's roster
    injured = [a for a in my["assets"] if a.get("injury")]
    if injured:
        inj_txt = ", ".join(f"{a['name']} ({a['injury']})" for a in injured[:4])
        messages.append(
            {
                "staff": "Dr. Dolphin 🐬 · Medical",
                "tone": "dolphin",
                "urgent": True,
                "body": f"Active injury exposure on your roster: {inj_txt}. Optimal lineup projection is {my['weeklyMu']:.1f} ± {my['weeklySd']:.1f} PPG factoring wire status.",
            }
        )
    else:
        messages.append(
            {
                "staff": "Dr. Dolphin 🐬 · Medical",
                "tone": "dolphin",
                "urgent": False,
                "body": f"Clean medical sheet for {my['label']} — no Out/IR/Questionable flags on core skill assets right now.",
            }
        )

    # Octo — top Football Field opportunity on user's roster
    if league_intel.get("flags"):
        f0 = league_intel["flags"][0]
        messages.append(
            {
                "staff": "Octo 🐙 · Quant",
                "tone": "octo",
                "urgent": False,
                "body": f"Portfolio flag — {f0['player']} ({f0['tag']}): {f0['detail']}",
            }
        )

    # Bones — top rival trade target + manager pressure
    if league_intel.get("tradeTargets"):
        t0 = league_intel["tradeTargets"][0]
        messages.append(
            {
                "staff": "Bones 🦴 · Diplomat",
                "tone": "bones",
                "urgent": False,
                "body": (
                    f"Best market mismatch in {lg_name}: {t0['player']} on {t0['owner']} "
                    f"({t0['ownerArchetype']}, pressure {t0['ownerPressure']}/100). "
                    f"Your DCF marks him at {t0['intrinsic']:,} vs {t0['market']:,} market ({t0['edgePct']:+.1f}%)."
                ),
            }
        )

    return messages


_PLAYER_ALIASES = {
    "jsn": "jaxon smith-njigba",
    "cmc": "christian mccaffrey",
    "arsb": "amon-ra st. brown",
    "jj": "justin jefferson",
    "jjettas": "justin jefferson",
    "jt": "jonathan taylor",
    "cd": "ceedee lamb",
    "ceedee": "ceedee lamb",
    "bijan": "bijan robinson",
    "gibbs": "jahmyr gibbs",
    "puka": "puka nacua",
    "jamarr": "ja'marr chase",
    "ja'marr": "ja'marr chase",
    "etienne": "travis etienne",
}

_PICK_RE = re.compile(
    r"\b(?:(?P<tier>early|mid|late)\s+)?(?:(?P<yr>202[6-9]|2030)\s+)?(?:rd\.?\s*|round\s+)?(?P<rnd>[1-4])(?:st|nd|rd|th)?(?:\s+(?:round\s+)?pick)?\b",
    re.IGNORECASE,
)


def _extract_picks_from_text(text: str) -> list[str]:
    """Extract canonical PICK:YYYY:R:Tier tokens from natural language like '2027 1st' or 'early 2028 2nd'."""
    picks: list[str] = []
    # Require either a year, an ordinal suffix (1st/2nd/3rd/4th), 'rd'/'round', or 'pick' so stray numbers don't match
    pat = re.compile(
        r"\b(?:(?P<tier>early|mid|late)\s+)?"
        r"(?:(?P<yr>202[6-9]|2030)\s+)?"
        r"(?:(?:rd\.?|round)\s*(?P<rnd_a>[1-4])|(?P<rnd_b>[1-4])(?:st|nd|rd|th))"
        r"(?:\s+(?:round\s+)?pick)?\b",
        re.IGNORECASE,
    )
    for m in pat.finditer(text or ""):
        rnd = int(m.group("rnd_a") or m.group("rnd_b") or 1)
        yr = m.group("yr") or "2027"
        tier_raw = (m.group("tier") or "Mid").strip().capitalize()
        tier = tier_raw if tier_raw in ("Early", "Mid", "Late") else "Mid"
        picks.append(f"PICK:{yr}:{rnd}:{tier}")
    return picks


def _find_mentioned_players(question: str, val_universe: dict[str, Any], *, limit: int = 6) -> list[dict[str, Any]]:
    """Find players referenced by full name, nickname, or unique last name, preserving mention order."""
    q_low = (question or "").lower()
    q_padded = re.sub(r"[^a-z0-9'\-\.\s]", " ", q_low)
    q_padded = " " + re.sub(r"\s+", " ", q_padded).strip() + " "

    players = list((val_universe.get("players") or {}).values())
    by_exact_lower = {(p.get("name") or "").lower(): p for p in players if p.get("name")}

    matched: list[tuple[int, int, dict[str, Any]]] = []
    seen_gsis: set[str] = set()
    used_spans: list[tuple[int, int]] = []

    def _overlaps(s: int, e: int) -> bool:
        return any(not (e <= us or s >= ue) for us, ue in used_spans)

    # 1. Exact full-name matches (longest names first, highest value tiebreak)
    for p in sorted(players, key=lambda x: (-len(x.get("name") or ""), -x["intrinsicValue"])):
        nm = (p.get("name") or "").lower()
        if len(nm) < 4:
            continue
        idx = q_padded.find(f" {nm} ")
        if idx >= 0 and not _overlaps(idx, idx + len(nm) + 2):
            seen_gsis.add(p["gsisId"])
            used_spans.append((idx, idx + len(nm) + 2))
            matched.append((idx, -p["intrinsicValue"], p))

    # 2. Alias / nickname matches
    for alias, canon in _PLAYER_ALIASES.items():
        p = by_exact_lower.get(canon)
        if not p or p["gsisId"] in seen_gsis:
            continue
        idx = q_padded.find(f" {alias} ")
        if idx >= 0 and not _overlaps(idx, idx + len(alias) + 2):
            seen_gsis.add(p["gsisId"])
            used_spans.append((idx, idx + len(alias) + 2))
            matched.append((idx, -p["intrinsicValue"], p))

    # 3. Last-name matches (len >= 5, pick highest intrinsic value player per last name)
    for p in sorted(players, key=lambda x: -x["intrinsicValue"]):
        if p["gsisId"] in seen_gsis:
            continue
        nm = (p.get("name") or "").lower()
        parts = nm.split()
        if len(parts) < 2:
            continue
        last = parts[-1]
        if last in ("jr.", "jr", "sr.", "sr", "ii", "iii", "iv") and len(parts) >= 3:
            last = parts[-2]
        if len(last) < 5:
            continue
        idx = q_padded.find(f" {last} ")
        if idx >= 0 and not _overlaps(idx, idx + len(last) + 2):
            seen_gsis.add(p["gsisId"])
            used_spans.append((idx, idx + len(last) + 2))
            matched.append((idx, -p["intrinsicValue"], p))

    matched.sort(key=lambda t: (t[0], t[1]))
    return [p for _, _, p in matched[:limit]]


def _parse_trade_sides(
    question: str,
    val_universe: dict[str, Any],
) -> tuple[list[str], list[str]] | None:
    """Split a natural-language trade query into (side_a_keys, side_b_keys) for players + draft picks."""
    split_pat = re.compile(r"\s+(?:for|⇄|<->|->|=>|versus)\s+|⇄", re.IGNORECASE)
    parts = split_pat.split(question or "", maxsplit=1)
    if len(parts) != 2:
        return None
    left_txt, right_txt = parts[0], parts[1]
    left_players = _find_mentioned_players(left_txt, val_universe, limit=4)
    right_players = _find_mentioned_players(right_txt, val_universe, limit=4)
    left_picks = _extract_picks_from_text(left_txt)
    right_picks = _extract_picks_from_text(right_txt)
    side_a = [p["gsisId"] for p in left_players] + left_picks
    side_b = [p["gsisId"] for p in right_players] + right_picks
    if not side_a or not side_b:
        return None
    return side_a, side_b


def _answer_live_trade(
    side_a_keys: list[str],
    side_b_keys: list[str],
    val_universe: dict[str, Any],
    league_intel: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Run live 4-pillar trade math + real league Monte Carlo simulation when rosters match."""
    from razzle.portfolio import evaluate_trade_sandbox, simulate_league_moves

    team_a_rid: int | None = None
    team_b_rid: int | None = None
    sim_res: dict[str, Any] | None = None

    if league_intel and league_intel.get("teams"):
        owner_by_gsis: dict[str, int] = {}
        for t in league_intel["teams"]:
            for a in t.get("assets") or []:
                if a.get("gsisId"):
                    owner_by_gsis[a["gsisId"]] = int(t["roster_id"])
        for k in side_a_keys:
            if not k.startswith("PICK:") and k in owner_by_gsis:
                team_a_rid = owner_by_gsis[k]
                break
        for k in side_b_keys:
            if not k.startswith("PICK:") and k in owner_by_gsis:
                team_b_rid = owner_by_gsis[k]
                break
        if team_a_rid is None and league_intel.get("mine"):
            my_rid = int(league_intel["mine"]["roster_id"])
            if team_b_rid != my_rid:
                team_a_rid = my_rid

        if team_a_rid and team_b_rid and team_a_rid != team_b_rid:
            moves: list[dict[str, Any]] = []
            players_map = val_universe.get("players") or {}
            for k in side_a_keys:
                if k.startswith("PICK:"):
                    ps = k.split(":")
                    moves.append({"kind": "pick", "season": ps[1], "round": int(ps[2]), "label": f"{ps[1]} Rd {ps[2]}", "fromRid": team_a_rid, "toRid": team_b_rid})
                elif k in players_map:
                    v = players_map[k]
                    moves.append({"kind": "player", "gsisId": k, "sleeperId": v.get("sleeperId") or "", "name": v["name"], "fromRid": team_a_rid, "toRid": team_b_rid})
            for k in side_b_keys:
                if k.startswith("PICK:"):
                    ps = k.split(":")
                    moves.append({"kind": "pick", "season": ps[1], "round": int(ps[2]), "label": f"{ps[1]} Rd {ps[2]}", "fromRid": team_b_rid, "toRid": team_a_rid})
                elif k in players_map:
                    v = players_map[k]
                    moves.append({"kind": "player", "gsisId": k, "sleeperId": v.get("sleeperId") or "", "name": v["name"], "fromRid": team_b_rid, "toRid": team_a_rid})
            if moves:
                try:
                    sim_res = simulate_league_moves(league_intel, moves, val_universe, None, draws=600)
                except Exception:
                    sim_res = None

    ev = evaluate_trade_sandbox(
        side_a_keys=side_a_keys,
        side_b_keys=side_b_keys,
        val_universe=val_universe,
        league_intel=league_intel if sim_res is None else None,
        team_a_rid=team_a_rid,
        team_b_rid=team_b_rid,
    )
    a_lbl = " + ".join(x["name"] for x in ev["sideA"])
    b_lbl = " + ".join(x["name"] for x in ev["sideB"])
    d_inc = ev["deltaIncome"]
    d_mkt = ev["deltaPrecedent"]
    d_cmp = ev["deltaComps"]
    d_cst = ev["deltaCost"]

    replies: list[dict[str, Any]] = [
        {
            "staff": "Octo 🐙 · Quant",
            "tone": "octo",
            "urgent": False,
            "body": (
                f"Live 4-Pillar Trade Math — Send ({a_lbl}) vs Receive ({b_lbl}): "
                f"Income DCF {ev['totalsA']['income']:,} vs {ev['totalsB']['income']:,} ({d_inc:+,}) · "
                f"Market {ev['totalsA']['precedent']:,} vs {ev['totalsB']['precedent']:,} ({d_mkt:+,}) · "
                f"Peer Comps {d_cmp:+,} · Draft Cost {d_cst:+,}."
            ),
        }
    ]

    odds_note = ""
    if sim_res:
        by_rid = {int(t["roster_id"]): t for t in sim_res.get("teams") or []}
        ta = by_rid.get(team_a_rid or -1)
        tb = by_rid.get(team_b_rid or -1)
        bits = []
        for t in (ta, tb):
            if not t:
                continue
            st_diff = ""
            if t.get("addedStarters"):
                st_diff = f" (starts {', '.join(t['addedStarters'][:2])})"
            bits.append(
                f"{t['label']}: Title {t['beforeTitle']:.1f}% → {t['afterTitle']:.1f}% ({t['deltaTitle']:+.1f} pp), "
                f"Playoffs {t['beforePlayoff']:.1f}% → {t['afterPlayoff']:.1f}% ({t['deltaPlayoff']:+.1f} pp), "
                f"Lineup {t['deltaMu']:+.1f} PPG{st_diff}"
            )
        if bits:
            odds_note = " | ".join(bits)
            replies.append(
                {
                    "staff": "Bones 🦴 · Diplomat",
                    "tone": "bones",
                    "urgent": False,
                    "body": f"Live League Monte Carlo impact: {odds_note}.",
                }
            )
    else:
        arb = d_inc - d_mkt
        if abs(arb) >= 500:
            bones_txt = (
                f"Arbitrage spread: Receiving side beats Market by {arb:+,} in your DCF — strong value capture."
                if arb > 0
                else f"Market premium check: Street prices Receiving side {abs(arb):,} higher than your DCF; ask for a pick sweetener."
            )
        else:
            bones_txt = "Your DCF and live consensus market trades agree closely on this package."
        replies.append({"staff": "Bones 🦴 · Diplomat", "tone": "bones", "urgent": False, "body": bones_txt})

    injured = [x for x in (ev["sideA"] + ev["sideB"]) if x.get("injury")]
    if injured:
        replies.append(
            {
                "staff": "Dr. Dolphin 🐬 · Medical",
                "tone": "dolphin",
                "urgent": True,
                "body": "Medical flags inside this trade: " + ", ".join(f"{x['name']} ({x['injury']})" for x in injured) + ".",
            }
        )

    verdict_side = f"Receive ({b_lbl})" if d_inc >= 0 else f"Keep ({a_lbl})"
    replies.append(
        {
            "staff": "Razzle 🐯 · Chief of Staff",
            "tone": "razzle",
            "urgent": False,
            "body": (
                f"Verdict: {verdict_side} wins intrinsic DCF by {abs(d_inc):,} points"
                + (f" ({d_mkt:+,} vs market)." if d_mkt else ".")
                + " Stage this exact package in League Lab to test multi-team ripples and copy a Reddit table."
            ),
        }
    )
    return replies


def _answer_start_sit(
    players: list[dict[str, Any]],
    league_intel: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Run live Start/Sit decision math using Projected PPG, Weekly VORP, Weekly σ, Median rule, and injury availability."""
    is_median = bool(league_intel and league_intel["scoring"].league_average_match)

    scored: list[tuple[float, dict[str, Any], float, float, str]] = []
    for p in players[:4]:
        intel = p.get("intel") or {}
        avail = float(intel.get("rosAvailabilityRatio", 1.0))
        st = str(intel.get("status") or p.get("injury") or "Active")
        eff_ppg = round(float(p["thesisPpg"]) * (0.0 if avail <= 0.05 else avail), 1)
        rd = p.get("relativeDominance") or {}
        vorp = float(rd.get("weeklyVorpAvg") or 0.0)
        sd = float(p.get("weeklySd") or 6.0)
        # Floor weight matters extra in dual-win League Median formats
        floor_pen = (0.14 * sd) if is_median else (0.04 * sd)
        rank_score = -999.0 if avail <= 0.05 else (eff_ppg + 0.16 * vorp - floor_pen)
        scored.append((rank_score, p, eff_ppg, vorp, st))

    scored.sort(key=lambda x: -x[0])
    winner = scored[0]
    runner = scored[1]
    w_p, r_p = winner[1], runner[1]
    ppg_gap = round(winner[2] - runner[2], 1)
    vorp_gap = round(winner[3] - runner[3], 1)

    lines = []
    for _, p, eppg, vorp, st in scored:
        rd = p.get("relativeDominance") or {}
        st_tag = f" · {st}" if st and st != "Active" else ""
        lines.append(
            f"{p['name']} ({p['pos']}): {eppg:.1f} ± {p['weeklySd']:.1f} PPG · "
            f"{vorp:+.1f} VORP/wk ({rd.get('positiveVorpRate', 0):.0f}% starter wks{st_tag})"
        )

    med_txt = " League Median dual-win scoring puts extra weight on avoiding bottom-half floor duds." if is_median else ""
    replies = [
        {
            "staff": "Octo 🐙 · Quant",
            "tone": "octo",
            "urgent": False,
            "body": "Start/Sit live numbers — " + " | ".join(lines) + ".",
        },
        {
            "staff": "Dr. Dolphin 🐬 · Medical",
            "tone": "dolphin",
            "urgent": any(s[4] not in ("", "Active") for s in scored),
            "body": (
                f"Availability & volatility check: {w_p['name']} ({winner[4]}, ±{w_p['weeklySd']:.1f} σ) vs "
                f"{r_p['name']} ({runner[4]}, ±{r_p['weeklySd']:.1f} σ).{med_txt}"
            ),
        },
        {
            "staff": "Razzle 🐯 · Chief of Staff",
            "tone": "razzle",
            "urgent": False,
            "body": (
                f"Start {w_p['name']} over {r_p['name']}. "
                f"{w_p['name']} carries a {ppg_gap:+.1f} effective PPG edge and {vorp_gap:+.1f} Weekly VORP advantage"
                + (f" ({runner[4]} flag on {r_p['name']})." if runner[4] not in ("", "Active") else ".")
            ),
        },
    ]
    return replies


def _answer_why_valuation(p: dict[str, Any]) -> list[dict[str, Any]]:
    """Explain exact valuation math directly from val['mathBreakdown'], relativeDominance, and valuationBridge."""
    mb = p.get("mathBreakdown") or {}
    ps = mb.get("ppgSteps") or {}
    dm = mb.get("dcfModel") or {}
    rd = p.get("relativeDominance") or {}
    br = p.get("valuationBridge") or {}
    pl = p.get("pillars") or {}

    s26 = ps.get("season26") or {}
    s25 = ps.get("season25") or {}
    s24 = ps.get("season24") or {}
    wt_parts = []
    if s26.get("ppg") is not None and s26.get("weight"):
        wt_parts.append(f"2026 {s26['ppg']:.1f} PPG ({s26['weight']*100:.0f}% wt)")
    if s25.get("ppg") is not None and s25.get("weight"):
        wt_parts.append(f"2025 {s25['ppg']:.1f} ({s25['weight']*100:.0f}%)")
    if s24.get("ppg") is not None and s24.get("weight"):
        wt_parts.append(f"2024 {s24['ppg']:.1f} ({s24['weight']*100:.0f}%)")
    recipe = " + ".join(wt_parts) if wt_parts else f"Draft-capital fallback ({ps.get('basePpg', p['thesisPpg']):.1f} PPG)"
    adj_txt = f" ({ps['adjSummary']})" if ps.get("adjSummary") else ""

    mode_str = (
        f"{dm.get('horizonYears', 5)}y Dynasty DCF @ {int(round(float(dm.get('discountRate', 0.15))*100))}% discount"
        if dm.get("effectiveDynasty", True)
        else f"Redraft ROS ({dm.get('rosExpectedGames', 4.0):.1f}/{dm.get('rosGamesTotal', 4)} expected games)"
    )
    opt_txt = f" + {dm['optionVal']:.0f} youth draft option" if float(dm.get("optionVal") or 0) > 0 else ""

    return [
        {
            "staff": "Octo 🐙 · Quant",
            "tone": "octo",
            "urgent": False,
            "body": (
                f"Why {p['name']} is priced at {p['intrinsicValue']:,} DCF ({p['pos']}{p.get('intrinsicPosRank', '?')} · "
                f"{mode_str}): PPG recipe blends {recipe} → {ps.get('finalPpg', p['thesisPpg']):.1f} DCF PPG{adj_txt} "
                f"above {dm.get('replacementPpg', 0):.1f} empirical {p['pos']}{dm.get('starterCutoff', '')} replacement = "
                f"{dm.get('pvTotal', 0):.1f} PV(PAR){opt_txt}. "
                f"Valuation Bridge: {br.get('healthyBase', 0):,} base {br.get('gutDelta', 0):+,} gut "
                f"{br.get('availabilityDelta', 0):+,} avail {br.get('newsDelta', 0):+,} news = {br.get('finalIntrinsic', p['intrinsicValue']):,}."
            ),
        },
        {
            "staff": "Hawkeye 🎯 · Scout",
            "tone": "hawk",
            "urgent": False,
            "body": (
                f"Relative Dominance: {rd.get('badgeText') or 'No 2026 weeks logged'} "
                f"(avg weekly z {rd.get('avgWeeklyZ', 0.0):+.2f}). "
                f"Market sits at {(pl.get('precedent') or {}).get('mid') or 'unpriced'} "
                f"({p.get('mispricingPct') or 0:+.1f}% edge)."
            ),
        },
    ]


def _answer_weekly_audit(league_intel: dict[str, Any]) -> list[dict[str, Any]]:
    """Surface This Week's Matchup & Start/Sit Audit directly inside War Room."""
    wa = league_intel.get("weeklyAudit")
    if not wa:
        return []
    live_tag = f"Live banked {wa['myActualPts']:.1f} vs {wa['oppActualPts']:.1f}; " if wa.get("isLive") else ""
    med_bit = f" · Median-beat {wa['medianBeatPct']:.1f}% (med {wa.get('leagueMedianProj', 0):.1f})" if wa.get("leagueAverageMatch") else ""
    replies: list[dict[str, Any]] = [
        {
            "staff": "Razzle 🐯 · Chief of Staff",
            "tone": "razzle",
            "urgent": bool(wa.get("swaps")),
            "body": (
                f"Week {wa['week']} Matchup vs {wa['opponentLabel']}: {live_tag}"
                f"Active lineup projects {wa['myEffectiveProj']:.1f} vs {wa['oppProj']:.1f} "
                f"(Win prob {wa['winProbPct']:.1f}%{med_bit}). "
                f"Optimal lineup sits at {wa['myOptimalProj']:.1f} ({wa['pointsLeftOnBench']:.1f} PPG on bench)."
            ),
        }
    ]
    if wa.get("swaps"):
        swap_lines = " · ".join(
            f"Start {s['benchName']} ({s['benchPpg']:.1f}) over {s['starterName']} ({s['starterPpg']:.1f}, +{s['gainPpg']:.1f} PPG)"
            for s in wa["swaps"][:4]
        )
        replies.append(
            {
                "staff": "Hawkeye 🎯 · Scout",
                "tone": "hawk",
                "urgent": True,
                "body": f"Recommended Start/Sit upgrades: {swap_lines}.",
            }
        )
    else:
        replies.append(
            {
                "staff": "Hawkeye 🎯 · Scout",
                "tone": "hawk",
                "urgent": False,
                "body": "No bench upgrades found — your current Sleeper starters already match Razzle's Optimal Lineup.",
            }
        )
    return replies


def answer_war_room(
    question: str,
    *,
    val_universe: dict[str, Any],
    league_intel: dict[str, Any] | None,
    thesis_summary: list[str],
) -> list[dict[str, Any]]:
    """Route question to relevant specialists + Razzle Chief of Staff.

    Returns a list of staff reply bubbles. Uses RAZZLE_MODEL_KEY if set, otherwise
    runs the deterministic grounded front-office engine so War Room is always live.
    """
    q_low = question.lower()
    mentioned = _find_mentioned_players(question, val_universe)

    # Build grounded evidence packet
    evidence_lines = [
        f"Mode: {val_universe.get('mode', 'dynasty')} | Thesis: {' ; '.join(thesis_summary)}",
    ]
    if league_intel and league_intel.get("mine"):
        my = league_intel["mine"]
        sc_info = league_intel["scoring"]
        rec_full = my["record"]
        if sc_info.league_average_match and my.get("h2hRecord") and my.get("medianRecord"):
            rec_full += f" [{my['h2hRecord']} H2H, {my['medianRecord']} Median]"
        evidence_lines.append(
            f"League: {league_intel['leagueName']} ({sc_info.format_badge}) | "
            f"User team: {my['label']} ({rec_full}, ExpW {my['expWins']}, Title {my['titlePct']}%, Playoff {my['playoffPct']}%, "
            f"Intrinsic {my['intrinsicValue']:,}, Market {my['marketValue']:,}, Proj {my['weeklyMu']}±{my['weeklySd']} PPG)"
        )
        evidence_lines.append(
            "Top roster assets: "
            + ", ".join(f"{a['name']} (DCF {a['intrinsic']:,}, Mkt {a.get('market') or 0:,}, Inj:{a.get('injury') or 'OK'})" for a in my["assets"][:8])
        )
        if league_intel.get("tradeTargets"):
            evidence_lines.append(
                "Top league mispriced targets: "
                + "; ".join(
                    f"{t['player']} on {t['owner']} (Pressure {t['ownerPressure']}, DCF {t['intrinsic']:,} vs Mkt {t['market']:,})"
                    for t in league_intel["tradeTargets"][:4]
                )
            )
        desp = sorted([t for t in league_intel["teams"] if not t["isMine"]], key=lambda x: -x["pressure"])[:3]
        evidence_lines.append(
            "Highest-pressure rival managers: "
            + "; ".join(f"{t['label']} ({t['record']}, {t['archetype']}, pressure {t['pressure']}/100, title {t['titlePct']}%)" for t in desp)
        )
    if mentioned:
        for p in mentioned:
            pl = p["pillars"]
            evidence_lines.append(
                f"Player {p['name']} ({p['pos']} {p['team']}, Age {p['age']}): "
                f"DCF {pl['income']['mid']:,}, Comps {pl['comps']['mid']}, Precedent Mkt {pl['precedent']['mid']}, "
                f"Cost {pl['cost']['mid']:,}, Edge {p.get('mispricingPct')}%, Proj {p['thesisPpg']}±{p['weeklySd']} PPG, "
                f"Radar {p['radar']}"
            )
    evidence_text = "\n".join(evidence_lines)

    # Optional external model path if RAZZLE_MODEL_KEY is explicitly configured
    key = (os.environ.get("RAZZLE_MODEL_KEY") or "").strip()
    if key:
        url = (os.environ.get("RAZZLE_MODEL_URL") or MODEL_URL_DEFAULT).strip()
        model = (os.environ.get("RAZZLE_MODEL_NAME") or MODEL_NAME_DEFAULT).strip()
        payload = json.dumps(
            {
                "model": model,
                "temperature": 0.35,
                "messages": [
                    {"role": "system", "content": STAFF_SYSTEM_PROMPT},
                    {"role": "user", "content": evidence_text + "\n\nGM Question:\n" + question},
                ],
            }
        ).encode("utf-8")
        try:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            content = str(body["choices"][0]["message"]["content"] or "").strip()
            if content:
                return [{"staff": "Razzle 🐯 · Chief of Staff", "tone": "razzle", "urgent": False, "body": content[:3500]}]
        except Exception:
            pass  # fall back cleanly to deterministic desk synthesis

    # Deterministic 6-staff live-math routing & cross-triggers (zero API keys required!)
    replies: list[dict[str, Any]] = []
    ask_injury = any(k in q_low for k in ("injur", "health", "hurt", "out", "ir", "questionable", "risk", "medical"))
    ask_trade = any(k in q_low for k in ("trade", "target", "buy", "sell", "offer", "desperate", "pressure", "pick", "deal", "manager", "give", "send", "⇄"))
    ask_start_sit = any(k in q_low for k in ("start", "sit", "bench", "flex", "play ", "who should i start"))
    ask_why_math = any(k in q_low for k in ("why", "how ", "math", "formula", "worth", "valued", "explain", "breakdown", "vorp", "low", "high"))
    ask_matchup = any(k in q_low for k in ("matchup", "this week", "lineup", "opponent", "start/sit", "start-sit", "audit my lineup"))
    ask_audit = any(k in q_low for k in ("audit", "portfolio", "roster", "odds", "title", "championship", "standings", "team"))
    ask_history = any(k in q_low for k in ("history", "career", "age", "draft", "comp", "past", "precedent"))

    # Case 0A: Explicit multi-asset trade question ("Trade A + 2027 1st for B")
    if ask_trade or " for " in f" {q_low} " or "⇄" in question:
        parsed_sides = _parse_trade_sides(question, val_universe)
        if parsed_sides:
            return _answer_live_trade(parsed_sides[0], parsed_sides[1], val_universe, league_intel)

    # Case 0B: Explicit Start/Sit question with 2+ players ("Start Bijan or Etienne?")
    if ask_start_sit and len(mentioned) >= 2:
        return _answer_start_sit(mentioned, league_intel)

    # Case 0C: Weekly Matchup & Start/Sit Audit question for connected league
    if ask_matchup and not mentioned and league_intel and league_intel.get("weeklyAudit"):
        return _answer_weekly_audit(league_intel)

    # Case 1: Specific player(s) mentioned (e.g., "Compare Bijan vs Gibbs", "Why is Justin Jefferson valued at X?")
    if mentioned:
        if len(mentioned) == 1 and ask_why_math:
            return _answer_why_valuation(mentioned[0])
        if len(mentioned) >= 2:
            a, b = mentioned[0], mentioned[1]
            diff = a["intrinsicValue"] - b["intrinsicValue"]
            mkt_diff = (a.get("marketValue") or 0) - (b.get("marketValue") or 0)
            rd_a = a.get("relativeDominance") or {}
            rd_b = b.get("relativeDominance") or {}
            replies.append(
                {
                    "staff": "Octo 🐙 · Quant",
                    "tone": "octo",
                    "urgent": False,
                    "body": (
                        f"{a['name']} ({a['intrinsicValue']:,} DCF · {a.get('marketValue') or 0:,} Mkt · {a['thesisPpg']:.1f} PPG · {rd_a.get('weeklyVorpAvg', 0):+.1f} VORP/wk) "
                        f"vs {b['name']} ({b['intrinsicValue']:,} DCF · {b.get('marketValue') or 0:,} Mkt · {b['thesisPpg']:.1f} PPG · {rd_b.get('weeklyVorpAvg', 0):+.1f} VORP/wk). "
                        f"Your DCF spread is {diff:+,}; precedent market spread is {mkt_diff:+,}."
                    ),
                }
            )
            replies.append(
                {
                    "staff": "Hawkeye 🎯 · Scout",
                    "tone": "hawk",
                    "urgent": False,
                    "body": (
                        f"Profile split — {a['name']}: P{a['radar']['volume']} vol / P{a['radar']['efficiency']} eff / P{a['radar']['ageRunway']} age runway; "
                        f"{b['name']}: P{b['radar']['volume']} vol / P{b['radar']['efficiency']} eff / P{b['radar']['ageRunway']} age runway."
                    ),
                }
            )
            lead = a if diff >= 0 else b
            replies.append(
                {
                    "staff": "Razzle 🐯 · Chief of Staff",
                    "tone": "razzle",
                    "urgent": False,
                    "body": f"Expected-value edge points to {lead['name']} by {abs(diff):,} under your active thesis. Pull them up side-by-side in Compare for the full spider + Football Field card.",
                }
            )
            return replies
        else:
            p = mentioned[0]
            pl = p["pillars"]
            rd = p.get("relativeDominance") or {}
            vorp_bit = f" · {rd['badgeText']}" if rd.get("badgeText") else ""
            replies.append(
                {
                    "staff": "Octo 🐙 · Quant",
                    "tone": "octo",
                    "urgent": False,
                    "body": (
                        f"{p['name']} ({p['pos']} {p['team']}, Age {p['age']}) Football Field: "
                        f"Income DCF {pl['income']['mid']:,} · Peer Comps {pl['comps']['mid'] or '—'} · "
                        f"Precedent Trades {pl['precedent']['mid'] or '—'} · Cost {pl['cost']['mid']:,} "
                        f"({p.get('mispricingPct') or 0:+.1f}% vs market)."
                    ),
                }
            )
            replies.append(
                {
                    "staff": "Hawkeye 🎯 · Scout",
                    "tone": "hawk",
                    "urgent": False,
                    "body": (
                        f"Accounting profile: {p['thesisPpg']:.1f} ± {p['weeklySd']:.1f} PPG{vorp_bit}, "
                        f"P{p['radar']['volume']} opportunity, P{p['radar']['efficiency']} efficiency, "
                        f"Empirical Leverage {p['leverage']['score']} ({p['leverage']['tier']})."
                    ),
                }
            )
            if ask_injury:
                br = p.get("valuationBridge") or {}
                replies.append(
                    {
                        "staff": "Dr. Dolphin 🐬 · Medical",
                        "tone": "dolphin",
                        "urgent": br.get("status", "Active") != "Active",
                        "body": f"Status: {br.get('returnLabel', 'Active · 4/4 ROS games')}. Consistency sits at P{p['radar']['consistency']} with ±{p['weeklySd']:.1f} weekly volatility.",
                    }
                )
            return replies

    # Case 2: League-wide queries
    if league_intel and league_intel.get("mine"):
        my = league_intel["mine"]
        if ask_injury:
            injured = [a for a in my["assets"] if a.get("injury")]
            if injured:
                replies.append(
                    {
                        "staff": "Dr. Dolphin 🐬 · Medical",
                        "tone": "dolphin",
                        "urgent": True,
                        "body": "Active flags on your roster: " + ", ".join(f"{a['name']} ({a['injury']}, {a['pos']})" for a in injured) + ".",
                    }
                )
                replies.append(
                    {
                        "staff": "Hawkeye 🎯 · Scout",
                        "tone": "hawk",
                        "urgent": False,
                        "body": f"Cross-check triggered: your next healthy starters hold the lineup at {my['weeklyMu']:.1f} ± {my['weeklySd']:.1f} PPG.",
                    }
                )
            else:
                replies.append(
                    {
                        "staff": "Dr. Dolphin 🐬 · Medical",
                        "tone": "dolphin",
                        "urgent": False,
                        "body": f"No active Sleeper injury designations on {my['label']}. Full starting lineup is intact at {my['weeklyMu']:.1f} PPG.",
                    }
                )

        if ask_trade or (not ask_injury and not ask_audit and not ask_history):
            desp = sorted([t for t in league_intel["teams"] if not t["isMine"]], key=lambda x: -x["pressure"])[:3]
            replies.append(
                {
                    "staff": "Bones 🦴 · Diplomat",
                    "tone": "bones",
                    "urgent": False,
                    "body": (
                        "Highest trade pressure in your league: "
                        + " · ".join(f"{t['label']} ({t['archetype']}, {t['pressure']}/100, {t['record']})" for t in desp)
                        + "."
                    ),
                }
            )
            if league_intel.get("tradeTargets"):
                top_t = league_intel["tradeTargets"][:3]
                replies.append(
                    {
                        "staff": "Octo 🐙 · Quant",
                        "tone": "octo",
                        "urgent": False,
                        "body": (
                            "Top Football Field discounts sitting on rival rosters under your thesis: "
                            + " · ".join(f"{t['player']} on {t['owner']} ({t['edgePct']:+.1f}%, DCF {t['intrinsic']:,} vs Mkt {t['market']:,})" for t in top_t)
                            + "."
                        ),
                    }
                )

        if ask_audit:
            top_a = my["assets"][:4]
            replies.append(
                {
                    "staff": "Octo 🐙 · Quant",
                    "tone": "octo",
                    "urgent": False,
                    "body": (
                        f"Portfolio audit for {my['label']}: Intrinsic {my['intrinsicValue']:,} vs Market {my['marketValue']:,} "
                        f"(Net Edge {my['netEdge']:+,}, Picks {my['picksValue']:,}). "
                        f"Monte Carlo title odds: {my['titlePct']:.1f}% (Playoffs {my['playoffPct']:.1f}%). "
                        f"Core holdings: " + ", ".join(f"{a['name']} ({a['intrinsic']:,})" for a in top_a) + "."
                    ),
                }
            )

        if ask_history:
            pts = league_intel.get("precedentTrades") or []
            if pts:
                replies.append(
                    {
                        "staff": "Atlas 📚 · Historian",
                        "tone": "atlas",
                        "urgent": False,
                        "body": f"Logged {len(pts)} completed in-league precedent trades this season. Most recent (W{pts[0]['week']}): {pts[0]['summary']} ({pts[0]['deltaLabel']}).",
                    }
                )
            else:
                replies.append(
                    {
                        "staff": "Atlas 📚 · Historian",
                        "tone": "atlas",
                        "urgent": False,
                        "body": f"No completed in-league trades recorded yet this season in {league_intel['leagueName']}. Avg roster age on your squad is {my['avgAge']:.1f} yrs.",
                    }
                )

        if not replies:
            replies.append(
                {
                    "staff": "Razzle 🐯 · Chief of Staff",
                    "tone": "razzle",
                    "urgent": False,
                    "body": f"{my['label']} sits at {my['titlePct']:.1f}% title odds and {my['intrinsicValue']:,} intrinsic equity. Name any two players to compare them or open the Trade Sandbox to stress-test a package.",
                }
            )
        return replies

    # Fallback when no league is connected and no player name matched
    top_under = sorted(
        (v for v in (val_universe.get("players") or {}).values() if v.get("mispricingPct") is not None and (v.get("marketValue") or 0) >= 3500),
        key=lambda x: -(x.get("mispricing") or 0),
    )[:4]
    replies.append(
        {
            "staff": "Octo 🐙 · Quant",
            "tone": "octo",
            "urgent": False,
            "body": (
                "Top intrinsic discounts on the open board under your active thesis: "
                + " · ".join(f"{p['name']} ({p['pos']}, DCF {p['intrinsicValue']:,} vs Mkt {p['marketValue']:,}, {p['mispricingPct']:+.1f}%)" for p in top_under)
                + ". Name any player (e.g. 'Bijan vs Gibbs') or connect a Sleeper league on Home for league-specific intel."
            ),
        }
    )
    return replies
