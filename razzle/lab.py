"""Comparison Lab: Decoupled, collision-free Spider/Radar + 4-Pillar H2H + Scatter Workbench with PNG export."""

from __future__ import annotations

import math
import urllib.parse
from typing import Any, Callable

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


def _tip(key: str, label: str = "") -> str:
    try:
        from razzle.glossary import glossary_tip
        return glossary_tip(key, label)
    except Exception:
        btn = f'<button type="button" class="gl-tip-btn" data-glossary="{key}" aria-label="Explain {label or key}">?</button>'
        return f'<span class="gl-tip-wrap">{label} {btn}</span>' if label else btn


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
    """Collision-free 6-axis Spider/Radar chart comparing two players on warm card canvas."""
    w, h_svg = 580, 440
    cx, cy, r_max = 290.0, 250.0, 112.0
    n = len(RADAR_AXES)

    def pt(idx: int, pct: float) -> tuple[float, float]:
        ang = -math.pi / 2.0 + (2.0 * math.pi * idx / n)
        r = r_max * max(0.05, min(1.0, float(pct) / 100.0))
        return cx + r * math.cos(ang), cy + r * math.sin(ang)

    def pt_r(idx: int, radius: float) -> tuple[float, float]:
        ang = -math.pi / 2.0 + (2.0 * math.pi * idx / n)
        return cx + radius * math.cos(ang), cy + radius * math.sin(ang)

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
        v1 = int(r1.get(key, 50))
        v2 = int(r2.get(key, 50))
        if abs(v1 - v2) > abs(biggest_gap[1]):
            biggest_gap = (lbl, v1 - v2)

        # Generous outer radius so labels NEVER touch vertices
        lx, ly = pt_r(i, r_max + 30.0)
        if i == 0:  # top
            ly -= 10.0
            anchor = "middle"
        elif i == 3:  # bottom
            ly += 10.0
            anchor = "middle"
        elif lx < cx:
            lx -= 10.0
            anchor = "end"
        else:
            lx += 10.0
            anchor = "start"

        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="Space Mono, monospace" '
            f'font-size="11" font-weight="700" fill="#2d1f14">{escape(lbl)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 14:.1f}" text-anchor="{anchor}" font-family="Space Mono, monospace" '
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
  <text x="18" y="28" font-family="Luckiest Guy, sans-serif" font-size="20" fill="#2d1f14">{escape(p1['name'])} vs {escape(p2['name'])}</text>
  <text x="18" y="48" font-family="Caveat, cursive" font-size="18" fill="#5c4a3d">{escape(note)}</text>
  <rect x="18" y="60" width="12" height="12" rx="2" fill="#d97757" stroke="#2d1f14" stroke-width="1.5"/>
  <text x="36" y="70" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(p1['name'])} ({p1['pos']} {p1['team']})</text>
  <rect x="290" y="60" width="12" height="12" rx="2" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.5"/>
  <text x="308" y="70" font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">{escape(p2['name'])} ({p2['pos']} {p2['team']})</text>
  <line x1="18" y1="82" x2="{w - 18}" y2="82" stroke="#c4b5a5" stroke-width="1.5" stroke-dasharray="4 4"/>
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
    p1_id: str,
    p2_id: str,
    escape: Callable[[Any], str],
) -> str:
    """Collision-free Scatter Plot with distinct Terracotta/Blue focus rings and greedy label placement."""
    pos_colors = {"QB": "#5b7fff", "RB": "#2ec4b6", "WR": "#d97757", "TE": "#8b5cf6"}
    highlight_ids = {x for x in (p1_id, p2_id) if x}
    w, h_svg = 740, 420
    pad_l, pad_r, pad_t, pad_b = 68, 30, 52, 52

    def get_metric(p: dict[str, Any], key: str) -> float | None:
        if key == "leverageScore":
            return float((p.get("leverage") or {}).get("score") or 0)
        val = p.get(key)
        return float(val) if val is not None else None

    pts = []
    for p in (val_universe.get("players") or {}).values():
        if pos_filter != "ALL" and p.get("pos") != pos_filter:
            continue
        if (p.get("intrinsicValue") or 0) < 1500 and p["gsisId"] not in highlight_ids:
            continue
        xv = get_metric(p, x_key)
        yv = get_metric(p, y_key)
        if xv is None or yv is None:
            continue
        pts.append((p, xv, yv))

    if not pts:
        return '<p class="sheet-empty">No players match this scatter filter.</p>'

    pts.sort(key=lambda item: (item[0]["gsisId"] in highlight_ids, item[0]["intrinsicValue"]), reverse=True)
    pts = pts[:80]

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
            f'<text x="{pad_l + 10}" y="{pad_t + 16}" font-family="Caveat, cursive" font-size="16" fill="#1e8a7f">▲ Above line = Market Discount under your model</text>'
            f'<text x="{w - pad_r - 8}" y="{h_svg - pad_b - 10}" text-anchor="end" font-family="Caveat, cursive" font-size="16" fill="#c12734">▼ Below line = Market Premium</text>'
        )

    # Priority order for labels: Focus A/B first, then top stars & biggest outliers
    candidates = []
    seen_c: set[str] = set()
    for p, xv, yv in pts:
        if p["gsisId"] in highlight_ids:
            candidates.append((p, xv, yv, True))
            seen_c.add(p["gsisId"])
    for p, xv, yv in pts[:8]:
        if p["gsisId"] not in seen_c:
            candidates.append((p, xv, yv, False))
            seen_c.add(p["gsisId"])
    if x_key == "marketValue" and y_key == "intrinsicValue":
        for p, xv, yv in sorted(pts, key=lambda item: abs(item[0].get("mispricing") or 0), reverse=True)[:5]:
            if p["gsisId"] not in seen_c:
                candidates.append((p, xv, yv, False))
                seen_c.add(p["gsisId"])

    dots = []
    # Draw normal dots first, highlighted Player A/B dots on top with distinct Terracotta/Blue outer rings!
    for p, xv, yv in sorted(pts, key=lambda item: item[0]["gsisId"] in highlight_ids):
        cx_p, cy_p = sx(xv), sy(yv)
        gid = p["gsisId"]
        is_p1 = gid == p1_id
        is_p2 = gid == p2_id
        col = pos_colors.get(p["pos"], "#d97757")
        href = f"/player?gsis={urllib.parse.quote(gid)}"
        if is_p1 or is_p2:
            ring_col = "#d97757" if is_p1 else "#5b7fff"
            dots.append(
                f'<a href="{href}">'
                f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="10.5" fill="none" stroke="{ring_col}" stroke-width="3.2"/>'
                f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="6.5" fill="{ring_col}" stroke="#2d1f14" stroke-width="2.2">'
                f'<title>{escape(p["name"])} ({p["pos"]} {p["team"]}) — {SCATTER_METRICS[x_key][0]}: {xv:,.1f} | {SCATTER_METRICS[y_key][0]}: {yv:,.1f}</title>'
                "</circle></a>"
            )
        else:
            dots.append(
                f'<a href="{href}"><circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="4.8" fill="{col}" '
                'fill-opacity="0.76" stroke="#2d1f14" stroke-width="1.5">'
                f'<title>{escape(p["name"])} ({p["pos"]} {p["team"]}) — {SCATTER_METRICS[x_key][0]}: {xv:,.1f} | {SCATTER_METRICS[y_key][0]}: {yv:,.1f}</title>'
                "</circle></a>"
            )

    # Greedy bounding-box label placement (zero text overlap!)
    placed_boxes: list[tuple[float, float, float, float]] = []
    labels = []

    def overlaps(box: tuple[float, float, float, float]) -> bool:
        x0, y0, x1, y1 = box
        if x0 < pad_l + 2 or x1 > w - pad_r - 2 or y0 < pad_t + 2 or y1 > h_svg - pad_b - 2:
            return True
        for ox0, oy0, ox1, oy1 in placed_boxes:
            if not (x1 < ox0 or x0 > ox1 or y1 < oy0 or y0 > oy1):
                return True
        return False

    for p, xv, yv, is_hi in candidates:
        cx_p, cy_p = sx(xv), sy(yv)
        text = p["name"] if is_hi else p["name"].split()[-1]
        tw = len(text) * (7.2 if is_hi else 6.4) + 8.0
        th = 15.0
        # Try 6 clean offsets around the dot
        offsets = [
            (cx_p + 12, cy_p + 4, "start", (cx_p + 10, cy_p - 9, cx_p + 10 + tw, cy_p + 6)),
            (cx_p - 12, cy_p + 4, "end", (cx_p - 10 - tw, cy_p - 9, cx_p - 10, cy_p + 6)),
            (cx_p, cy_p - 14, "middle", (cx_p - tw / 2, cy_p - 26, cx_p + tw / 2, cy_p - 11)),
            (cx_p, cy_p + 21, "middle", (cx_p - tw / 2, cy_p + 9, cx_p + tw / 2, cy_p + 24)),
            (cx_p + 12, cy_p - 12, "start", (cx_p + 10, cy_p - 24, cx_p + 10 + tw, cy_p - 9)),
            (cx_p - 12, cy_p + 18, "end", (cx_p - 10 - tw, cy_p + 6, cx_p - 10, cy_p + 21)),
        ]
        chosen = None
        for lx, ly, anc, box in offsets:
            if not overlaps(box):
                chosen = (lx, ly, anc, box)
                break
        if chosen is None and is_hi:
            chosen = offsets[2]  # always show Player A & B
        if chosen is None:
            continue
        lx, ly, anc, box = chosen
        placed_boxes.append(box)
        if is_hi:
            bx0, by0, bx1, by1 = box
            ring_col = "#d97757" if p["gsisId"] == p1_id else "#5b7fff"
            labels.append(
                f'<rect x="{bx0 - 2:.1f}" y="{by0:.1f}" width="{bx1 - bx0 + 4:.1f}" height="{th:.1f}" rx="4" '
                f'fill="#f7efe5" fill-opacity="0.92" stroke="{ring_col}" stroke-width="1.4"/>'
            )
        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anc}" '
            f'font-family="Space Mono, monospace" font-size="{11 if is_hi else 10}" '
            f'font-weight="{700 if is_hi else 400}" fill="#2d1f14">{escape(text)}</text>'
        )

    x_lbl = SCATTER_METRICS[x_key][0]
    y_lbl = SCATTER_METRICS[y_key][0]
    title = f"{pos_filter if pos_filter != 'ALL' else 'All Skill'} · {y_lbl} vs {x_lbl}"
    return f"""
<div class="chart-wrap">
<svg id="lab-scatter-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h_svg}" class="tear-chart" role="img" aria-label="Player scatter plot">
  <rect x="0" y="0" width="{w}" height="{h_svg}" fill="#f7efe5" rx="10"/>
  <text x="18" y="29" font-family="Luckiest Guy, sans-serif" font-size="19" fill="#2d1f14">{escape(title)}</text>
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
    """Decoupled Comparison Lab: Card 1 = H2H Spider + 4-Pillar Ledger; Card 2 = Scatter Workbench."""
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

    p1_label = f"{p1['name']} ({p1['pos']} {p1['team']})" if p1 else ""
    p2_label = f"{p2['name']} ({p2['pos']} {p2['team']})" if p2 else ""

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

        def row_cmp(lbl: str, raw1, raw2, fmt_fn, higher_better: bool = True, gl_key: str = "") -> str:
            w1 = raw1 is not None and raw2 is not None and ((raw1 > raw2) if higher_better else (raw1 < raw2))
            w2 = raw1 is not None and raw2 is not None and ((raw2 > raw1) if higher_better else (raw2 < raw1))
            lbl_html = _tip(gl_key, escape(lbl)) if gl_key else escape(lbl)
            return (
                f"<tr><th>{lbl_html}</th>"
                f"<td class='num{' win-cell' if w1 else ''}'>{escape(fmt_fn(raw1))}</td>"
                f"<td class='num{' win-cell' if w2 else ''}'>{escape(fmt_fn(raw2))}</td></tr>"
            )

        is_dyn = str(val_universe.get("mode") or "dynasty").lower() == "dynasty"
        v1_vorp = (p1.get("relativeDominance") or {}).get("weeklyVorpAvg")
        v2_vorp = (p2.get("relativeDominance") or {}).get("weeklyVorpAvg")
        rows_list = [
            row_cmp("Income (Your DCF)", pl1["income"]["mid"], pl2["income"]["mid"], fmt_i, gl_key="dcf"),
            row_cmp("Peer Comps", pl1["comps"]["mid"], pl2["comps"]["mid"], fmt_i, gl_key="comps"),
            row_cmp("Precedent Trades", pl1["precedent"]["mid"], pl2["precedent"]["mid"], fmt_i, gl_key="market"),
        ]
        if is_dyn:
            rows_list.append(row_cmp("Cost (Draft Cap)", pl1["cost"]["mid"], pl2["cost"]["mid"], fmt_i, gl_key="cost"))
        rows_list.extend(
            [
                row_cmp("DCF vs Mkt Edge", p1.get("mispricingPct"), p2.get("mispricingPct"), lambda v: f"{v:+.1f}%" if v is not None else "—", gl_key="market_edge"),
                row_cmp("Weekly VORP (vs Pos)", v1_vorp, v2_vorp, lambda v: f"{v:+.1f}" if v is not None else "—", gl_key="weekly_vorp"),
                row_cmp("Projected PPG", p1["thesisPpg"], p2["thesisPpg"], lambda v: f"{v:.1f}", gl_key="par"),
                row_cmp("Weekly σ (lower=safer)", p1["weeklySd"], p2["weeklySd"], lambda v: f"±{v:.1f}", higher_better=False, gl_key="weekly_sd"),
                row_cmp("Empirical Leverage", p1["leverage"]["score"], p2["leverage"]["score"], lambda v: str(v), gl_key="leverage_score"),
            ]
        )
        if is_dyn:
            rows_list.append(
                f"<tr><th>{_tip('age_curve', 'Age · Draft Pick')}</th><td class='num'>{p1['age']:.1f} · #{p1.get('draftPick') or 'UDFA'}</td><td class='num'>{p2['age']:.1f} · #{p2.get('draftPick') or 'UDFA'}</td></tr>"
            )
        rows_html = "".join(rows_list)
        dcf_diff = int(p1["intrinsicValue"] - p2["intrinsicValue"])
        leader_p, trailer_p = (p1, p2) if dcf_diff >= 0 else (p2, p1)
        ppg_gap = float(leader_p["thesisPpg"] - trailer_p["thesisPpg"])
        sd_gap = float(leader_p["weeklySd"] - trailer_p["weeklySd"])
        age_gap = float(leader_p["age"] - trailer_p["age"])
        mkt_gap = int((leader_p.get("marketValue") or 0) - (trailer_p.get("marketValue") or 0))
        lead_reasons = []
        if abs(ppg_gap) >= 0.3:
            lead_reasons.append(f"{ppg_gap:+.1f} projected PPG")
        if abs(age_gap) >= 0.4:
            lead_reasons.append(f"{abs(age_gap):.1f} yrs {'younger' if age_gap < 0 else 'older'} on the age curve")
        if abs(sd_gap) >= 0.4:
            lead_reasons.append(f"{abs(sd_gap):.1f} pts {'tighter' if sd_gap < 0 else 'wider'} weekly σ")
        reason_str = ", ".join(lead_reasons) or "nearly identical cash-flow and age profiles"
        h2h_math = (
            f'<details class="math-disclosure" style="margin-top:12px;">'
            f'<summary>Show the Math · Why {escape(leader_p["name"])} Leads <span class="math-summary-meta">{abs(dcf_diff):+,} DCF gap</span></summary>'
            f'<div class="math-body">'
            f'<div class="math-step">'
            f'<div class="math-step-head"><span class="math-step-num">01</span><span class="math-step-title">Intrinsic Cash-Flow Spread</span><span class="math-step-out">{escape(leader_p["name"])} +{abs(dcf_diff):,}</span></div>'
            f'<div class="math-formula-bar">{escape(leader_p["name"])} ({leader_p["intrinsicValue"]:,}) − {escape(trailer_p["name"])} ({trailer_p["intrinsicValue"]:,}) = {abs(dcf_diff):+,} Equity Pts</div>'
            f'<p class="meta-sm" style="margin:6px 0 0;">Driven by {escape(reason_str)}. Market currently prices the spread at <strong>{mkt_gap:+,}</strong>.</p>'
            f'</div>'
            f'<div class="math-step">'
            f'<div class="math-step-head"><span class="math-step-num">02</span><span class="math-step-title">Risk &amp; Usage Profile</span><span class="math-step-out">σ ±{leader_p["weeklySd"]:.1f} vs ±{trailer_p["weeklySd"]:.1f}</span></div>'
            f'<p class="meta-sm" style="margin:4px 0 0;">'
            f'<strong>{escape(p1["name"])}:</strong> {p1["thesisPpg"]:.1f} PPG, leverage {p1["leverage"]["score"]} ({escape(p1["leverage"]["tier"])}). '
            f'<strong>{escape(p2["name"])}:</strong> {p2["thesisPpg"]:.1f} PPG, leverage {p2["leverage"]["score"]} ({escape(p2["leverage"]["tier"])}).'
            f'</p></div>'
            f'</div></details>'
        )
        h2h_table = (
            f"<table class='sheet-table compact'><thead><tr><th>{_tip('football_field', '4-Pillar Metric')}</th>"
            f"<th class='num'><a href='/player?gsis={urllib.parse.quote(p1['gsisId'])}' style='color:var(--orange);'>{escape(p1['name'])}</a></th>"
            f"<th class='num'><a href='/player?gsis={urllib.parse.quote(p2['gsisId'])}' style='color:var(--blue);'>{escape(p2['name'])}</a></th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table>{h2h_math}"
        )

    burrow = _find_player(val_universe, "Joe Burrow", ("Joe Burrow",))
    purdy = _find_player(val_universe, "Brock Purdy", ("Brock Purdy",))
    chase = _find_player(val_universe, "Ja'Marr Chase", ("Ja'Marr Chase",))
    jsn = _find_player(val_universe, "Jaxon Smith-Njigba", ("Jaxon Smith-Njigba",))
    gibbs = _find_player(val_universe, "Jahmyr Gibbs", ("Jahmyr Gibbs",))
    bijan = _find_player(val_universe, "Bijan Robinson", ("Bijan Robinson",))

    preset_links = []
    if gibbs and bijan:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={gibbs["gsisId"]}&p2={bijan["gsisId"]}&pos=RB&x=marketValue&y=intrinsicValue">Gibbs vs Bijan</a>')
    if chase and jsn:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={chase["gsisId"]}&p2={jsn["gsisId"]}&pos=WR&x=marketValue&y=intrinsicValue">Chase vs JSN</a>')
    if purdy and burrow:
        preset_links.append(f'<a class="preset-chip" href="/lab?p1={purdy["gsisId"]}&p2={burrow["gsisId"]}&pos=QB&x=volPg&y=effIdx">Purdy vs Burrow (QB)</a>')
    preset_links.append('<a class="preset-chip" href="/lab?pos=ALL&x=marketValue&y=intrinsicValue">Mispricing Map</a>')

    p1_id = p1["gsisId"] if p1 else ""
    p2_id = p2["gsisId"] if p2 else ""
    spider_html = render_spider_svg(p1, p2, escape) if (p1 and p2) else ""
    scatter_html = render_scatter_svg(
        val_universe,
        pos_filter=pos_filter,
        x_key=x_key,
        y_key=y_key,
        p1_id=p1_id,
        p2_id=p2_id,
        escape=escape,
    )

    return f"""
<div class="lab-layout">
  <section class="card stripe-orange">
    <div class="desk-head" style="margin-bottom:8px;">
      <div>
        <p class="kicker" style="margin:0;">Head-to-Head Comparison · Spider &amp; 4-Pillar Ledger</p>
        <p class="sheet-note" style="margin:3px 0 0;">Model: <strong>{escape(' · '.join(thesis_summary))}</strong> · <a href="#" data-open-drawer>Tune 8 Levers ⚙</a></p>
      </div>
      <div class="preset-row" style="margin:0;">{''.join(preset_links)}</div>
    </div>

    <form method="get" action="/lab" class="lab-bar">
      <input type="hidden" name="pos" value="{escape(pos_filter)}">
      <input type="hidden" name="x" value="{escape(x_key)}">
      <input type="hidden" name="y" value="{escape(y_key)}">
      <label class="inline-field"><span class="dot-a">●</span> Player A
        <div class="rz-picker" data-player-picker data-picker-mode="form" data-picker-name="p1" data-picker-submit="1">
          <input type="hidden" name="p1" value="{escape(p1_id)}">
          <input type="search" class="rz-picker-input" autocomplete="off" value="{escape(p1_label)}" placeholder="Type player name…">
        </div>
      </label>
      <label class="inline-field"><span class="dot-b">●</span> Player B
        <div class="rz-picker" data-player-picker data-picker-mode="form" data-picker-name="p2" data-picker-submit="1">
          <input type="hidden" name="p2" value="{escape(p2_id)}">
          <input type="search" class="rz-picker-input" autocomplete="off" value="{escape(p2_label)}" placeholder="Type player name…">
        </div>
      </label>
      <button type="submit" class="primary btn-sm">Compare</button>
    </form>

    <div class="lab-grid" style="margin-top:12px;">
      <div>{spider_html}</div>
      <div>{h2h_table}</div>
    </div>
  </section>

  <section class="card">
    <div class="desk-head" style="margin-bottom:8px;">
      <p class="kicker" style="margin:0;">Market &amp; Efficiency Scatter Workbench (Click Any Dot for Tear Sheet)</p>
      <form method="get" action="/lab" class="lab-bar">
        <input type="hidden" name="p1" value="{escape(p1_id)}">
        <input type="hidden" name="p2" value="{escape(p2_id)}">
        <select name="pos" aria-label="Position">{''.join(f'<option value="{p}"{" selected" if p == pos_filter else ""}>{p}</option>' for p in ("ALL", "QB", "RB", "WR", "TE"))}</select>
        <select name="x" aria-label="X Axis">{metric_opts(x_key)}</select>
        <span class="meta-sm">vs</span>
        <select name="y" aria-label="Y Axis">{metric_opts(y_key)}</select>
        <button type="submit" class="primary btn-sm">Plot</button>
      </form>
    </div>
    {scatter_html}
  </section>
</div>
"""
