"""Comparison Lab: Reddit-ready Spider/Radar, Football Field head-to-head, and Scatter Plot instruments."""

from __future__ import annotations

import math
from typing import Any, Callable
import urllib.parse

RADAR_AXES = (
    ("production", "Production"),
    ("volume", "Volume"),
    ("efficiency", "Efficiency"),
    ("consistency", "Floor"),
    ("ageRunway", "Age Runway"),
    ("draftCapital", "Draft Capital"),
)

SCATTER_METRICS = {
    "marketValue": ("Precedent Market Value", 0),
    "intrinsicValue": ("Intrinsic DCF Value", 0),
    "thesisPpg": ("Projected PPG", 1),
    "weeklySd": ("Weekly Volatility (σ)", 1),
    "volPg": ("Opportunity / Game", 1),
    "effIdx": ("Efficiency Index", 2),
    "age": ("Age", 1),
    "leverageScore": ("Empirical Leverage", 0),
}


def _find_player(val_universe: dict[str, Any], gsis_or_name: str, fallback_names: tuple[str, ...]) -> dict[str, Any] | None:
    players = val_universe.get("players") or {}
    if gsis_or_name and gsis_or_name in players:
        return players[gsis_or_name]
    if gsis_or_name:
        low = gsis_or_name.strip().lower()
        for p in players.values():
            if (p.get("name") or "").lower() == low:
                return p
    for fb in fallback_names:
        low = fb.lower()
        for p in players.values():
            if (p.get("name") or "").lower() == low:
                return p
    ranked = sorted(players.values(), key=lambda x: -x["intrinsicValue"])
    return ranked[0] if ranked else None


def render_spider_svg(p1: dict[str, Any], p2: dict[str, Any], escape: Callable[[Any], str]) -> str:
    """Render chunky comic-strip 6-axis Spider/Radar chart comparing two players."""
    w, h_svg = 560, 410
    cx, cy, r_max = 280.0, 212.0, 128.0
    n = len(RADAR_AXES)

    def pt(idx: int, pct: float) -> tuple[float, float]:
        ang = -math.pi / 2.0 + (2.0 * math.pi * idx / n)
        r = r_max * max(0.05, min(1.0, float(pct) / 100.0))
        return cx + r * math.cos(ang), cy + r * math.sin(ang)

    rings = []
    for lvl in (25, 50, 75, 100):
        pts = " ".join(f"{pt(i, lvl)[0]:.1f},{pt(i, lvl)[1]:.1f}" for i in range(n))
        rings.append(
            f'<polygon points="{pts}" fill="none" stroke="#c4b5a5" '
            f'stroke-width="{2 if lvl == 100 else 1}" stroke-dasharray="{"" if lvl == 100 else "4 4"}"/>'
        )

    spokes = []
    labels = []
    r1 = p1.get("radar") or {}
    r2 = p2.get("radar") or {}
    biggest_gap = ("", 0)
    for i, (key, lbl) in enumerate(RADAR_AXES):
        x_end, y_end = pt(i, 100)
        spokes.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="#c4b5a5" stroke-width="1.2"/>')
        lx, ly = pt(i, 120)
        v1 = int(r1.get(key, 50))
        v2 = int(r2.get(key, 50))
        if abs(v1 - v2) > abs(biggest_gap[1]):
            biggest_gap = (lbl, v1 - v2)
        anchor = "middle"
        if lx < cx - 28:
            anchor = "end"
        elif lx > cx + 28:
            anchor = "start"
        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="Space Mono, monospace" '
            f'font-size="11" font-weight="700" fill="#2d1f14">{escape(lbl)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 13:.1f}" text-anchor="{anchor}" font-family="Space Mono, monospace" '
            f'font-size="10" fill="#5c4a3d">P{v1} vs P{v2}</text>'
        )

    poly1 = " ".join(f"{pt(i, r1.get(k, 50))[0]:.1f},{pt(i, r1.get(k, 50))[1]:.1f}" for i, (k, _) in enumerate(RADAR_AXES))
    poly2 = " ".join(f"{pt(i, r2.get(k, 50))[0]:.1f},{pt(i, r2.get(k, 50))[1]:.1f}" for i, (k, _) in enumerate(RADAR_AXES))
    dots1 = "".join(
        f'<circle cx="{pt(i, r1.get(k, 50))[0]:.1f}" cy="{pt(i, r1.get(k, 50))[1]:.1f}" r="4.5" fill="#d97757" stroke="#2d1f14" stroke-width="2"/>'
        for i, (k, _) in enumerate(RADAR_AXES)
    )
    dots2 = "".join(
        f'<circle cx="{pt(i, r2.get(k, 50))[0]:.1f}" cy="{pt(i, r2.get(k, 50))[1]:.1f}" r="4.5" fill="#5b7fff" stroke="#2d1f14" stroke-width="2"/>'
        for i, (k, _) in enumerate(RADAR_AXES)
    )

    gap_lbl, gap_val = biggest_gap
    leader = p1["name"] if gap_val >= 0 else p2["name"]
    note = (
        f"Biggest separation: {gap_lbl} ({leader} +{abs(gap_val)} pct pts)"
        if abs(gap_val) >= 4
        else f"{p1['name']} & {p2['name']} grade neck-and-neck across all 6 axes"
    )

    return f"""
<div class="chart-wrap">
<svg id="lab-spider-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h_svg}" class="tear-chart" role="img" aria-label="Head-to-head player spider comparison">
  <rect x="0" y="0" width="{w}" height="{h_svg}" fill="#f7efe5" rx="10"/>
  <text x="18" y="26" font-family="Luckiest Guy, sans-serif" font-size="18" fill="#2d1f14">{escape(p1['name'])} vs {escape(p2['name'])}</text>
  <text x="18" y="45" font-family="Caveat, cursive" font-size="17" fill="#5c4a3d">{escape(note)}</text>
  <rect x="355" y="12" width="12" height="12" rx="2" fill="#d97757" stroke="#2d1f14" stroke-width="1.5"/>
  <text x="373" y="22" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(p1['name'][:18])}</text>
  <rect x="355" y="30" width="12" height="12" rx="2" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.5"/>
  <text x="373" y="40" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(p2['name'][:18])}</text>
  {''.join(rings)}
  {''.join(spokes)}
  <polygon points="{poly1}" fill="#d97757" fill-opacity="0.30" stroke="#d97757" stroke-width="3"/>
  <polygon points="{poly2}" fill="#5b7fff" fill-opacity="0.28" stroke="#5b7fff" stroke-width="3"/>
  {dots1}{dots2}
  {''.join(labels)}
  <text x="{w - 14}" y="{h_svg - 10}" text-anchor="end" font-family="Caveat, cursive" font-size="15" fill="#8a7565">razzle.lol · positional percentiles</text>
</svg>
<div class="chart-actions">
  <button type="button" class="btn-export" data-export-svg="lab-spider-svg" data-export-name="razzle-spider-{escape(p1['name'].lower().replace(' ', '-'))}-vs-{escape(p2['name'].lower().replace(' ', '-'))}">Save PNG (Reddit-ready)</button>
</div>
</div>
"""


def render_scatter_svg(
    val_universe: dict[str, Any],
    *,
    pos_filter: str,
    x_key: str,
    y_key: str,
    highlight_ids: set[str],
    escape: Callable[[Any], str],
) -> str:
    """Render chunky comic-strip Scatter Plot with fair-value diagonal when comparing Market vs DCF."""
    pos_colors = {"QB": "#5b7fff", "RB": "#2ec4b6", "WR": "#d97757", "TE": "#8b5cf6"}
    w, h_svg = 720, 410
    pad_l, pad_r, pad_t, pad_b = 64, 28, 48, 50

    def get_metric(p: dict[str, Any], key: str) -> float | None:
        if key == "leverageScore":
            return float((p.get("leverage") or {}).get("score") or 0)
        val = p.get(key)
        return float(val) if val is not None else None

    pts = []
    for p in (val_universe.get("players") or {}).values():
        if pos_filter != "ALL" and p.get("pos") != pos_filter:
            continue
        if (p.get("intrinsicValue") or 0) < 1200 and p["gsisId"] not in highlight_ids:
            continue
        xv = get_metric(p, x_key)
        yv = get_metric(p, y_key)
        if xv is None or yv is None:
            continue
        pts.append((p, xv, yv))

    if not pts:
        return '<p class="sheet-empty">No players match this scatter filter.</p>'

    # Keep top 85 by intrinsic value + highlighted players so chart stays crisp & uncluttered
    pts.sort(key=lambda item: (item[0]["gsisId"] in highlight_ids, item[0]["intrinsicValue"]), reverse=True)
    pts = pts[:90]

    xs = [x for _, x, _ in pts]
    ys = [y for _, _, y in pts]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    if x_key == "marketValue" and y_key == "intrinsicValue":
        lo = min(x_min, y_min) * 0.92
        hi = max(x_max, y_max) * 1.06
        x_min = y_min = max(0.0, lo)
        x_max = y_max = max(2000.0, hi)
    else:
        dx = max(1.0, (x_max - x_min) * 0.08)
        dy = max(1.0, (y_max - y_min) * 0.08)
        x_min = max(0.0, x_min - dx)
        x_max = x_max + dx
        y_min = max(0.0, y_min - dy)
        y_max = y_max + dy

    def sx(v: float) -> float:
        return pad_l + (w - pad_l - pad_r) * (v - x_min) / max(1e-6, x_max - x_min)

    def sy(v: float) -> float:
        return pad_t + (h_svg - pad_t - pad_b) * (1.0 - (v - y_min) / max(1e-6, y_max - y_min))

    grid = []
    for i in range(5):
        frac = i / 4.0
        yv = y_min + frac * (y_max - y_min)
        gy = sy(yv)
        grid.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{w - pad_r}" y2="{gy:.1f}" stroke="#c4b5a5" stroke-width="1" stroke-dasharray="3 4"/>'
            f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" text-anchor="end" font-family="Space Mono, monospace" font-size="10" fill="#5c4a3d">{yv:,.0f}</text>'
        )
        xv = x_min + frac * (x_max - x_min)
        gx = sx(xv)
        grid.append(
            f'<text x="{gx:.1f}" y="{h_svg - pad_b + 16}" text-anchor="middle" font-family="Space Mono, monospace" font-size="10" fill="#5c4a3d">{xv:,.0f}</text>'
        )

    diag = ""
    if x_key == "marketValue" and y_key == "intrinsicValue":
        diag = (
            f'<line x1="{sx(x_min):.1f}" y1="{sy(x_min):.1f}" x2="{sx(x_max):.1f}" y2="{sy(x_max):.1f}" '
            'stroke="#2d1f14" stroke-width="2" stroke-dasharray="6 4" opacity="0.65"/>'
            f'<text x="{pad_l + 12}" y="{pad_t + 16}" font-family="Caveat, cursive" font-size="16" fill="#1e8a7f">▲ Above line = Market Discount under your thesis</text>'
            f'<text x="{w - pad_r - 8}" y="{h_svg - pad_b - 10}" text-anchor="end" font-family="Caveat, cursive" font-size="16" fill="#c12734">▼ Below line = Market Premium</text>'
        )

    # Label top outliers + highlighted players
    label_ids = set(highlight_ids)
    for p, _, _ in pts[:7]:
        label_ids.add(p["gsisId"])
    if x_key == "marketValue" and y_key == "intrinsicValue":
        by_edge = sorted(pts, key=lambda item: abs((item[0].get("mispricing") or 0)), reverse=True)
        for p, _, _ in by_edge[:4]:
            label_ids.add(p["gsisId"])

    dots = []
    labels = []
    for p, xv, yv in pts:
        cx_p, cy_p = sx(xv), sy(yv)
        is_hi = p["gsisId"] in highlight_ids
        col = pos_colors.get(p["pos"], "#d97757")
        r = 7.5 if is_hi else 5.0
        href = f"/player?gsis={urllib.parse.quote(p['gsisId'])}"
        dots.append(
            f'<a href="{href}"><circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r}" fill="{col}" '
            f'fill-opacity="{0.95 if is_hi else 0.78}" stroke="#2d1f14" stroke-width="{2.5 if is_hi else 1.6}">'
            f'<title>{escape(p["name"])} ({p["pos"]} {p["team"]}) — {SCATTER_METRICS[x_key][0]}: {xv:,.1f} | {SCATTER_METRICS[y_key][0]}: {yv:,.1f}</title>'
            "</circle></a>"
        )
        if p["gsisId"] in label_ids:
            short = p["name"].split()[-1] if not is_hi else p["name"]
            anchor = "end" if cx_p > w - 120 else "start"
            dx_lbl = -10 if anchor == "end" else 9
            labels.append(
                f'<text x="{cx_p + dx_lbl:.1f}" y="{cy_p + 3:.1f}" text-anchor="{anchor}" '
                f'font-family="Space Mono, monospace" font-size="{11 if is_hi else 10}" '
                f'font-weight="{700 if is_hi else 400}" fill="#2d1f14">{escape(short)}</text>'
            )

    x_lbl = SCATTER_METRICS[x_key][0]
    y_lbl = SCATTER_METRICS[y_key][0]
    title = f"{pos_filter if pos_filter != 'ALL' else 'All Skill'} · {y_lbl} vs {x_lbl}"
    return f"""
<div class="chart-wrap">
<svg id="lab-scatter-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h_svg}" class="tear-chart" role="img" aria-label="Player scatter plot">
  <rect x="0" y="0" width="{w}" height="{h_svg}" fill="#f7efe5" rx="10"/>
  <text x="18" y="27" font-family="Luckiest Guy, sans-serif" font-size="18" fill="#2d1f14">{escape(title)}</text>
  {''.join(grid)}
  <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h_svg - pad_b}" stroke="#2d1f14" stroke-width="2"/>
  <line x1="{pad_l}" y1="{h_svg - pad_b}" x2="{w - pad_r}" y2="{h_svg - pad_b}" stroke="#2d1f14" stroke-width="2"/>
  {diag}
  {''.join(dots)}
  {''.join(labels)}
  <text x="{(pad_l + w - pad_r)/2:.1f}" y="{h_svg - 10}" text-anchor="middle" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(x_lbl.upper())}</text>
  <text x="16" y="{(pad_t + h_svg - pad_b)/2:.1f}" text-anchor="middle" transform="rotate(-90 16 {(pad_t + h_svg - pad_b)/2:.1f})" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(y_lbl.upper())}</text>
  <text x="{w - 14}" y="{h_svg - 10}" text-anchor="end" font-family="Caveat, cursive" font-size="15" fill="#8a7565">razzle.lol</text>
</svg>
<div class="chart-actions">
  <button type="button" class="btn-export" data-export-svg="lab-scatter-svg" data-export-name="razzle-scatter-{escape(pos_filter.lower())}-{escape(x_key)}-vs-{escape(y_key)}">Save PNG (Reddit-ready)</button>
</div>
</div>
"""


def render_lab_page(
    val_universe: dict[str, Any],
    query: dict[str, str],
    thesis_summary: list[str],
    escape: Callable[[Any], str],
) -> str:
    """Render the full Comparison Lab (Spider + Side-by-Side Football Field + Scatter Workbench)."""
    players_ranked = sorted((val_universe.get("players") or {}).values(), key=lambda x: -x["intrinsicValue"])
    p1 = _find_player(val_universe, query.get("p1") or "", ("Jahmyr Gibbs", "Jaxon Smith-Njigba"))
    p2 = _find_player(val_universe, query.get("p2") or "", ("Bijan Robinson", "Ja'Marr Chase"))
    if p1 and p2 and p1["gsisId"] == p2["gsisId"] and len(players_ranked) > 1:
        p2 = next((x for x in players_ranked if x["pos"] == p1["pos"] and x["gsisId"] != p1["gsisId"]), players_ranked[1])

    pos_filter = (query.get("pos") or "ALL").upper()
    if pos_filter not in ("ALL", "QB", "RB", "WR", "TE"):
        pos_filter = "ALL"
    x_key = query.get("x") if query.get("x") in SCATTER_METRICS else "marketValue"
    y_key = query.get("y") if query.get("y") in SCATTER_METRICS else "intrinsicValue"

    # Quick player dropdown options (top 180 by intrinsic value)
    top_opts = players_ranked[:200]
    for p in (p1, p2):
        if p and p not in top_opts:
            top_opts.append(p)

    def opt_html(selected_id: str) -> str:
        return "".join(
            f'<option value="{escape(p["gsisId"])}"{" selected" if p["gsisId"] == selected_id else ""}>'
            f'{escape(p["name"])} ({p["pos"]} · {p["team"]})</option>'
            for p in top_opts
        )

    def metric_opts(selected: str) -> str:
        return "".join(
            f'<option value="{escape(k)}"{" selected" if k == selected else ""}>{escape(lbl)}</option>'
            for k, (lbl, _) in SCATTER_METRICS.items()
        )

    def fmt_i(v) -> str:
        return f"{int(round(v)):,}" if v is not None else "—"

    h2h_table = ""
    if p1 and p2:
        pl1, pl2 = p1["pillars"], p2["pillars"]
        rows = [
            ("Income Approach (Your DCF)", fmt_i(pl1["income"]["mid"]), fmt_i(pl2["income"]["mid"])),
            ("Comparable Players (Comps)", fmt_i(pl1["comps"]["mid"]), fmt_i(pl2["comps"]["mid"])),
            ("Precedent Trades (Market)", fmt_i(pl1["precedent"]["mid"]), fmt_i(pl2["precedent"]["mid"])),
            ("Cost Approach (Draft Cap)", fmt_i(pl1["cost"]["mid"]), fmt_i(pl2["cost"]["mid"])),
            ("DCF vs Market Edge", f"{p1['mispricingPct']:+.1f}%" if p1.get("mispricingPct") is not None else "—", f"{p2['mispricingPct']:+.1f}%" if p2.get("mispricingPct") is not None else "—"),
            ("Projected PPG", f"{p1['thesisPpg']:.1f}", f"{p2['thesisPpg']:.1f}"),
            ("Weekly Volatility (σ)", f"±{p1['weeklySd']:.1f}", f"±{p2['weeklySd']:.1f}"),
            ("Empirical Leverage", f"{p1['leverage']['score']} ({p1['leverage']['tier']})", f"{p2['leverage']['score']} ({p2['leverage']['tier']})"),
            ("Age / Draft Pick", f"{p1['age']:.1f} · #{p1.get('draftPick') or 'UDFA'}", f"{p2['age']:.1f} · #{p2.get('draftPick') or 'UDFA'}"),
        ]
        tr_html = "".join(
            f"<tr><th>{escape(lbl)}</th><td class='num'><strong>{escape(v1)}</strong></td><td class='num'><strong>{escape(v2)}</strong></td></tr>"
            for lbl, v1, v2 in rows
        )
        h2h_table = (
            f"<table class='sheet-table'><thead><tr><th>4-Pillar Metric</th>"
            f"<th class='num'><a href='/player?gsis={urllib.parse.quote(p1['gsisId'])}'>{escape(p1['name'])}</a></th>"
            f"<th class='num'><a href='/player?gsis={urllib.parse.quote(p2['gsisId'])}'>{escape(p2['name'])}</a></th>"
            f"</tr></thead><tbody>{tr_html}</tbody></table>"
        )

    # Quick Reddit-debate presets
    burrow = _find_player(val_universe, "Joe Burrow", ("Joe Burrow",))
    purdy = _find_player(val_universe, "Brock Purdy", ("Brock Purdy",))
    chase = _find_player(val_universe, "Ja'Marr Chase", ("Ja'Marr Chase",))
    jsn = _find_player(val_universe, "Jaxon Smith-Njigba", ("Jaxon Smith-Njigba",))
    gibbs = _find_player(val_universe, "Jahmyr Gibbs", ("Jahmyr Gibbs",))
    bijan = _find_player(val_universe, "Bijan Robinson", ("Bijan Robinson",))

    preset_links = []
    if gibbs and bijan:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={gibbs["gsisId"]}&p2={bijan["gsisId"]}&pos=RB&x=marketValue&y=intrinsicValue">Gibbs vs Bijan (RB)</a>')
    if chase and jsn:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={chase["gsisId"]}&p2={jsn["gsisId"]}&pos=WR&x=marketValue&y=intrinsicValue">Chase vs JSN (WR)</a>')
    if purdy and burrow:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={purdy["gsisId"]}&p2={burrow["gsisId"]}&pos=QB&x=volPg&y=effIdx">Purdy vs Burrow (QB Efficiency)</a>')
    preset_links.append('<a class="preset-chip" href="/lab?pos=ALL&x=marketValue&y=intrinsicValue">Market Mispricing Map</a>')

    spider_html = render_spider_svg(p1, p2, escape) if (p1 and p2) else ""
    scatter_html = render_scatter_svg(
        val_universe,
        pos_filter=pos_filter,
        x_key=x_key,
        y_key=y_key,
        highlight_ids={x["gsisId"] for x in (p1, p2) if x},
        escape=escape,
    )

    return f"""
<div class="lab-layout">
  <section class="card stripe-orange">
    <p class="kicker">Comparison Lab · Screenshot-Ready Instruments</p>
    <p class="sheet-note">Active thesis: <strong>{escape(' · '.join(thesis_summary))}</strong> · Free, no login required. Export any chart as a crisp PNG.</p>
    <div class="preset-row">{''.join(preset_links)}</div>
    <form method="get" action="/lab" class="lab-controls">
      <label>Player A (Terracotta)
        <select name="p1">{opt_html(p1['gsisId'] if p1 else '')}</select>
      </label>
      <label>Player B (Blue)
        <select name="p2">{opt_html(p2['gsisId'] if p2 else '')}</select>
      </label>
      <label>Scatter Pos
        <select name="pos">{''.join(f'<option value="{p}"{" selected" if p == pos_filter else ""}>{p}</option>' for p in ("ALL", "QB", "RB", "WR", "TE"))}</select>
      </label>
      <label>Scatter X-Axis
        <select name="x">{metric_opts(x_key)}</select>
      </label>
      <label>Scatter Y-Axis
        <select name="y">{metric_opts(y_key)}</select>
      </label>
      <button type="submit" class="primary">Update Lab</button>
    </form>
  </section>

  <div class="lab-grid">
    <section class="card">
      <p class="kicker">Head-to-Head Spider Chart (6-Axis Positional Percentiles)</p>
      {spider_html}
    </section>
    <section class="card">
      <p class="kicker">4-Pillar Side-by-Side Valuation Ledger</p>
      {h2h_table}
    </section>
  </div>

  <section class="card">
    <p class="kicker">Market &amp; Efficiency Scatter Workbench (Click Any Dot for Tear Sheet)</p>
    {scatter_html}
  </section>
</div>
"""
