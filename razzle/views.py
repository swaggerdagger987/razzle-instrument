"""HTML view renderers for Thesis Desk, Sleeper Portfolio Desk, Trade Sandbox, and Live War Room."""

from __future__ import annotations

import urllib.parse
from typing import Any, Callable

from razzle.staff import STAFF_ROSTER
from razzle.thesis import NFL_TEAMS, THESIS_PRESETS, UserThesis, plain_sigma_label


def _fmt_i(v) -> str:
    if v is None:
        return "—"
    return f"{int(round(float(v))):,}"


def render_thesis_desk(thesis: UserThesis, escape: Callable[[Any], str], *, return_to: str = "/home") -> str:
    """Open Valuation Formula & Plain-Language Thesis Controls (persisted across every page)."""
    presets_html = "".join(
        f'<button type="submit" name="preset" value="{escape(k)}" class="preset-chip{" on" if thesis.name == p.name else ""}">'
        f"{escape(p.name)}</button>"
        for k, p in THESIS_PRESETS.items()
    )

    active_team_chips = ""
    if thesis.team_theses:
        chips = []
        for tm, kn in sorted(thesis.team_theses.items()):
            bits = []
            if kn.get("off_z"):
                bits.append(f"Off {plain_sigma_label(kn['off_z'])} ({kn['off_z']:+.1f}σ)")
            if kn.get("pass_z"):
                bits.append(f"Pass {kn['pass_z']:+.1f}σ")
            if kn.get("def_z"):
                bits.append(f"Def {kn['def_z']:+.1f}σ")
            chips.append(
                f'<span class="active-chip"><strong>{escape(tm)}</strong>: {escape(", ".join(bits))} '
                f'<button type="submit" name="remove_team" value="{escape(tm)}" class="chip-x" title="Remove">×</button></span>'
            )
        active_team_chips = '<div class="active-chips">' + "".join(chips) + "</div>"

    active_player_chips = ""
    if thesis.player_nudges:
        pchips = []
        for gid, nd in thesis.player_nudges.items():
            pchips.append(
                f'<span class="active-chip"><strong>{escape(nd.get("name") or gid)}</strong> '
                f'{float(nd.get("boost_pct") or 0):+.0f}% '
                f'<button type="submit" name="remove_player" value="{escape(gid)}" class="chip-x" title="Remove">×</button></span>'
            )
        active_player_chips = '<div class="active-chips">' + "".join(pchips) + "</div>"

    team_opts = '<option value="">— Add team thesis —</option>' + "".join(
        f'<option value="{tm}">{tm}</option>' for tm in NFL_TEAMS
    )
    sigma_opts = "".join(
        f'<option value="{z:+.1f}"{" selected" if abs(z) < 0.01 else ""}>{plain_sigma_label(z)} ({z:+.1f}σ)</option>'
        for z in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0)
    )

    def weight_slider(name: str, label: str, val: int) -> str:
        return (
            f'<label class="slider-row"><span>{escape(label)}</span>'
            f'<input type="range" name="{name}" min="0" max="200" step="10" value="{val}" '
            f'oninput="this.nextElementSibling.textContent=this.value==0?\'OFF\':this.value+\'%\'">'
            f'<strong class="slider-val">{"OFF" if val == 0 else f"{val}%"}</strong></label>'
        )

    disc_pct = int(round(thesis.discount_rate * 100))
    return f"""
<section id="thesis-desk" class="card thesis-desk stripe-orange">
  <div class="desk-head">
    <div>
      <p class="kicker">Open Valuation Instrument · Quantify Your Gut</p>
      <p class="sheet-note">Every change persists across Home, Screener, Player Tear Sheets, Lab, and Trade Sandbox.</p>
    </div>
    <span class="badge-mode">{escape(thesis.mode.upper())} · {escape("SF" if thesis.superflex else "1QB")}</span>
  </div>

  <form method="post" action="/engine/thesis" class="thesis-form">
    <input type="hidden" name="return_to" value="{escape(return_to)}">
    <div class="preset-row">{presets_html}</div>

    <div class="thesis-columns">
      <div class="thesis-col">
        <p class="group-label">Income Approach (DCF)</p>
        <label class="slider-row"><span>Mode</span>
          <select name="mode">
            <option value="dynasty"{" selected" if thesis.mode == "dynasty" else ""}>Dynasty (Multi-Year DCF)</option>
            <option value="redraft"{" selected" if thesis.mode == "redraft" else ""}>Redraft (In-Season)</option>
          </select>
        </label>
        <label class="slider-row"><span>Horizon</span>
          <input type="range" name="horizon_years" min="1" max="8" step="1" value="{thesis.horizon_years}"
            oninput="this.nextElementSibling.textContent=this.value+' yr'">
          <strong class="slider-val">{thesis.horizon_years} yr</strong>
        </label>
        <label class="slider-row"><span>Discount Rate</span>
          <input type="range" name="discount_pct" min="5" max="35" step="1" value="{disc_pct}"
            oninput="this.nextElementSibling.textContent=this.value+'%'">
          <strong class="slider-val">{disc_pct}%</strong>
        </label>
        <label class="slider-row"><span>Age Curve Harshness</span>
          <input type="range" name="age_decay_scale" min="0.5" max="1.8" step="0.1" value="{thesis.age_decay_scale:.1f}"
            oninput="this.nextElementSibling.textContent=Number(this.value).toFixed(1)+'×'">
          <strong class="slider-val">{thesis.age_decay_scale:.1f}×</strong>
        </label>
      </div>

      <div class="thesis-col">
        <p class="group-label">Open Factor Weights (Set to 0% to Remove)</p>
        {weight_slider("w_production", "Production (PPG)", thesis.w_production)}
        {weight_slider("w_volume", "Opportunity / Volume", thesis.w_volume)}
        {weight_slider("w_efficiency", "Efficiency", thesis.w_efficiency)}
        {weight_slider("w_age", "Age Runway", thesis.w_age)}
        {weight_slider("w_draft_capital", "Draft Capital", thesis.w_draft_capital)}
        {weight_slider("w_consistency", "Floor / Consistency", thesis.w_consistency)}
      </div>

      <div class="thesis-col">
        <p class="group-label">Team Thesis Sliders (Plain Language · σ Under the Hood)</p>
        {active_team_chips}
        {active_player_chips}
        <label class="slider-row"><span>Team</span><select name="team">{team_opts}</select></label>
        <label class="slider-row"><span>Offense Outlook</span><select name="off_z">{sigma_opts}</select></label>
        <label class="slider-row"><span>Pass Lean</span><select name="pass_z">{sigma_opts}</select></label>
        <div class="row" style="margin-top:12px;">
          <button type="submit" class="primary">Apply Thesis Across Razzle</button>
          <button type="submit" name="reset" value="1" class="btn-export">Reset Baseline</button>
        </div>
      </div>
    </div>
  </form>
</section>
"""


def render_portfolio_desk(
    league_intel: dict[str, Any],
    escape: Callable[[Any], str],
) -> str:
    """Render Real-League Monte Carlo Hero, Roster Flags, 12-Team Portfolio & Bureau Table, Targets, and Precedent Trades."""
    sc = league_intel["scoring"]
    my = league_intel.get("mine")
    teams = league_intel.get("teams") or []
    flags = league_intel.get("flags") or []
    targets = league_intel.get("tradeTargets") or []
    trades = league_intel.get("precedentTrades") or []

    hero_html = ""
    if my:
        edge_cls = "edge-pos" if my["netEdge"] >= 0 else "edge-neg"
        flag_cards = "".join(
            f'<a class="flag-card {escape(f["kind"])}" href="/player?gsis={urllib.parse.quote(f["gsisId"])}">'
            f'<span class="flag-tag">{escape(f["tag"])}</span>'
            f'<strong>{escape(f["player"])}</strong>'
            f'<span class="flag-detail">{escape(f["detail"])}</span></a>'
            for f in flags
        )
        hero_html = f"""
<section class="home-hero card stripe-green">
  <div class="hero-top">
    <div>
      <p class="kicker">{escape(league_intel['leagueName'])} · {escape(sc.format_badge)}</p>
      <p class="hero-number">{my['titlePct']:.1f}<span class="hero-unit">%</span></p>
      <p class="hero-note">Simulated championship odds for <strong>{escape(my['label'])}</strong> ({escape(my['record'])}) ·
        Playoff odds <strong>{my['playoffPct']:.1f}%</strong> · Optimal lineup <strong>{my['weeklyMu']:.1f} ± {my['weeklySd']:.1f}</strong> PPG ({league_intel['draws']:,} Monte Carlo trials).</p>
    </div>
    <div class="portfolio-kpis">
      <div class="kpi-box"><span class="label">Intrinsic Portfolio</span><span class="value">{_fmt_i(my['intrinsicValue'])}</span></div>
      <div class="kpi-box"><span class="label">Market Value</span><span class="value">{_fmt_i(my['marketValue'])}</span></div>
      <div class="kpi-box"><span class="label">Net Mispricing</span><span class="value {edge_cls}">{my['netEdge']:+,}</span></div>
      <div class="kpi-box"><span class="label">Draft Picks (27–28)</span><span class="value">{_fmt_i(my['picksValue'])}</span></div>
    </div>
  </div>
  {f'<div class="flag-strip">{flag_cards}</div>' if flag_cards else ''}
</section>
"""

    # 12-Team Portfolio & Bureau Power Table
    rows = []
    for idx, t in enumerate(teams, start=1):
        mine_cls = " mine" if t["isMine"] else ""
        p_cls = "press-hi" if t["pressure"] >= 70 else ("press-mid" if t["pressure"] >= 45 else "press-lo")
        rows.append(
            f'<tr class="{mine_cls.strip()}">'
            f'<td class="rank">{idx}</td>'
            f'<td class="team"><strong>{escape(t["label"])}</strong> <span class="arch-tag">{escape(t["archetype"])}</span></td>'
            f'<td class="num">{escape(t["record"])}</td>'
            f'<td class="num"><strong>{t["titlePct"]:.1f}%</strong></td>'
            f'<td class="num">{t["playoffPct"]:.1f}%</td>'
            f'<td class="num">{t["weeklyMu"]:.1f}</td>'
            f'<td class="num"><strong>{_fmt_i(t["intrinsicValue"])}</strong></td>'
            f'<td class="num">{_fmt_i(t["marketValue"])}</td>'
            f'<td class="num">{t["avgAge"]:.1f}</td>'
            f'<td class="num"><span class="press-pill {p_cls}">{t["pressure"]} · {escape(t["pressureTier"])}</span></td>'
            "</tr>"
        )
    standings_html = f"""
<section class="standings-board card">
  <p class="kicker">League Portfolio Ledger, Monte Carlo Odds &amp; Manager Pressure Map</p>
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr>
        <th class="rank">#</th><th>Manager &amp; Archetype</th><th class="num">Rec</th>
        <th class="num">Title %</th><th class="num">Playoff %</th><th class="num">Proj PPG</th>
        <th class="num">Intrinsic Eq</th><th class="num">Market Eq</th><th class="num">Avg Age</th>
        <th class="num">Trade Pressure</th>
      </tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </div>
</section>
"""

    # Top League Trade Targets (under YOUR thesis!)
    targets_html = ""
    if targets:
        t_rows = "".join(
            f'<tr>'
            f'<td><span class="pos {escape(t["pos"])}">{escape(t["pos"])}</span> '
            f'<a href="/player?gsis={urllib.parse.quote(t["gsisId"])}"><strong>{escape(t["player"])}</strong></a></td>'
            f'<td>{escape(t["owner"])} <span class="arch-tag">{escape(t["ownerArchetype"])} · P{t["ownerPressure"]}</span></td>'
            f'<td class="num"><strong>{_fmt_i(t["intrinsic"])}</strong></td>'
            f'<td class="num">{_fmt_i(t["market"])}</td>'
            f'<td class="num"><span class="edge-pill edge-pos">{t["edgePct"]:+.1f}%</span></td>'
            f'<td class="num"><a class="btn-export" href="/trade?b1={urllib.parse.quote(t["gsisId"])}&team_b={t["ownerRid"]}">Simulate →</a></td>'
            "</tr>"
            for t in targets
        )
        targets_html = f"""
<section class="card">
  <p class="kicker">Mispriced Targets in Your League (Voting Machine vs Your DCF)</p>
  <table class="standings">
    <thead><tr><th>Player</th><th>Owner &amp; Pressure</th><th class="num">Your DCF</th><th class="num">Market</th><th class="num">Edge</th><th></th></tr></thead>
    <tbody>{t_rows}</tbody>
  </table>
</section>
"""

    # In-League Precedent Transactions Ledger
    trades_html = ""
    if trades:
        tr_items = "".join(
            f'<li><strong>W{tr["week"]}</strong> · {escape(tr["summary"])} '
            f'<span class="meta">({escape(tr["deltaLabel"])})</span></li>'
            for tr in trades[:10]
        )
        trades_html = f"""
<section class="card">
  <p class="kicker">In-League Precedent Transactions ({len(trades)} Completed Trades)</p>
  <ul class="comp-list">{tr_items}</ul>
</section>
"""

    # Your Roster Priced Like an Equity Portfolio
    roster_html = ""
    if my and my.get("assets"):
        asset_row_parts = []
        for a in my["assets"]:
            inj_badge = f' <span class="ticker-inj">{escape(a["injury"])}</span>' if a.get("injury") else ""
            edge_str = f'{a["mispricingPct"]:+.1f}%' if a.get("mispricingPct") is not None else "—"
            asset_row_parts.append(
                f'<tr>'
                f'<td><span class="pos {escape(a["pos"])}">{escape(a["pos"])}</span> '
                f'<a href="/player?gsis={urllib.parse.quote(a["gsisId"])}"><strong>{escape(a["name"])}</strong></a>'
                f'{inj_badge}</td>'
                f'<td>{escape(a["team"])}</td>'
                f'<td class="num">{a["age"]:.1f}</td>'
                f'<td class="num">{a["ppg"]:.1f}</td>'
                f'<td class="num"><strong>{_fmt_i(a["intrinsic"])}</strong></td>'
                f'<td class="num">{_fmt_i(a["market"])}</td>'
                f'<td class="num">{edge_str}</td>'
                "</tr>"
            )
        asset_rows = "".join(asset_row_parts)
        picks_str = ", ".join(f"{p['label']} ({p['value']:,})" for p in my.get("picks") or [])
        roster_html = f"""
<section class="card">
  <p class="kicker">Your Equity Portfolio · {escape(my['label'])}</p>
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr><th>Holding</th><th>Team</th><th class="num">Age</th><th class="num">Proj PPG</th><th class="num">Your DCF</th><th class="num">Market</th><th class="num">Edge</th></tr></thead>
      <tbody>{asset_rows}</tbody>
    </table>
  </div>
  {f'<p class="sheet-note" style="margin-top:10px;">Draft capital held: <strong>{escape(picks_str)}</strong></p>' if picks_str else ''}
</section>
"""

    return hero_html + standings_html + targets_html + roster_html + trades_html


def render_trade_sandbox_page(
    val_universe: dict[str, Any],
    league_intel: dict[str, Any] | None,
    trade_eval: dict[str, Any] | None,
    desk_notes: list[dict[str, str]],
    form: dict[str, Any],
    thesis_summary: list[str],
    escape: Callable[[Any], str],
) -> str:
    """Render the 4-Pillar Trade & Valuation Sandbox with League Championship Odds Shift."""
    players = sorted((val_universe.get("players") or {}).values(), key=lambda x: -x["intrinsicValue"])[:220]
    pick_options = [
        ("PICK:2027:1:Early", "2027 1st (Early)"),
        ("PICK:2027:1:Mid", "2027 1st (Mid)"),
        ("PICK:2027:1:Late", "2027 1st (Late)"),
        ("PICK:2027:2:Early", "2027 2nd (Early)"),
        ("PICK:2027:2:Mid", "2027 2nd (Mid)"),
        ("PICK:2027:3:Mid", "2027 3rd (Mid)"),
        ("PICK:2028:1:Mid", "2028 1st (Mid)"),
        ("PICK:2028:2:Mid", "2028 2nd (Mid)"),
    ]

    def asset_select(name: str, selected: str) -> str:
        opts = ['<option value="">— None —</option><optgroup label="Dynasty Draft Picks">']
        for k, lbl in pick_options:
            opts.append(f'<option value="{escape(k)}"{" selected" if k == selected else ""}>{escape(lbl)}</option>')
        opts.append('</optgroup><optgroup label="NFL Players (by Intrinsic DCF)">')
        for p in players:
            sel = " selected" if p["gsisId"] == selected else ""
            opts.append(
                f'<option value="{escape(p["gsisId"])}"{sel}>'
                f'{escape(p["name"])} ({p["pos"]} {p["team"]} · DCF {p["intrinsicValue"]:,})</option>'
            )
        opts.append("</optgroup>")
        return f'<select name="{escape(name)}">{"".join(opts)}</select>'

    team_selectors = ""
    if league_intel and league_intel.get("teams"):
        teams = league_intel["teams"]
        my_rid = str((league_intel.get("mine") or {}).get("roster_id") or teams[0]["roster_id"])
        sel_a = str(form.get("team_a") or my_rid)
        sel_b = str(form.get("team_b") or next((str(t["roster_id"]) for t in teams if str(t["roster_id"]) != sel_a), ""))
        t_opts_a = "".join(f'<option value="{t["roster_id"]}"{" selected" if str(t["roster_id"]) == sel_a else ""}>{escape(t["label"])} ({t["titlePct"]:.1f}%)</option>' for t in teams)
        t_opts_b = "".join(f'<option value="{t["roster_id"]}"{" selected" if str(t["roster_id"]) == sel_b else ""}>{escape(t["label"])} ({t["titlePct"]:.1f}%)</option>' for t in teams)
        team_selectors = (
            f'<div class="trade-teams-row">'
            f'<label>Team A (Sending Side A)<select name="team_a">{t_opts_a}</select></label>'
            f'<label>Team B (Sending Side B)<select name="team_b">{t_opts_b}</select></label>'
            f'</div>'
        )

    result_html = ""
    if trade_eval and (trade_eval["sideA"] or trade_eval["sideB"]):
        ta, tb = trade_eval["totalsA"], trade_eval["totalsB"]
        pillar_rows = [
            ("Income Approach (Your DCF)", ta["income"], tb["income"], trade_eval["deltaIncome"]),
            ("Comparable Players (Comps)", ta["comps"], tb["comps"], trade_eval["deltaComps"]),
            ("Precedent Transactions (Market)", ta["precedent"], tb["precedent"], trade_eval["deltaPrecedent"]),
            ("Cost Approach (Draft Capital)", ta["cost"], tb["cost"], trade_eval["deltaCost"]),
        ]
        p_tr = "".join(
            f"<tr><th>{escape(lbl)}</th><td class='num'>{a:,}</td><td class='num'>{b:,}</td>"
            f"<td class='num'><strong class='{'edge-pos' if d > 0 else ('edge-neg' if d < 0 else '')}'>{d:+,}</strong></td></tr>"
            for lbl, a, b, d in pillar_rows
        )
        odds_html = ""
        if trade_eval.get("oddsDeltas"):
            o_tr = "".join(
                f"<tr class='{'mine' if o['involved'] else ''}'><td>{escape(o['label'])}</td>"
                f"<td class='num'>{o['beforeTitle']:.1f}%</td><td class='num'><strong>{o['afterTitle']:.1f}%</strong></td>"
                f"<td class='num'><strong>{o['deltaTitle']:+.1f} pp</strong></td>"
                f"<td class='num'>{o['deltaPlayoff']:+.1f} pp</td></tr>"
                for o in trade_eval["oddsDeltas"]
            )
            odds_html = f"""
<section class="card">
  <p class="kicker">League-Wide Championship Odds Shift (Monte Carlo)</p>
  <table class="standings">
    <thead><tr><th>Team</th><th class="num">Before</th><th class="num">After</th><th class="num">Title Δ</th><th class="num">Playoff Δ</th></tr></thead>
    <tbody>{o_tr}</tbody>
  </table>
</section>
"""
        notes_html = ""
        if desk_notes:
            cards = "".join(
                f'<div class="staff-note staff-{escape(n["tone"])}"><p class="staff-who">{escape(n["icon"])} {escape(n["staff"])} '
                f'<span class="staff-role">{escape(n["role"])}</span></p><p class="staff-body">{escape(n["body"])}</p></div>'
                for n in desk_notes
            )
            notes_html = f'<section class="card"><p class="kicker">Staff Desk Read</p><div class="staff-notes-grid">{cards}</div></section>'

        result_html = f"""
<section class="card stripe-green">
  <p class="kicker">4-Pillar Trade Valuation Comparison (Side B Received − Side A Sent)</p>
  <table class="standings">
    <thead><tr><th>Valuation Pillar</th><th class="num">Side A (Send)</th><th class="num">Side B (Receive)</th><th class="num">Net Edge (B − A)</th></tr></thead>
    <tbody>{p_tr}</tbody>
  </table>
</section>
{odds_html}
{notes_html}
"""

    return f"""
<div class="home-layout">
  <section class="card stripe-orange">
    <p class="kicker">Valuation &amp; Trade Sandbox</p>
    <p class="sheet-note">Active thesis: <strong>{escape(' · '.join(thesis_summary))}</strong> · Compare players and future draft picks across all 4 valuation pillars and simulate league-wide championship odds impact.</p>
    <form method="get" action="/trade" class="trade-form">
      {team_selectors}
      <div class="trade-sides">
        <div class="trade-side">
          <p class="group-label">Side A (Send)</p>
          {asset_select("a1", form.get("a1") or "")}
          {asset_select("a2", form.get("a2") or "")}
          {asset_select("a3", form.get("a3") or "")}
        </div>
        <div class="trade-side">
          <p class="group-label">Side B (Receive)</p>
          {asset_select("b1", form.get("b1") or "")}
          {asset_select("b2", form.get("b2") or "")}
          {asset_select("b3", form.get("b3") or "")}
        </div>
      </div>
      <div class="row" style="margin-top:12px;">
        <button type="submit" class="primary">Run 4-Pillar Trade Valuation</button>
      </div>
    </form>
  </section>
  {result_html}
</div>
"""


def render_live_war_room(
    briefing: list[dict[str, Any]],
    history: list[dict[str, Any]],
    escape: Callable[[Any], str],
    *,
    banner: str | None = None,
    league_name: str = "",
) -> str:
    """Render the live 6-Staff Film Room with working compose bar & quick GM prompts."""
    roster_pills = "".join(
        f'<span class="staff-pill tone-{escape(s["tone"])}">{escape(s["icon"])} {escape(s["name"])}</span>'
        for s in STAFF_ROSTER.values()
    )
    bubbles = []
    if banner:
        bubbles.append(f'<p class="banner">{escape(banner)}</p>')

    for m in briefing:
        urg = '<span class="badge urgent">Urgent</span> ' if m.get("urgent") else ""
        bubbles.append(
            f'<article class="war-msg {escape(m.get("tone") or "razzle")}{" urgent" if m.get("urgent") else ""}">'
            f'<p class="war-who">{escape(m.get("staff") or "Staff")}</p>'
            f'<p class="war-text">{urg}{escape(m.get("body") or "")}</p></article>'
        )

    for m in history:
        role = m.get("role") or "room"
        if role == "you":
            bubbles.append(
                f'<article class="war-msg you"><p class="war-who">You (GM)</p>'
                f'<p class="war-text">{escape(m.get("body") or "")}</p></article>'
            )
        else:
            # role may store "staff|tone" for specialist bubbles
            staff_lbl, tone = (role.split("|", 1) + ["razzle"])[:2] if "|" in role else ("Razzle 🐯 · Chief of Staff", "razzle")
            bubbles.append(
                f'<article class="war-msg {escape(tone)}"><p class="war-who">{escape(staff_lbl)}</p>'
                f'<p class="war-text">{escape(m.get("body") or "")}</p></article>'
            )

    quick_prompts = [
        "Audit my portfolio and title odds",
        "Who is desperate to trade and what targets are mispriced?",
        "Check my roster injury exposure",
        "Compare Jahmyr Gibbs vs Bijan Robinson",
        "Show in-league precedent trades",
    ]
    quick_html = "".join(
        f'<button type="submit" name="question" value="{escape(q)}" class="war-quick-chip">{escape(q)}</button>'
        for q in quick_prompts
    )

    sub = f"{league_name} in context · 6 specialists on the floor" if league_name else "6 specialists on the floor · live valuation desk"
    return f"""
<div class="war-phone">
  <div class="war-phone-notch" aria-hidden="true"></div>
  <div class="war-phone-header">
    <p class="war-phone-title">War Room</p>
    <p class="war-phone-sub">{escape(sub)}</p>
    <div class="staff-bar">{roster_pills}</div>
  </div>
  <div class="war-thread" role="log" aria-live="polite">
    {''.join(bubbles)}
  </div>
  <form method="post" action="/war-room" class="war-quick-bar">
    {quick_html}
  </form>
  <form method="post" action="/war-room" class="war-compose-bar">
    <input type="text" name="question" class="war-compose-input" placeholder="Ask the staff (e.g. 'Compare Chase vs JSN' or 'Audit my roster')…" autocomplete="off" required>
    <button type="submit" class="primary btn-sm">Send</button>
  </form>
</div>
"""
