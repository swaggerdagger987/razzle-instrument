"""HTML view renderers for Global 8-Lever Model Drawer, Dense Portfolio Cockpit, Roster-Aware Trade Sandbox, and 760px War Room Console."""

from __future__ import annotations

import json
import urllib.parse
from typing import Any, Callable

from razzle.staff import STAFF_ROSTER
from razzle.thesis import NFL_TEAMS, NICHE_LEVERS, THESIS_PRESETS, UserThesis, plain_sigma_label


def _fmt_i(v) -> str:
    if v is None:
        return "—"
    return f"{int(round(float(v))):,}"


def render_model_drawer(thesis: UserThesis, escape: Callable[[Any], str], *, return_to: str = "/home") -> str:
    """Global slide-over Instrument Drawer reachable from any page via the top nav."""
    presets_html = "".join(
        f'<button type="submit" name="preset" value="{escape(k)}" class="preset-chip{" on" if thesis.name == p.name else ""}">'
        f"{escape(p.name)}</button>"
        for k, p in THESIS_PRESETS.items()
    )

    levers_html = []
    for key, title, left_lbl, right_lbl, desc in NICHE_LEVERS:
        val = int(getattr(thesis, key, 0))
        readout = "Balanced" if abs(val) < 10 else (f"{right_lbl} +{val}" if val > 0 else f"{left_lbl} {val}")
        levers_html.append(
            f'<div class="lever-card" title="{escape(desc)}">'
            f'<div class="lever-top"><span class="lever-title">{escape(title)}</span>'
            f'<span class="lever-val">{escape(readout)}</span></div>'
            f'<div class="lever-track">'
            f'<span class="lever-end">{escape(left_lbl)}</span>'
            f'<input type="range" name="{key}" min="-100" max="100" step="10" value="{val}" '
            f'oninput="const v=Number(this.value);const el=this.closest(\'.lever-card\').querySelector(\'.lever-val\');'
            f'el.textContent=Math.abs(v)<10?\'Balanced\':(v>0?\'{escape(right_lbl)} +\'+v:\'{escape(left_lbl)} \'+v)">'
            f'<span class="lever-end right">{escape(right_lbl)}</span>'
            f"</div></div>"
        )

    active_chips = []
    for tm, kn in sorted(thesis.team_theses.items()):
        bits = []
        if kn.get("off_z"):
            bits.append(f"Off {plain_sigma_label(kn['off_z'])}")
        if kn.get("pass_z"):
            bits.append(f"Pass {kn['pass_z']:+.1f}σ")
        active_chips.append(
            f'<span class="active-chip"><strong>{escape(tm)}</strong>: {escape(", ".join(bits))} '
            f'<button type="submit" name="remove_team" value="{escape(tm)}" class="chip-x" title="Remove">×</button></span>'
        )
    for gid, nd in thesis.player_nudges.items():
        active_chips.append(
            f'<span class="active-chip"><strong>{escape(nd.get("name") or gid)}</strong> {float(nd.get("boost_pct") or 0):+.0f}% '
            f'<button type="submit" name="remove_player" value="{escape(gid)}" class="chip-x" title="Remove">×</button></span>'
        )
    chips_html = ('<div class="active-chips">' + "".join(active_chips) + "</div>") if active_chips else ""

    team_opts = '<option value="">— Add team call —</option>' + "".join(f'<option value="{tm}">{tm}</option>' for tm in NFL_TEAMS)
    sigma_opts = "".join(
        f'<option value="{z:+.1f}"{" selected" if abs(z) < 0.01 else ""}>{plain_sigma_label(z)} ({z:+.1f}σ)</option>'
        for z in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0)
    )
    share_token = thesis.to_share_token()
    disc_pct = int(round(thesis.effective_discount * 100))

    return f"""
<div id="razzle-drawer-backdrop" class="drawer-backdrop"></div>
<aside id="razzle-model-drawer" class="model-drawer" aria-hidden="true" aria-label="Razzle Valuation Instrument">
  <div class="drawer-head">
    <div>
      <p class="kicker" style="margin:0;">Quantify Your Gut · Valuation Instrument</p>
      <p class="drawer-sub">{escape(thesis.mode.upper())} · {escape("SF" if thesis.superflex else "1QB")} · DCF {thesis.effective_horizon}y @ {disc_pct}% discount</p>
    </div>
    <button type="button" class="drawer-close" data-close-drawer aria-label="Close">×</button>
  </div>

  <form method="post" action="/engine/thesis" class="drawer-body">
    <input type="hidden" name="return_to" value="{escape(return_to)}">

    <p class="group-label">Soundbank Presets (Play Different Music in 1 Click)</p>
    <div class="preset-row">{presets_html}</div>

    <div class="drawer-mode-row">
      <label class="inline-field">Format
        <select name="mode">
          <option value="dynasty"{" selected" if thesis.mode == "dynasty" else ""}>Dynasty (Multi-Year DCF)</option>
          <option value="redraft"{" selected" if thesis.mode == "redraft" else ""}>Redraft (In-Season)</option>
        </select>
      </label>
      <button type="button" class="btn-export" data-copy-thesis="{escape(share_token)}">Copy Thesis Link</button>
    </div>

    <p class="group-label">8 Niche Football Levers (Backed by 2015–2026 Ledger)</p>
    <div class="levers-grid">{''.join(levers_html)}</div>

    <p class="group-label" style="margin-top:12px;">Team &amp; Player Conviction Calls</p>
    {chips_html}
    <div class="team-call-row">
      <select name="team">{team_opts}</select>
      <select name="off_z" title="Offense Outlook">{sigma_opts}</select>
      <select name="pass_z" title="Pass Lean">{sigma_opts}</select>
    </div>

    <div class="drawer-foot">
      <button type="submit" class="primary">Apply Across Razzle</button>
      <button type="submit" name="reset" value="1" class="btn-export">Reset Baseline</button>
    </div>
  </form>
</aside>
"""


def render_portfolio_desk(
    league_intel: dict[str, Any],
    thesis: UserThesis,
    escape: Callable[[Any], str],
) -> str:
    """Dense & Simple Portfolio Cockpit: 1-row Hero KPI Rail + 3 Flags + Tabbed Ledger/Holdings/Targets/Trades."""
    sc = league_intel["scoring"]
    my = league_intel.get("mine")
    teams = league_intel.get("teams") or []
    flags = league_intel.get("flags") or []
    targets = league_intel.get("tradeTargets") or []
    trades = league_intel.get("precedentTrades") or []

    # Compact 1-line Soundbank quick-switch bar right on Home
    quick_presets = "".join(
        f'<button type="submit" name="preset" value="{escape(k)}" class="preset-chip{" on" if thesis.name == p.name else ""}">'
        f"{escape(p.name)}</button>"
        for k, p in list(THESIS_PRESETS.items())[:6]
    )
    thesis_ribbon = f"""
<form method="post" action="/engine/thesis" class="cockpit-ribbon card">
  <input type="hidden" name="return_to" value="/home">
  <span class="ribbon-label">Model:</span>
  <div class="ribbon-presets">{quick_presets}</div>
  <button type="button" class="btn-export ribbon-tune" data-open-drawer>Tune 8 Levers ⚙</button>
</form>
"""

    hero_html = ""
    if my:
        edge_cls = "edge-up" if my["netEdge"] >= 0 else "edge-down"
        flag_cards = "".join(
            f'<a class="flag-card {escape(f["kind"])}" href="/player?gsis={urllib.parse.quote(f["gsisId"])}">'
            f'<div class="flag-head"><span class="flag-tag">{escape(f["tag"])}</span><strong>{escape(f["player"])}</strong></div>'
            f'<span class="flag-detail">{escape(f["detail"])}</span></a>'
            for f in flags
        )
        split_txt = ""
        if sc.league_average_match and my.get("h2hRecord") and my.get("medianRecord"):
            split_txt = f" ({escape(my['h2hRecord'])} H2H · {escape(my['medianRecord'])} Med)"
        live_wk = league_intel.get("liveWeek")
        live_line = ""
        if live_wk and my.get("liveWeekPts") is not None:
            rem_cnt = int(my.get("liveRemStarters") or 0)
            rem_note = f"{rem_cnt} left · proj {my['liveWeekProj']:.1f}" if rem_cnt > 0 else "final"
            live_line = f' · W{int(live_wk)} Live <strong>{my["liveWeekPts"]:.1f}</strong> ({rem_note})'
        kpi4_lbl = "27–28 Picks" if sc.is_dynasty else "Points For"
        kpi4_val = _fmt_i(my["picksValue"]) if sc.is_dynasty else f"{my['pf']:,.1f}"
        hero_html = f"""
<section class="cockpit-hero card stripe-green">
  <div class="hero-rail">
    <div class="hero-main-stat">
      <p class="kicker" style="margin:0 0 2px;">{escape(league_intel['leagueName'])} · {escape(sc.format_badge)}</p>
      <div class="hero-inline">
        <span class="hero-num-sm">{my['titlePct']:.1f}<small>%</small></span>
        <div class="hero-sub">
          <strong>{escape(my['label'])}</strong> ({escape(my['record'])}{split_txt})<br>
          Playoffs <strong>{my['playoffPct']:.1f}%</strong> · Exp <strong>{my['expWins']:.1f} W</strong> · Lineup <strong>{my['weeklyMu']:.1f} ± {my['weeklySd']:.1f}</strong>{live_line}
        </div>
      </div>
    </div>
    <div class="kpi-rail">
      <div class="kpi-mini"><span class="label">Intrinsic Eq</span><span class="value">{_fmt_i(my['intrinsicValue'])}</span></div>
      <div class="kpi-mini"><span class="label">Market Eq</span><span class="value">{_fmt_i(my['marketValue'])}</span></div>
      <div class="kpi-mini"><span class="label">Net Edge</span><span class="value {edge_cls}">{my['netEdge']:+,}</span></div>
      <div class="kpi-mini"><span class="label">{kpi4_lbl}</span><span class="value">{kpi4_val}</span></div>
    </div>
  </div>
  {f'<div class="flag-strip">{flag_cards}</div>' if flag_cards else ''}
</section>
"""

    # Tab 1: League Portfolio Ledger & Pressure Map
    ledger_rows = []
    for idx, t in enumerate(teams, start=1):
        mine_cls = " mine" if t["isMine"] else ""
        p_cls = "press-hi" if t["pressure"] >= 70 else ("press-mid" if t["pressure"] >= 45 else "press-lo")
        rec_cell = f'<strong>{escape(t["record"])}</strong>'
        if sc.league_average_match and t.get("h2hRecord") and t.get("medianRecord"):
            rec_cell += f'<br><span class="meta-sm">{escape(t["h2hRecord"])} H2H · {escape(t["medianRecord"])} Med</span>'
        ledger_rows.append(
            f'<tr class="{mine_cls.strip()} clickable-team-row" data-inspect-team="{t["roster_id"]}">'
            f'<td class="rank">{idx}</td>'
            f'<td class="team"><strong>{escape(t["label"])}</strong> <span class="arch-tag">{escape(t["archetype"])}</span><br>'
            f'<span class="ledger-actions">'
            f'<button type="button" class="link-chip" data-inspect-team="{t["roster_id"]}">Roster Math →</button>'
            f'<button type="button" class="link-chip" data-compare-team="{t["roster_id"]}">Compare</button>'
            f'<a class="link-chip" href="/league-lab?a={my["roster_id"] if my else t["roster_id"]}&b={t["roster_id"]}">League Lab ⇄</a>'
            f'</span></td>'
            f'<td class="num nowrap">{rec_cell}</td>'
            f'<td class="num">{t["pf"]:.1f}</td>'
            f'<td class="num"><strong>{t["titlePct"]:.1f}%</strong></td>'
            f'<td class="num">{t["playoffPct"]:.1f}%</td>'
            f'<td class="num">{t["weeklyMu"]:.1f}</td>'
            f'<td class="num"><strong>{_fmt_i(t["intrinsicValue"])}</strong></td>'
            f'<td class="num">{_fmt_i(t["marketValue"])}</td>'
            f'<td class="num">{t["avgAge"]:.1f}</td>'
            f'<td class="num nowrap"><span class="press-pill {p_cls}">{t["pressure"]} · {escape(t["pressureTier"])}</span></td>'
            "</tr>"
        )
    tab_ledger = f"""
<div id="tab-ledger" data-tab-panel="cockpit">
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr>
        <th class="rank">#</th><th>Manager &amp; Archetype</th><th class="num">Rec</th>
        <th class="num">PF</th><th class="num">Title %</th><th class="num">Playoff %</th><th class="num">Proj</th>
        <th class="num">Intrinsic</th><th class="num">Market</th><th class="num">Age</th>
        <th class="num">Trade Pressure</th>
      </tr></thead>
      <tbody>{''.join(ledger_rows)}</tbody>
    </table>
  </div>
</div>
"""

    # Tab 2: My Holdings
    holding_parts = []
    if my and my.get("assets"):
        for a in my["assets"]:
            inj_badge = f' <span class="ticker-inj">{escape(a["injury"])}</span>' if a.get("injury") else ""
            ep = a.get("mispricingPct")
            e_cls = "edge-up" if (ep or 0) >= 12 else ("edge-down" if (ep or 0) <= -12 else "")
            edge_str = f'<span class="{e_cls}">{ep:+.1f}%</span>' if ep is not None else "—"
            holding_parts.append(
                f'<tr>'
                f'<td><span class="pos {escape(a["pos"])}">{escape(a["pos"])}</span> '
                f'<a href="/player?gsis={urllib.parse.quote(a["gsisId"])}"><strong>{escape(a["name"])}</strong></a>{inj_badge}</td>'
                f'<td>{escape(a["team"])}</td>'
                f'<td class="num">{a["age"]:.1f}</td>'
                f'<td class="num">{a["ppg"]:.1f}</td>'
                f'<td class="num"><strong>{_fmt_i(a["intrinsic"])}</strong></td>'
                f'<td class="num">{_fmt_i(a["market"])}</td>'
                f'<td class="num">{edge_str}</td>'
                "</tr>"
            )
    picks_str = ", ".join(f"{p['label']} ({p['value']:,})" for p in (my.get("picks") or [])) if my else ""
    tab_holdings = f"""
<div id="tab-holdings" data-tab-panel="cockpit" hidden>
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr><th>Holding</th><th>Team</th><th class="num">Age</th><th class="num">Proj</th><th class="num">Your DCF</th><th class="num">Market</th><th class="num">Edge</th></tr></thead>
      <tbody>{''.join(holding_parts) or '<tr><td colspan="7">No roster assets found.</td></tr>'}</tbody>
    </table>
  </div>
  {f'<p class="sheet-note" style="margin:10px 0 0;">Draft capital held: <strong>{escape(picks_str)}</strong></p>' if picks_str else ''}
</div>
"""

    # Tab 3: Mispriced Trade Targets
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
    tab_targets = f"""
<div id="tab-targets" data-tab-panel="cockpit" hidden>
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr><th>Target</th><th>Owner &amp; Pressure</th><th class="num">Your DCF</th><th class="num">Market</th><th class="num">Edge</th><th></th></tr></thead>
      <tbody>{t_rows or '<tr><td colspan="6">No >12% mispriced targets on rival rosters under this thesis.</td></tr>'}</tbody>
    </table>
  </div>
</div>
"""

    # Tab 4: Structured Precedent Trades Table (replaces bullet wall!)
    tr_rows = []
    for tr in trades[:15]:
        s1_txt = ", ".join(x["name"] for x in (tr.get("sideA") or [])[:3])
        s2_txt = ", ".join(x["name"] for x in (tr.get("sideB") or [])[:3])
        tr_rows.append(
            f'<tr>'
            f'<td class="num nowrap"><strong>W{tr["week"]}</strong></td>'
            f'<td><strong>{escape(tr["teamA"])}</strong><br><span class="meta-sm">{escape(s1_txt)}</span></td>'
            f'<td><strong>{escape(tr["teamB"])}</strong><br><span class="meta-sm">{escape(s2_txt)}</span></td>'
            f'<td class="num nowrap">{tr["sideAIntrinsic"]:,} vs {tr["sideBIntrinsic"]:,}</td>'
            f'<td class="num nowrap">{tr["sideAMarket"]:,} vs {tr["sideBMarket"]:,}</td>'
            "</tr>"
        )
    tab_trades = f"""
<div id="tab-trades" data-tab-panel="cockpit" hidden>
  <div class="standings-wrap">
    <table class="standings">
      <thead><tr><th class="num">Wk</th><th>Side A Received</th><th>Side B Received</th><th class="num">DCF Spread</th><th class="num">Market Spread</th></tr></thead>
      <tbody>{''.join(tr_rows) or '<tr><td colspan="5">No completed trades logged yet this season.</td></tr>'}</tbody>
    </table>
  </div>
</div>
"""

    # Tab 5: Auditable Team Rosters & Side-by-Side Team Comparison
    cockpit_json_obj = {
        "leagueName": league_intel["leagueName"],
        "formatBadge": sc.format_badge,
        "isDynasty": sc.is_dynasty,
        "leagueAverageMatch": sc.league_average_match,
        "myRid": int(my["roster_id"]) if my else (int(teams[0]["roster_id"]) if teams else 0),
        "startingSlots": dict(sc.starting_slots),
        "teams": [
            {
                "roster_id": int(t["roster_id"]),
                "label": t["label"],
                "isMine": bool(t["isMine"]),
                "record": t["record"],
                "h2hRecord": t.get("h2hRecord"),
                "medianRecord": t.get("medianRecord"),
                "pf": t["pf"],
                "titlePct": t["titlePct"],
                "playoffPct": t["playoffPct"],
                "expWins": t["expWins"],
                "weeklyMu": t["weeklyMu"],
                "weeklySd": t["weeklySd"],
                "playerIntrinsic": t.get("playerIntrinsic", t["intrinsicValue"] - t["picksValue"]),
                "playerMarket": t.get("playerMarket", t["marketValue"] - t["picksValue"]),
                "picksValue": t["picksValue"],
                "intrinsicValue": t["intrinsicValue"],
                "marketValue": t["marketValue"],
                "netEdge": t["netEdge"],
                "posIntrinsic": t.get("posIntrinsic", {}),
                "avgAge": t["avgAge"],
                "archetype": t["archetype"],
                "pressure": t["pressure"],
                "pressureTier": t["pressureTier"],
                "optStarters": t["optStarters"],
                "assets": t["assets"],
                "picks": t["picks"],
            }
            for t in teams
        ],
    }
    cockpit_json_str = json.dumps(cockpit_json_obj, separators=(",", ":")).replace("</", "<\\/")

    tab_compare = f"""
<div id="tab-compare" data-tab-panel="cockpit" hidden>
  <script type="application/json" id="rz-cockpit-rosters">{cockpit_json_str}</script>
  <div id="rz-compare-mount">
    <p class="sheet-note">Click any team above to inspect slot-by-slot PPG math and full roster valuations.</p>
  </div>
</div>
"""

    cockpit_tabs = f"""
<section class="card cockpit-tabs-card">
  <div class="cockpit-search-bar">
    <input type="search" id="rz-league-player-search" class="rz-league-search-input"
           placeholder="Search any player across all {len(teams)} league rosters (name, team, pos) — zero scrolling…">
    <a href="/league-lab" class="btn-export">Simulate Moves in League Lab ⇄</a>
  </div>
  <div id="rz-league-search-results" class="league-search-results" hidden></div>
  <div class="tab-bar" role="tablist">
    <button type="button" class="tab-btn on" role="tab" aria-selected="true" data-tab-group="cockpit" data-tab-target="tab-ledger">League Ledger ({len(teams)})</button>
    <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab-group="cockpit" data-tab-target="tab-compare">Compare &amp; Rosters ({len(teams)})</button>
    <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab-group="cockpit" data-tab-target="tab-holdings">My Holdings ({len(my['assets']) if my else 0})</button>
    <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab-group="cockpit" data-tab-target="tab-targets">Mispriced Targets ({len(targets)})</button>
    <button type="button" class="tab-btn" role="tab" aria-selected="false" data-tab-group="cockpit" data-tab-target="tab-trades">Precedent Trades ({len(trades)})</button>
  </div>
  {tab_ledger}{tab_compare}{tab_holdings}{tab_targets}{tab_trades}
</section>
"""

    return hero_html + thesis_ribbon + cockpit_tabs


def render_trade_sandbox_page(
    val_universe: dict[str, Any],
    league_intel: dict[str, Any] | None,
    trade_eval: dict[str, Any] | None,
    desk_notes: list[dict[str, str]],
    form: dict[str, Any],
    thesis_summary: list[str],
    escape: Callable[[Any], str],
) -> str:
    """Roster-Aware 4-Pillar Trade Sandbox with searchable asset pickers & 2-column side-by-side results."""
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

    team_a_obj = None
    team_b_obj = None
    team_selectors = ""
    if league_intel and league_intel.get("teams"):
        teams = league_intel["teams"]
        my_rid = str((league_intel.get("mine") or teams[0])["roster_id"])
        sel_a = str(form.get("team_a") or my_rid)
        sel_b = str(form.get("team_b") or next((str(t["roster_id"]) for t in teams if str(t["roster_id"]) != sel_a), ""))
        team_a_obj = next((t for t in teams if str(t["roster_id"]) == sel_a), None)
        team_b_obj = next((t for t in teams if str(t["roster_id"]) == sel_b), None)
        t_opts_a = "".join(f'<option value="{t["roster_id"]}"{" selected" if str(t["roster_id"]) == sel_a else ""}>{escape(t["label"])} ({t["titlePct"]:.1f}%)</option>' for t in teams)
        t_opts_b = "".join(f'<option value="{t["roster_id"]}"{" selected" if str(t["roster_id"]) == sel_b else ""}>{escape(t["label"])} ({t["titlePct"]:.1f}%)</option>' for t in teams)
        team_selectors = (
            f'<div class="trade-teams-row">'
            f'<label>Team A (Sending Side A)<select name="team_a" onchange="this.form.submit()">{t_opts_a}</select></label>'
            f'<label>Team B (Sending Side B)<select name="team_b" onchange="this.form.submit()">{t_opts_b}</select></label>'
            f'</div>'
        )

    def asset_picker(name: str, selected: str, team_obj: dict[str, Any] | None) -> str:
        sel_label = ""
        if selected:
            if selected.startswith("PICK:"):
                sel_label = dict(pick_options).get(selected, selected)
            else:
                p_hit = (val_universe.get("players") or {}).get(selected)
                if p_hit:
                    sel_label = f"{p_hit['name']} ({p_hit['pos']} {p_hit['team']} · DCF {p_hit['intrinsicValue']:,})"
        rid_attr = f' data-picker-roster-rid="{int(team_obj["roster_id"])}"' if team_obj else ""
        return (
            f'<div class="rz-picker" data-player-picker data-picker-mode="form" data-picker-name="{escape(name)}"'
            f' data-picker-picks="1"{rid_attr}>'
            f'<input type="hidden" name="{escape(name)}" value="{escape(selected)}">'
            f'<input type="search" class="rz-picker-input" autocomplete="off" value="{escape(sel_label)}"'
            f' placeholder="Type player or draft pick…">'
            f'</div>'
        )

    result_html = ""
    if trade_eval and (trade_eval["sideA"] or trade_eval["sideB"]):
        ta, tb = trade_eval["totalsA"], trade_eval["totalsB"]
        pillar_rows = [
            ("Income (Your DCF)", ta["income"], tb["income"], trade_eval["deltaIncome"]),
            ("Peer Comps", ta["comps"], tb["comps"], trade_eval["deltaComps"]),
            ("Precedent Trades", ta["precedent"], tb["precedent"], trade_eval["deltaPrecedent"]),
            ("Cost (Draft Cap)", ta["cost"], tb["cost"], trade_eval["deltaCost"]),
        ]
        p_tr = "".join(
            f"<tr><th>{escape(lbl)}</th><td class='num'>{a:,}</td><td class='num'>{b:,}</td>"
            f"<td class='num'><span class='edge-pill {'edge-pos' if d > 0 else ('edge-neg' if d < 0 else 'edge-fair')}'>{d:+,}</span></td></tr>"
            for lbl, a, b, d in pillar_rows
        )
        odds_block = ""
        if trade_eval.get("oddsDeltas"):
            o_tr = "".join(
                f"<tr class='{'mine' if o['involved'] else ''}'><td>{escape(o['label'])}</td>"
                f"<td class='num'>{o['beforeTitle']:.1f}% → <strong>{o['afterTitle']:.1f}%</strong></td>"
                f"<td class='num'><strong class='{'edge-up' if o['deltaTitle'] > 0 else ('edge-down' if o['deltaTitle'] < 0 else '')}'>{o['deltaTitle']:+.1f} pp</strong></td>"
                f"<td class='num'>{o['deltaPlayoff']:+.1f} pp</td></tr>"
                for o in trade_eval["oddsDeltas"]
            )
            odds_block = f"""
<section class="card">
  <p class="kicker">League Championship Odds Shift (Monte Carlo)</p>
  <table class="standings">
    <thead><tr><th>Team</th><th class="num">Title Odds</th><th class="num">Title Δ</th><th class="num">Playoff Δ</th></tr></thead>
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
<div class="trade-results-grid">
  <section class="card stripe-green">
    <p class="kicker">4-Pillar Trade Valuation (Side B − Side A)</p>
    <table class="standings">
      <thead><tr><th>Pillar</th><th class="num">Send A</th><th class="num">Get B</th><th class="num">Net Edge</th></tr></thead>
      <tbody>{p_tr}</tbody>
    </table>
  </section>
  {odds_block}
</div>
{notes_html}
"""

    return f"""
<div class="home-layout">
  <section class="card stripe-orange">
    <div class="desk-head">
      <div>
        <p class="kicker" style="margin:0;">Valuation &amp; Trade Sandbox</p>
        <p class="sheet-note" style="margin:4px 0 0;">Thesis: <strong>{escape(' · '.join(thesis_summary))}</strong> · <a href="#" data-open-drawer>Tune 8 Levers →</a></p>
      </div>
      <a href="/league-lab" class="btn-export">Need 3+ teams or waiver moves? Open League Lab ⇄</a>
    </div>
    <form method="get" action="/trade" class="trade-form">
      {team_selectors}
      <div class="trade-sides">
        <div class="trade-side" data-trade-side="A">
          <div class="side-head">
            <p class="group-label" style="margin:0;">Side A (Send{f' · {escape(team_a_obj["label"])}' if team_a_obj else ''})</p>
            <span class="meta-sm">Type to search roster, picks, or NFL</span>
          </div>
          {asset_picker("a1", form.get("a1") or "", team_a_obj)}
          {asset_picker("a2", form.get("a2") or "", team_a_obj)}
          {asset_picker("a3", form.get("a3") or "", team_a_obj)}
        </div>
        <div class="trade-side" data-trade-side="B">
          <div class="side-head">
            <p class="group-label" style="margin:0;">Side B (Receive{f' · {escape(team_b_obj["label"])}' if team_b_obj else ''})</p>
            <span class="meta-sm">Type to search roster, picks, or NFL</span>
          </div>
          {asset_picker("b1", form.get("b1") or "", team_b_obj)}
          {asset_picker("b2", form.get("b2") or "", team_b_obj)}
          {asset_picker("b3", form.get("b3") or "", team_b_obj)}
        </div>
      </div>
      <div class="row" style="margin-top:10px;">
        <button type="submit" class="primary">Evaluate Trade</button>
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
    """760px Fixed-Height Film-Room Console with pinned header, 1-row 6-staff bar, scrollable feed, and pinned compose."""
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
            staff_lbl, tone = (role.split("|", 1) + ["razzle"])[:2] if "|" in role else ("Razzle 🐯 · Chief of Staff", "razzle")
            bubbles.append(
                f'<article class="war-msg {escape(tone)}"><p class="war-who">{escape(staff_lbl)}</p>'
                f'<p class="war-text">{escape(m.get("body") or "")}</p></article>'
            )

    quick_prompts = [
        ("Audit portfolio", "Audit my portfolio and title odds"),
        ("Trade pressure", "Who is desperate to trade and what targets are mispriced?"),
        ("Injury check", "Check my roster injury exposure"),
        ("Gibbs vs Bijan", "Compare Jahmyr Gibbs vs Bijan Robinson"),
        ("Precedent trades", "Show in-league precedent trades"),
    ]
    quick_html = "".join(
        f'<button type="submit" name="question" value="{escape(q)}" class="war-quick-chip">{escape(lbl)}</button>'
        for lbl, q in quick_prompts
    )
    clear_btn = (
        '<form method="post" action="/war-room/clear" style="margin:0;"><button type="submit" class="war-clear-btn">Clear</button></form>'
        if history
        else ""
    )

    sub = f"{league_name} in context · 6 specialists on the floor" if league_name else "6 specialists on the floor · live valuation desk"
    return f"""
<div class="war-console">
  <div class="war-console-header">
    <div class="war-head-top">
      <div>
        <p class="war-phone-title" style="text-align:left;margin:0;">War Room · Film Desk</p>
        <p class="war-phone-sub" style="text-align:left;margin:2px 0 0;">{escape(sub)}</p>
      </div>
      {clear_btn}
    </div>
    <div class="staff-bar">{roster_pills}</div>
  </div>
  <div class="war-thread" role="log" aria-live="polite">
    {''.join(bubbles)}
  </div>
  <form method="post" action="/war-room" class="war-quick-bar">
    {quick_html}
  </form>
  <form method="post" action="/war-room" class="war-compose-bar">
    <input type="text" name="question" class="war-compose-input" placeholder="Ask Razzle's staff (e.g. 'Compare Chase vs JSN' or 'Audit my roster')…" autocomplete="off" required>
    <button type="submit" class="primary btn-sm">Send</button>
  </form>
</div>
"""
