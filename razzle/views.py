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


def _tip(key: str, label: str = "") -> str:
    try:
        from razzle.glossary import glossary_tip
        return glossary_tip(key, label)
    except Exception:
        btn = f'<button type="button" class="gl-tip-btn" data-glossary="{key}" aria-label="Explain {label or key}">?</button>'
        return f'<span class="gl-tip-wrap">{label} {btn}</span>' if label else btn


def _ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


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
            f'<div class="lever-top"><span class="lever-title">{_tip(key, escape(title))}</span>'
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

    # Compact 1-line Soundbank quick-switch bar right on Home (hide Dynasty-only presets in Redraft)
    redraft_keys = ("baseline", "fade_tds", "konami_spikes", "floor_machine")
    preset_items = (
        [(k, THESIS_PRESETS[k]) for k in redraft_keys if k in THESIS_PRESETS]
        if not sc.is_dynasty
        else list(THESIS_PRESETS.items())[:6]
    )
    quick_presets = "".join(
        f'<button type="submit" name="preset" value="{escape(k)}" class="preset-chip{" on" if thesis.name == p.name else ""}">'
        f"{escape(p.name)}</button>"
        for k, p in preset_items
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
        my_rank = next((i for i, t in enumerate(teams, start=1) if t["roster_id"] == my["roster_id"]), 1)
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

        # Plain-English 1-line verdict
        sens_raw = my.get("sensitivity") or []
        sens_rows: list[dict[str, Any]] = []
        if isinstance(sens_raw, list):
            sens_rows = [r for r in sens_raw if isinstance(r, dict)]
        elif isinstance(sens_raw, dict):
            for k, v in sens_raw.items():
                if isinstance(v, dict):
                    sens_rows.append({"label": v.get("label") or k, **v})
        plus5 = next((r for r in sens_rows if "+5" in str(r.get("label") or "") or float(r.get("deltaPpg") or 0) == 5.0), None)
        if my["playoffPct"] >= 90.0:
            lever_hint = "you're in the driver's seat — protect weekly floor and peak for Weeks 15–17."
        elif plus5 and (float(plus5.get("playoffPct") or 0) - my["playoffPct"]) >= 3.0:
            p5_gain = float(plus5.get("playoffPct") or 0) - my["playoffPct"]
            lever_hint = f"your biggest lever is starter PPG (+5 PPG lifts playoff odds by +{p5_gain:.1f}pp)."
        elif my["playoffPct"] < 40.0 and sc.is_dynasty:
            lever_hint = "prioritize young core equity, picks, and mispriced targets over short-term rentals."
        else:
            lever_hint = "your biggest lever is adding starter PPG before the playoff lock."
        verdict_line = (
            f"{my['label']} sits {_ordinal(my_rank)} at {my['record']} with "
            f"{my['playoffPct']:.1f}% playoff odds — {lever_hint}"
        )

        # Collapsible "Show the Math & What Changes Your Odds"
        starters = my.get("optStarters") or []
        sum_ppg = sum(float(s.get("ppg") or 0.0) for s in starters)
        calc_sd = (max(16.0, sum(float(s.get("sd") or 0.0) ** 2 for s in starters))) ** 0.5
        starter_chips = " · ".join(
            f'{escape(s.get("slot") or s.get("pos") or "")} {escape(s.get("name") or "")} ({float(s.get("ppg") or 0):.1f})'
            for s in starters
        )

        odds_math = league_intel.get("oddsMath") or {}
        mc_draws = int(odds_math.get("draws") or league_intel.get("draws") or 2000)
        mc_rem_wks = odds_math.get("remainingWeeks")
        mc_rem_str = f"{mc_rem_wks} reg wks left" if mc_rem_wks is not None else "remaining schedule"
        mc_mode = "H2H + League Median" if sc.league_average_match else "Head-to-Head"
        mc_reseed = "Dynamic re-seed" if sc.playoff_seed_type == 1 else "Fixed bracket"
        mc_med_note = odds_math.get("medianExplainer") or (
            "Each week awards 1 H2H win + 1 League Median win (2 games/wk)."
            if sc.league_average_match
            else "Standard 1 H2H game per week through the regular season."
        )

        # Normalize 4 sensitivity tiles (-5 PPG, Current, +5 PPG, +10 PPG)
        if not sens_rows:
            sens_rows = [
                {"label": "−5 PPG", "deltaPpg": -5, "playoffPct": max(0.0, my["playoffPct"] - 10.0), "titlePct": max(0.0, my["titlePct"] - 3.0)},
                {"label": "Current", "deltaPpg": 0, "playoffPct": my["playoffPct"], "titlePct": my["titlePct"], "isCurrent": True},
                {"label": "+5 PPG", "deltaPpg": 5, "playoffPct": min(100.0, my["playoffPct"] + 8.0), "titlePct": min(100.0, my["titlePct"] + 3.5)},
                {"label": "+10 PPG", "deltaPpg": 10, "playoffPct": min(100.0, my["playoffPct"] + 14.0), "titlePct": min(100.0, my["titlePct"] + 7.5)},
            ]
        else:
            has_cur = any(bool(r.get("isCurrent")) or float(r.get("deltaPpg") or 0) == 0.0 for r in sens_rows)
            if not has_cur:
                sens_rows = list(sens_rows) + [{"label": "Current", "deltaPpg": 0, "playoffPct": my["playoffPct"], "titlePct": my["titlePct"], "isCurrent": True}]
            sens_rows = sorted(sens_rows, key=lambda r: float(r.get("deltaPpg") or 0.0))

        sens_cards_html = ""
        for sr in sens_rows:
            is_cur = bool(sr.get("isCurrent")) or abs(float(sr.get("deltaPpg") or 0.0)) < 1e-6
            lbl = sr.get("label") or ("Current" if is_cur else f"{float(sr.get('deltaPpg') or 0):+.0f} PPG")
            po = float(sr.get("playoffPct") or 0.0)
            ti = float(sr.get("titlePct") or 0.0)
            d_po = po - my["playoffPct"]
            d_ti = ti - my["titlePct"]
            d_note = "Baseline" if is_cur else f"PO {d_po:+.1f}pp · Title {d_ti:+.1f}pp"
            sens_cards_html += (
                f'<div class="math-sens-card{" is-current" if is_cur else ""}">'
                f'<span class="math-sens-lbl">{escape(lbl)}</span>'
                f'<strong class="math-sens-main">Playoffs {po:.1f}%</strong>'
                f'<span class="math-sens-sub">Title {ti:.1f}% · {escape(d_note)}</span>'
                f'</div>'
            )

        pb = my.get("pressureBreakdown") or {}
        if pb:
            pb_formula = pb.get("formula") or (
                f"Bubble ({pb.get('bubblePts', 0)}) + Activity ({pb.get('activityPts', 0)}) + "
                f"Window ({pb.get('windowPts', 0)}) = {pb.get('total', my['pressure'])} / 100"
            )
        else:
            pb_formula = f"Trade Pressure = {my['pressure']} / 100 ({my['pressureTier']})"

        p_intr = my.get("playerIntrinsic", my["intrinsicValue"] - my["picksValue"])
        lineup_mu_disp = float(my["weeklyMu"])
        lineup_sd_disp = float(my["weeklySd"])
        math_drawer_html = f"""
  <details class="math-disclosure" style="margin-top:14px;">
    <summary>Show the Math &amp; What Changes Your Odds <span class="math-summary-meta">Lineup {lineup_mu_disp:.1f} · {mc_draws:,} sims · Pressure {my['pressure']}/100</span></summary>
    <div class="math-body">
      <div class="math-step">
        <div class="math-step-head">
          <span class="math-step-num">01</span>
          <span class="math-step-title">Optimal Lineup Sum {_tip('optimal_lineup')}</span>
          <span class="math-step-out">{lineup_mu_disp:.1f} ± {lineup_sd_disp:.1f} PPG</span>
        </div>
        <div class="math-formula-bar">Σ Active Starter PPG = {sum_ppg:.2f} (Lineup {lineup_mu_disp:.1f}) · Weekly σ = √(Σ σ²) = ±{calc_sd:.2f}</div>
        <p class="meta-sm" style="margin:6px 0 0;">{starter_chips}</p>
      </div>
      <div class="math-step">
        <div class="math-step-head">
          <span class="math-step-num">02</span>
          <span class="math-step-title">Monte Carlo Odds &amp; What Changes Your Calculus {_tip('monte_carlo')}</span>
          <span class="math-step-out">{mc_draws:,} draws · {escape(mc_mode)}</span>
        </div>
        <div class="math-formula-bar">{escape(mc_mode)} · {escape(mc_rem_str)} · Top {int(sc.playoff_teams)} make playoffs · {escape(mc_reseed)}</div>
        <p class="meta-sm" style="margin:6px 0 8px;">{escape(mc_med_note)}</p>
        <div class="math-sensitivity-strip">{sens_cards_html}</div>
      </div>
      <div class="math-step">
        <div class="math-step-head">
          <span class="math-step-num">03</span>
          <span class="math-step-title">Roster Value &amp; Trade Pressure {_tip('trade_pressure')}</span>
          <span class="math-step-out">{_fmt_i(my['intrinsicValue'])} Eq · P{my['pressure']}</span>
        </div>
        <div class="math-formula-bar">Players ({_fmt_i(p_intr)}) + Picks ({_fmt_i(my['picksValue'])}) = {_fmt_i(my['intrinsicValue'])} · Pressure: {escape(pb_formula)}</div>
      </div>
    </div>
  </details>
"""

        kpi4_lbl = _tip("cost", "27–28 Picks") if sc.is_dynasty else _tip("optimal_lineup", "Points For")
        kpi4_val = _fmt_i(my["picksValue"]) if sc.is_dynasty else f"{my['pf']:,.1f}"
        hero_html = f"""
<section class="cockpit-hero card stripe-green">
  <p class="kicker" style="margin:0 0 6px;">{escape(league_intel['leagueName'])} · {escape(sc.format_badge)}</p>
  <p class="hero-verdict">{escape(verdict_line)}</p>
  <div class="hero-rail">
    <div class="hero-main-stat">
      <div class="hero-inline">
        <span class="hero-num-sm">{my['titlePct']:.1f}<small>%</small></span>
        <div class="hero-sub">
          <strong>{escape(my['label'])}</strong> ({escape(my['record'])}{split_txt}) {_tip('monte_carlo')}<br>
          Playoffs <strong>{my['playoffPct']:.1f}%</strong> · Exp <strong>{my['expWins']:.1f} W</strong> · Lineup <strong>{my['weeklyMu']:.1f} ± {my['weeklySd']:.1f}</strong>{live_line}
        </div>
      </div>
    </div>
    <div class="kpi-rail">
      <div class="kpi-mini"><span class="label">{_tip('equity_scale', 'Roster Value')}</span><span class="value">{_fmt_i(my['intrinsicValue'])}</span></div>
      <div class="kpi-mini"><span class="label">{_tip('market', 'Market Value')}</span><span class="value">{_fmt_i(my['marketValue'])}</span></div>
      <div class="kpi-mini"><span class="label">{_tip('market_edge', 'Model Edge')}</span><span class="value {edge_cls}">{my['netEdge']:+,}</span></div>
      <div class="kpi-mini"><span class="label">{kpi4_lbl}</span><span class="value">{kpi4_val}</span></div>
    </div>
  </div>
  {f'<div class="flag-strip">{flag_cards}</div>' if flag_cards else ''}
  {math_drawer_html}
</section>
"""

        # "This Week's Matchup & Start/Sit Audit" card (A4)
        matchup_html = ""
        audit = league_intel.get("weeklyAudit")
        if isinstance(audit, dict) and audit.get("week"):
            swaps = audit.get("swaps") or []
            alerts = audit.get("alerts") or []
            pts_left = float(audit.get("pointsLeftOnBench") or 0.0)
            has_swaps = bool(swaps) or pts_left >= 1.0
            opp_lbl = audit.get("opponentLabel") or "Bye / Open"
            wk_num = int(audit["week"])
            win_p = float(audit.get("winProbPct") or 50.0)
            med_p = audit.get("medianBeatPct")
            my_act_proj = float(audit.get("myActualProj") or my["weeklyMu"])
            my_opt_proj = float(audit.get("myOptimalProj") or my["weeklyMu"])
            opp_proj = float(audit.get("oppProj") or 0.0)
            my_live_pts = float(audit.get("myActualPts") or 0.0)
            opp_live_pts = float(audit.get("oppActualPts") or 0.0)
            is_live_wk = bool(audit.get("isLive"))

            prob_pills = f'<span class="matchup-prob-pill">Win {win_p:.0f}%</span>'
            if sc.league_average_match and med_p is not None:
                prob_pills += f'<span class="matchup-prob-pill">Beat Median {float(med_p):.0f}%</span>'

            if swaps:
                s_items = []
                for sw in swaps[:4]:
                    urg = str(sw.get("starterInjury") or "").lower() in ("out", "ir", "pup", "doubtful", "questionable", "season-ending ir")
                    b_link = f'<a href="/player?gsis={urllib.parse.quote(sw["benchGsis"])}"><strong>{escape(sw["benchName"])}</strong></a>' if sw.get("benchGsis") else f'<strong>{escape(sw["benchName"])}</strong>'
                    st_link = f'<a href="/player?gsis={urllib.parse.quote(sw["starterGsis"])}">{escape(sw["starterName"])}</a>' if sw.get("starterGsis") else escape(sw["starterName"])
                    inj_tag = f' <span class="ticker-inj">{escape(sw["starterInjury"])}</span>' if sw.get("starterInjury") else ""
                    s_items.append(
                        f'<div class="swap-alert-row{" is-urgent" if urg else ""}">'
                        f'<div class="swap-main">'
                        f'<span>Start {b_link} <span class="pos {escape(sw["benchPos"])}">{escape(sw["benchPos"])}</span> over {st_link} ({escape(sw["starterSlot"])}){inj_tag}</span>'
                        f'<span class="swap-reason">{escape(sw.get("reason") or "")}</span>'
                        f'</div>'
                        f'<span class="swap-gain-pill">+{float(sw.get("gainPpg") or 0):.1f} PPG</span>'
                        f'</div>'
                    )
                swap_rows_html = '<div class="swap-alert-list">' + "".join(s_items) + "</div>"
            else:
                clean_msg = alerts[0] if alerts else "Optimal lineup locked — your active starters match Razzle's highest projected lineup."
                swap_rows_html = f'<p class="meta-sm" style="margin:10px 0 0;">✓ {escape(clean_msg)}</p>'

            alerts_math = "".join(f"<li>{escape(al)}</li>" for al in alerts)
            live_sub = f"Live {my_live_pts:.1f} · Proj {my_act_proj:.1f}" if is_live_wk and my_live_pts > 0 else f"Optimal {my_opt_proj:.1f} PPG"
            opp_sub = f"Live {opp_live_pts:.1f} · Proj {opp_proj:.1f}" if is_live_wk and opp_live_pts > 0 else escape(opp_lbl)
            bench_val = f"+{pts_left:.1f} PPG" if pts_left >= 0.5 else "0.0 · Set ✓"
            matchup_html = f"""
<section class="matchup-audit-card card {'has-swaps' if has_swaps else 'is-clean'}">
  <div class="matchup-head">
    <div>
      <p class="kicker" style="margin:0;">This Week's Matchup &amp; Start/Sit Audit {_tip('start_sit_audit')}</p>
      <h3 style="margin:4px 0 0;">Week {wk_num} · {escape(my['label'])} vs {escape(opp_lbl)}</h3>
    </div>
    <div class="matchup-probs">{prob_pills}</div>
  </div>
  <div class="matchup-score-rail">
    <div class="matchup-score-box">
      <span class="label">Your Active Proj</span>
      <strong class="value">{my_act_proj:.1f}</strong>
      <span class="meta-sm">{live_sub}</span>
    </div>
    <div class="matchup-score-box">
      <span class="label">Opponent Proj</span>
      <strong class="value">{opp_proj:.1f}</strong>
      <span class="meta-sm">{opp_sub}</span>
    </div>
    <div class="matchup-score-box">
      <span class="label">Points Left on Bench</span>
      <strong class="value{' edge-down' if pts_left >= 1.5 else ' edge-up'}">{bench_val}</strong>
      <span class="meta-sm">{len(swaps)} swap{'s' if len(swaps) != 1 else ''} flagged</span>
    </div>
  </div>
  {swap_rows_html}
  <details class="math-disclosure" style="margin-top:12px;">
    <summary>Show the Math · Matchup &amp; Start/Sit Check <span class="math-summary-meta">{my_act_proj:.1f} vs {opp_proj:.1f} · Win {win_p:.0f}%</span></summary>
    <div class="math-body">
      <div class="math-step">
        <div class="math-step-head">
          <span class="math-step-num">01</span>
          <span class="math-step-title">Actual Starters vs Razzle Optimal</span>
          <span class="math-step-out">Gap {pts_left:+.1f} PPG</span>
        </div>
        <div class="math-formula-bar">Optimal ({my_opt_proj:.1f}) − Active Starters ({my_act_proj:.1f}) = {pts_left:.1f} PPG left on bench</div>
        {f'<ul class="meta-sm" style="margin:6px 0 0;padding-left:18px;">{alerts_math}</ul>' if alerts_math else ''}
      </div>
    </div>
  </details>
</section>
"""
        hero_html = hero_html + matchup_html

    # Tab 1: Lean, Scannable 7-Column Standings Table (row click inspects Roster & Math)
    ledger_rows = []
    for idx, t in enumerate(teams, start=1):
        mine_cls = " mine" if t["isMine"] else ""
        rec_cell = f'<strong>{escape(t["record"])}</strong>'
        if sc.league_average_match and t.get("h2hRecord") and t.get("medianRecord"):
            rec_cell += f'<br><span class="meta-sm">{escape(t["h2hRecord"])} H2H · {escape(t["medianRecord"])} Med</span>'
        ledger_rows.append(
            f'<tr class="{mine_cls.strip()} is-clickable clickable-team-row" data-inspect-team="{t["roster_id"]}" title="Click to inspect {escape(t["label"])} roster &amp; math">'
            f'<td class="rank">{idx}</td>'
            f'<td class="team"><strong>{escape(t["label"])}</strong> <span class="arch-tag">{escape(t["archetype"])}</span> '
            f'<button type="button" class="link-chip btn-quiet-xs" data-compare-team="{t["roster_id"]}">Compare</button></td>'
            f'<td class="num nowrap">{rec_cell}</td>'
            f'<td class="num">{t["playoffPct"]:.1f}%</td>'
            f'<td class="num"><strong>{t["titlePct"]:.1f}%</strong></td>'
            f'<td class="num">{t["weeklyMu"]:.1f}</td>'
            f'<td class="num"><strong>{_fmt_i(t["intrinsicValue"])}</strong></td>'
            "</tr>"
        )
    tab_ledger = f"""
<div id="tab-ledger" data-tab-panel="cockpit">
  <div class="standings-wrap">
    <table class="standings ledger-clean">
      <thead><tr>
        <th class="rank">#</th>
        <th>Team</th>
        <th class="num">Record</th>
        <th class="num">{_tip('playoff_reseed', 'Playoff %')}</th>
        <th class="num">{_tip('monte_carlo', 'Title %')}</th>
        <th class="num">{_tip('optimal_lineup', 'Lineup Proj')}</th>
        <th class="num">{_tip('equity_scale', 'Roster Value')}</th>
      </tr></thead>
      <tbody>{''.join(ledger_rows)}</tbody>
    </table>
  </div>
  <p class="meta-sm" style="margin:10px 0 0;">Click any team row to inspect their exact starter sum and full roster breakdown, or click <strong>Compare</strong> to view side-by-side.</p>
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

    # Tab 3: Mispriced Trade Targets (routes directly into League Lab with pre-staged move!)
    my_rid_q = int(my["roster_id"]) if my else 0
    t_rows = "".join(
        f'<tr>'
        f'<td><span class="pos {escape(t["pos"])}">{escape(t["pos"])}</span> '
        f'<a href="/player?gsis={urllib.parse.quote(t["gsisId"])}"><strong>{escape(t["player"])}</strong></a></td>'
        f'<td>{escape(t["owner"])} <span class="arch-tag">{escape(t["ownerArchetype"])} · P{t["ownerPressure"]}</span></td>'
        f'<td class="num"><strong>{_fmt_i(t["intrinsic"])}</strong></td>'
        f'<td class="num">{_fmt_i(t["market"])}</td>'
        f'<td class="num"><span class="edge-pill edge-pos">{t["edgePct"]:+.1f}%</span></td>'
        f'<td class="num"><a class="btn-export" href="/league-lab?a={my_rid_q}&b={t["ownerRid"]}&stage={urllib.parse.quote(t["gsisId"])}:{t["ownerRid"]}:{my_rid_q}">Simulate in Lab →</a></td>'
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
                "pressureBreakdown": t.get("pressureBreakdown") or {},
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
            ("Income (Your DCF)", "dcf", ta["income"], tb["income"], trade_eval["deltaIncome"]),
            ("Peer Comps", "comps", ta["comps"], tb["comps"], trade_eval["deltaComps"]),
            ("Precedent Trades", "market", ta["precedent"], tb["precedent"], trade_eval["deltaPrecedent"]),
            ("Cost (Draft Cap)", "cost", ta["cost"], tb["cost"], trade_eval["deltaCost"]),
        ]
        p_tr = "".join(
            f"<tr><th>{_tip(gkey, escape(lbl))}</th><td class='num'>{a:,}</td><td class='num'>{b:,}</td>"
            f"<td class='num'><span class='edge-pill {'edge-pos' if d > 0 else ('edge-neg' if d < 0 else 'edge-fair')}'>{d:+,}</span></td></tr>"
            for lbl, gkey, a, b, d in pillar_rows
        )
        side_a_sum = " + ".join(f"{x['name']} ({x['income']:,})" for x in trade_eval["sideA"]) or "0"
        side_b_sum = " + ".join(f"{x['name']} ({x['income']:,})" for x in trade_eval["sideB"]) or "0"
        d_inc = trade_eval["deltaIncome"]
        trade_winner = "Side B (Receive)" if d_inc > 0 else ("Side A (Send)" if d_inc < 0 else "Dead Even")
        trade_math = (
            f'<details class="math-disclosure" style="margin-top:12px;">'
            f'<summary>Show the Math · Package Sum <span class="math-summary-meta">{trade_winner} ({d_inc:+,} DCF)</span></summary>'
            f'<div class="math-body">'
            f'<div class="math-step">'
            f'<div class="math-step-head"><span class="math-step-num">01</span><span class="math-step-title">Side A vs Side B DCF Sum</span><span class="math-step-out">{d_inc:+,}</span></div>'
            f'<div class="math-formula-bar">Get B [{escape(side_b_sum)} = {tb["income"]:,}] − Send A [{escape(side_a_sum)} = {ta["income"]:,}] = {d_inc:+,}</div>'
            f'</div></div></details>'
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
  <p class="kicker">League Championship Odds Shift {_tip('monte_carlo')}</p>
  <table class="standings ledger-clean">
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
    <p class="kicker">4-Pillar Trade Valuation (Side B − Side A) {_tip('football_field')}</p>
    <table class="standings ledger-clean">
      <thead><tr><th>Pillar</th><th class="num">Send A</th><th class="num">Get B</th><th class="num">Net Edge</th></tr></thead>
      <tbody>{p_tr}</tbody>
    </table>
    {trade_math}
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
