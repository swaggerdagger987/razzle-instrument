"""Six-staff film-room intelligence engine (Razzle, Octo, Hawkeye, Dr. Dolphin, Bones, Atlas).

Strict Voice Law (design/VOICE.md): zero "AI", "LLM", or "chatbot" phrasing in user-facing copy.
Works 100% live out of the box via deterministic evidence-packet synthesis, and seamlessly
upgrades to model-backed prose when RAZZLE_MODEL_KEY is set.
"""

from __future__ import annotations

import json
import os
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

    # 2. Hawkeye — Scout / Usage & Efficiency
    notes.append(
        {
            **STAFF_ROSTER["hawkeye"],
            "staff": "Hawkeye",
            "body": (
                f"P{radar.get('volume', 50)} {pos} opportunity, P{radar.get('efficiency', 50)} efficiency, "
                f"and {lev.get('teamSharePct', 0):.1f}% of {val.get('team') or 'team'} skill scoring "
                f"(Empirical Leverage {lev.get('score', 50)} · {lev.get('tier', 'Core')})."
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


def _find_mentioned_players(question: str, val_universe: dict[str, Any]) -> list[dict[str, Any]]:
    q = question.lower()
    hits = []
    for v in (val_universe.get("players") or {}).values():
        nm = (v.get("name") or "").lower()
        if not nm or len(nm) < 4:
            continue
        last = nm.split()[-1]
        if nm in q or (len(last) >= 5 and f" {last}" in f" {q} "):
            hits.append(v)
    hits.sort(key=lambda x: -x["intrinsicValue"])
    return hits[:4]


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

    # Deterministic 6-staff routing & cross-triggers (zero API keys required!)
    replies: list[dict[str, Any]] = []
    ask_injury = any(k in q_low for k in ("injur", "health", "hurt", "out", "ir", "questionable", "risk", "medical"))
    ask_trade = any(k in q_low for k in ("trade", "target", "buy", "sell", "offer", "desperate", "pressure", "pick", "deal", "manager"))
    ask_audit = any(k in q_low for k in ("audit", "portfolio", "roster", "odds", "title", "championship", "standings", "team"))
    ask_history = any(k in q_low for k in ("history", "career", "age", "draft", "comp", "past", "precedent"))

    # Case 1: Specific player(s) mentioned (e.g., "Compare Bijan vs Gibbs" or "Value Ja'Marr Chase")
    if mentioned:
        if len(mentioned) >= 2:
            a, b = mentioned[0], mentioned[1]
            diff = a["intrinsicValue"] - b["intrinsicValue"]
            mkt_diff = (a.get("marketValue") or 0) - (b.get("marketValue") or 0)
            replies.append(
                {
                    "staff": "Octo 🐙 · Quant",
                    "tone": "octo",
                    "urgent": False,
                    "body": (
                        f"{a['name']} ({a['intrinsicValue']:,} DCF · {a.get('marketValue') or 0:,} Mkt · {a['thesisPpg']:.1f} PPG) "
                        f"vs {b['name']} ({b['intrinsicValue']:,} DCF · {b.get('marketValue') or 0:,} Mkt · {b['thesisPpg']:.1f} PPG). "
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
                    "body": f"Expected-value edge points to {lead['name']} by {abs(diff):,} under your active thesis. Pull them up side-by-side in the Comparison Lab for the full spider + Football Field card.",
                }
            )
            return replies
        else:
            p = mentioned[0]
            pl = p["pillars"]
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
                        f"Accounting profile: {p['thesisPpg']:.1f} ± {p['weeklySd']:.1f} PPG, "
                        f"P{p['radar']['volume']} opportunity, P{p['radar']['efficiency']} efficiency, "
                        f"Empirical Leverage {p['leverage']['score']} ({p['leverage']['tier']})."
                    ),
                }
            )
            if ask_injury:
                replies.append(
                    {
                        "staff": "Dr. Dolphin 🐬 · Medical",
                        "tone": "dolphin",
                        "urgent": False,
                        "body": f"Consistency sits at P{p['radar']['consistency']} with ±{p['weeklySd']:.1f} weekly volatility. Check the tear sheet for live Sleeper wire updates.",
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
