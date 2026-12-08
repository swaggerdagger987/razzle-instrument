"""Interactive League Lab: Move players and draft picks freely across any team or waivers and re-run live Monte Carlo odds."""

from __future__ import annotations

import json
import urllib.parse
from typing import Any, Callable


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def _tip(key: str, label: str = "") -> str:
    try:
        from razzle.glossary import glossary_tip
        return glossary_tip(key, label)
    except Exception:
        btn = f'<button type="button" class="gl-tip-btn" data-glossary="{key}" aria-label="Explain {label or key}">?</button>'
        return f'<span class="gl-tip-wrap">{label} {btn}</span>' if label else btn


def render_league_lab_page(
    league_intel: dict[str, Any] | None,
    val_universe: dict[str, Any],
    thesis_summary: list[str],
    escape: Callable[[Any], str],
    *,
    query: dict[str, str] | None = None,
) -> str:
    """Render the interactive League Lab simulator (/league-lab)."""
    q = query or {}
    if not league_intel or not league_intel.get("teams"):
        return f"""
<section class="connect-hero-card card stripe-orange">
  <p class="connect-kicker">League Lab · Live Roster &amp; Playoff Simulator</p>
  <h1 class="connect-title">Connect Your Sleeper League</h1>
  <p class="connect-sub">
    Enter your Sleeper username — no account or password required. Move players, picks, and free agents between any rosters
    and watch Championship % update live. Active model: <strong>{escape(' · '.join(thesis_summary))}</strong>.
  </p>
  <form method="post" action="/guest/connect" class="connect-form-row">
    <input type="hidden" name="next" value="/league-lab">
    <label for="ll-connect-user" class="sr-only">Sleeper username</label>
    <input id="ll-connect-user" name="username" type="text" class="connect-input" autocomplete="off"
           placeholder="Your Sleeper username (e.g. leshk12)" required>
    <button type="submit" class="primary">Launch League Lab →</button>
  </form>
  <div class="connect-divider"><span>or test a live league in 1 click</span></div>
  <div class="connect-demos">
    <form method="post" action="/guest/connect">
      <input type="hidden" name="username" value="leshk12">
      <input type="hidden" name="next" value="/league-lab">
      <button type="submit" class="connect-demo-btn">
        <strong>TheRealNFL</strong>
        <span>Dynasty Median · leshk12</span>
      </button>
    </form>
    <form method="post" action="/guest/connect">
      <input type="hidden" name="username" value="gwyontanamobay">
      <input type="hidden" name="next" value="/league-lab">
      <button type="submit" class="connect-demo-btn">
        <strong>THE HIREMATH OPEN</strong>
        <span>Redraft 1QB · gwyontanamobay</span>
      </button>
    </form>
  </div>
</section>
"""

    sc = league_intel["scoring"]
    teams = league_intel["teams"]
    my_rid = int((league_intel.get("mine") or teams[0])["roster_id"])
    default_b = next((int(t["roster_id"]) for t in teams if int(t["roster_id"]) != my_rid), my_rid)
    try:
        sel_a = int(q["a"]) if q.get("a") else my_rid
    except (TypeError, ValueError):
        sel_a = my_rid
    try:
        sel_b = int(q["b"]) if q.get("b") else default_b
    except (TypeError, ValueError):
        sel_b = default_b

    rids = {int(t["roster_id"]) for t in teams}
    if sel_a not in rids:
        sel_a = my_rid
    if sel_b not in rids:
        sel_b = default_b

    compact_teams = []
    for t in teams:
        compact_teams.append(
            {
                "roster_id": int(t["roster_id"]),
                "label": t["label"],
                "isMine": bool(t["isMine"]),
                "record": t["record"],
                "h2hRecord": t.get("h2hRecord"),
                "medianRecord": t.get("medianRecord"),
                "pf": t["pf"],
                "archetype": t["archetype"],
                "pressure": t["pressure"],
                "pressureTier": t["pressureTier"],
                "beforeTitle": t["titlePct"],
                "afterTitle": t["titlePct"],
                "deltaTitle": 0.0,
                "beforePlayoff": t["playoffPct"],
                "afterPlayoff": t["playoffPct"],
                "deltaPlayoff": 0.0,
                "beforeBye": t.get("byePct", 0.0),
                "afterBye": t.get("byePct", 0.0),
                "deltaBye": 0.0,
                "beforeExpWins": t["expWins"],
                "afterExpWins": t["expWins"],
                "deltaExpWins": 0.0,
                "beforeMu": t["weeklyMu"],
                "afterMu": t["weeklyMu"],
                "deltaMu": 0.0,
                "beforeSd": t["weeklySd"],
                "afterSd": t["weeklySd"],
                "beforeIntrinsic": t["intrinsicValue"],
                "afterIntrinsic": t["intrinsicValue"],
                "deltaIntrinsic": 0,
                "beforeMarket": t["marketValue"],
                "afterMarket": t["marketValue"],
                "deltaMarket": 0,
                "playerIntrinsic": t.get("playerIntrinsic", t["intrinsicValue"] - t["picksValue"]),
                "playerMarket": t.get("playerMarket", t["marketValue"] - t["picksValue"]),
                "picksValue": t["picksValue"],
                "posIntrinsic": t.get("posIntrinsic", {}),
                "optStarters": t["optStarters"],
                "assets": t["assets"],
                "picks": t["picks"],
                "addedStarters": [],
                "droppedStarters": [],
                "touched": False,
            }
        )

    payload = {
        "leagueId": league_intel["leagueId"],
        "leagueName": league_intel["leagueName"],
        "formatBadge": sc.format_badge,
        "isDynasty": sc.is_dynasty,
        "leagueAverageMatch": sc.league_average_match,
        "startingSlots": dict(sc.starting_slots),
        "selA": sel_a,
        "selB": sel_b,
        "stageParam": str(q.get("stage") or ""),
        "shareParam": str(q.get("s") or ""),
        "teams": compact_teams,
        "verdict": [
            {
                "staff": "Razzle",
                "tone": "razzle",
                "body": "Move players, picks, or free agents between any rosters below to simulate Championship % and exact lineup math.",
            }
        ],
    }

    lg_name = str(league_intel.get("leagueName") or "")
    is_real_nfl = "realnfl" in lg_name.lower()
    is_hiremath = "hiremath" in lg_name.lower()
    quick_league_switch = f"""
      <div class="ll-league-switch" aria-label="Quick switch demo league">
        <form method="post" action="/guest/connect" style="margin:0;">
          <input type="hidden" name="username" value="leshk12">
          <input type="hidden" name="next" value="/league-lab">
          <button type="submit" class="preset-chip{' on' if is_real_nfl else ''}">TheRealNFL</button>
        </form>
        <form method="post" action="/guest/connect" style="margin:0;">
          <input type="hidden" name="username" value="gwyontanamobay">
          <input type="hidden" name="next" value="/league-lab">
          <button type="submit" class="preset-chip{' on' if is_hiremath else ''}">THE HIREMATH OPEN</button>
        </form>
      </div>
"""

    return f"""
<script type="application/json" id="rz-league-lab-state">{_safe_json_for_script(payload)}</script>
<div class="home-layout" id="rz-league-lab-root">
  <section class="card stripe-orange">
    <div class="desk-head">
      <div>
        <p class="kicker" style="margin:0;">{escape(lg_name)} · {escape(sc.format_badge)}</p>
        <h2 style="margin:2px 0 4px;">League Lab · Live Roster &amp; Standings Simulator {_tip('monte_carlo')}</h2>
        <p class="sheet-note" style="margin:0;">
          Thesis: <strong>{escape(' · '.join(thesis_summary))}</strong> ·
          <a href="#" data-open-drawer>Tune 8 Levers ⚙</a> ·
          <a href="/home">← Back to My League</a>
        </p>
      </div>
      <div class="ll-toolbar">
        {quick_league_switch}
        <span class="ll-status-pill" id="ll-sim-status">Baseline · {int(league_intel.get('draws') or 2000):,} Monte Carlo draws</span>
        <button type="button" class="btn-export" id="ll-undo-btn" disabled>Undo</button>
        <button type="button" class="btn-export" id="ll-reset-btn" disabled>Reset</button>
      </div>
    </div>

    <div class="ll-strip-wrap">
      <p class="group-label" style="margin:10px 0 6px;">Before → After League Impact · Click any team to load into <strong id="ll-target-label">Side A</strong></p>
      <div class="ll-standings-strip" id="ll-standings-strip"></div>
    </div>
  </section>

  <section class="card" id="ll-moves-card">
    <div class="desk-head">
      <p class="kicker" style="margin:0;">Staged Scenario Moves &amp; Front-Office Read</p>
      <div class="ll-side-target-tabs">
        <span class="meta-sm">Clicking strip loads:</span>
        <button type="button" class="preset-chip on" data-ll-target="A">Side A</button>
        <button type="button" class="preset-chip" data-ll-target="B">Side B</button>
        <button type="button" class="btn-export" id="ll-swap-sides">⇄ Swap Sides</button>
      </div>
    </div>
    <div class="ll-moves-row" id="ll-moves-row">
      <span class="meta-sm">No moves staged yet. Click <strong>Send →</strong>, pick a destination team, drop to waivers, or search a Free Agent below.</span>
    </div>
    <div class="share-action-bar" style="margin-top:10px;">
      <button type="button" class="share-btn primary-subtle" id="ll-copy-link">Copy Share Link</button>
      <button type="button" class="share-btn" id="ll-copy-md">Copy Reddit Table</button>
      <button type="button" class="share-btn" id="ll-save-png">Save 2x PNG</button>
    </div>
    <div class="staff-notes-grid" id="ll-verdict-grid" style="margin-top:10px;"></div>
  </section>

  <div class="ll-workbench" id="ll-workbench">
    <section class="card stripe-green ll-panel" id="ll-panel-A"></section>
    <section class="card stripe-orange ll-panel" id="ll-panel-B"></section>
  </div>
</div>
"""
