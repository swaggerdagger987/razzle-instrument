"""Equity-style player tear sheet: four-pillar Football Field, DCF schedule, charts, and staff desk notes."""

from __future__ import annotations

from typing import Any, Callable
import urllib.parse

from razzle.player_data import (
    PlayerSheetContext,
    career_for_gsis,
    engine_comps,
    game_log_for_gsis,
    load_engine_details,
    load_nfl_schedule,
    load_player_meta,
    weekly_actuals_chart,
)


def build_nfl_skill_context(
    *,
    gsis: str,
    season: int,
    name: str,
    pos: str,
    team: str,
    season_player: dict | None,
    source: str,
    engine_summary: dict | None,
    valuation: dict | None = None,
    in_league_trades: list[dict] | None = None,
    staff_notes: list[dict[str, str]] | None = None,
    active_nudge_pct: float = 0.0,
    thesis_summary: list[str] | None = None,
    sleeper_id: str = "",
    sleeper_rec: dict | None = None,
    league_snapshot: dict | None = None,
    sleeper_index: dict | None = None,
    load_pack: Callable[[int], dict | None],
    catalog_years: set[int],
    week_pack_loader: Callable[[int], dict | None],
) -> PlayerSheetContext:
    meta_all = load_player_meta()
    bio = dict(meta_all.get(gsis) or {})
    if sleeper_rec:
        for key in ("injury_status", "status"):
            if sleeper_rec.get(key):
                bio[key] = sleeper_rec[key]
    detail_all = load_engine_details()
    detail = detail_all.get(gsis)
    notes = []
    if not valuation and not engine_summary:
        notes.append("Valuation engine has no row for this player yet.")

    career = career_for_gsis(gsis, catalog_years, load_pack)
    game_log = game_log_for_gsis(gsis, season, week_pack_loader)
    latest_played = max((int(r["week"]) for r in game_log), default=0)
    proj_week = min(17, latest_played + 1) if latest_played > 0 else (detail.get("breakdown", {}).get("week") if detail else 14)

    # Pull real remaining schedule for this player's team (proj_week..17)
    eff_team = (team or (season_player or {}).get("team") or bio.get("team") or "").upper()
    sched_rows = [
        r for r in load_nfl_schedule(season)
        if str(r.get("team") or "").upper() == eff_team and int(r.get("week") or 0) >= proj_week
    ]
    sched_rows.sort(key=lambda r: int(r["week"]))
    upcoming_weeks = [int(r["week"]) for r in sched_rows] if sched_rows else list(range(proj_week, 18))

    live_ppg = float(valuation["thesisPpg"]) if valuation and valuation.get("thesisPpg") is not None else None
    live_sd = float(valuation["weeklySd"]) if valuation and valuation.get("weeklySd") is not None else None
    weekly_chart = weekly_actuals_chart(
        game_log,
        (detail or {}).get("weekly"),
        proj_week,
        live_ppg=live_ppg,
        live_sd=live_sd,
        upcoming_weeks=upcoming_weeks,
    )
    season_chart = [{"year": r["year"], "ppr": r.get("ppr"), "gp": r.get("gp")} for r in career]
    bio["__proj_week__"] = proj_week
    bio["__upcoming_sched__"] = sched_rows

    comps = []
    if valuation and (valuation.get("pillars") or {}).get("comps", {}).get("peers"):
        comps = valuation["pillars"]["comps"]["peers"]
    elif engine_summary and gsis:
        full = engine_summary.get("__full_index__") or {}
        comps = engine_comps(gsis, pos, {}, full)

    owners = []
    league_name = ""
    if league_snapshot:
        league_name = str(((league_snapshot.get("league") or {}).get("name")) or "")
        from razzle.market import norm_name

        want_norm = norm_name(name or (season_player or {}).get("name") or "")
        for team_row in league_snapshot.get("teams") or []:
            label = team_row.get("label") or ""
            matched = False
            for key in ("starters", "bench"):
                for entry in team_row.get(key) or []:
                    pid, ename = entry if isinstance(entry, tuple) else (None, str(entry))
                    if sleeper_id and pid and str(pid) == str(sleeper_id):
                        matched = True
                        break
                    if gsis and pid and sleeper_index:
                        rec = sleeper_index.get(str(pid)) or {}
                        if (rec.get("gsis_id") or "") == gsis:
                            matched = True
                            break
                    if want_norm and ename and norm_name(ename) == want_norm:
                        matched = True
                        break
                if matched:
                    break
            if matched and label not in owners:
                owners.append(label)
    if league_name:
        bio["__league_name__"] = league_name

    return PlayerSheetContext(
        kind="nfl_skill",
        name=name or (season_player or {}).get("name") or gsis,
        pos=pos or (season_player or {}).get("pos") or "",
        team=team or (season_player or {}).get("team") or bio.get("team") or "",
        gsis_id=gsis,
        sleeper_id=sleeper_id,
        season=season,
        bio=bio,
        engine_summary=engine_summary if engine_summary and "titleOddsPp" in engine_summary else None,
        engine_detail=detail,
        season_stats=season_player,
        career_rows=career,
        game_log=game_log,
        weekly_chart=weekly_chart,
        season_chart=season_chart,
        comps=comps,
        league_owners=owners,
        valuation=valuation,
        in_league_trades=in_league_trades or [],
        staff_notes=staff_notes or [],
        active_nudge_pct=active_nudge_pct,
        thesis_summary=thesis_summary or [],
        source_url=source,
        notes=notes,
    )


def _fmt_num(value, digits=1, suffix=""):
    if value is None or value == "":
        return "—"
    try:
        n = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{n:.{digits}f}{suffix}"


def _fmt_int(value, prefix="", suffix=""):
    if value is None or value == "":
        return "—"
    try:
        return f"{prefix}{int(round(float(value))):,}{suffix}"
    except (TypeError, ValueError):
        return str(value)


def _section(title: str, body: str, note: str = "", *, extra_cls: str = "") -> str:
    note_html = f'<p class="sheet-note">{note}</p>' if note else ""
    cls = f"sheet-section card {extra_cls}".strip()
    return f'<section class="{cls}"><p class="kicker">{title}</p>{note_html}{body}</section>'


def _disclosure(title: str, subtitle: str, body: str, *, opened: bool = False) -> str:
    open_attr = " open" if opened else ""
    sub_html = f'<span class="disc-sub">{subtitle}</span>' if subtitle else ""
    return (
        f'<details class="sheet-section card sheet-disclosure"{open_attr}>'
        f'<summary class="disc-summary"><span class="kicker">{title}</span>{sub_html}</summary>'
        f'<div class="disc-body">{body}</div>'
        "</details>"
    )


def render_football_field_svg(val: dict[str, Any], escape: Callable[[Any], str], *, chart_id: str = "ff-svg") -> str:
    """Render the signature 4-bar CBV Valuation Football Field SVG."""
    pillars = val.get("pillars") or {}
    inc = pillars.get("income") or {}
    cmp_p = pillars.get("comps") or {}
    prec = pillars.get("precedent") or {}
    cost = pillars.get("cost") or {}

    bars = [
        ("Income (Your DCF)", inc.get("low"), inc.get("mid"), inc.get("high"), "#d97757", "Cash-flow PV"),
        ("Peer Comps", cmp_p.get("low"), cmp_p.get("mid"), cmp_p.get("high"), "#5b7fff", "Statistical peers"),
        ("Precedent Trades", prec.get("low"), prec.get("mid"), prec.get("high"), "#2ec4b6", "FantasyCalc market"),
        ("Cost Approach", cost.get("low"), cost.get("mid"), cost.get("high"), "#8b5cf6", cost.get("label") or "Draft capital"),
    ]
    all_nums = [float(x) for _, lo, mid, hi, _, _ in bars for x in (lo, mid, hi) if x is not None]
    if not all_nums:
        return '<p class="sheet-empty">Valuation pillars unavailable for this player.</p>'

    x_max = max(10000.0, max(all_nums) * 1.12)
    x_max = math.ceil(x_max / 1000.0) * 1000.0 if x_max > 1000 else 2000.0
    width, height = 700, 224
    pad_l, pad_r, pad_t, pad_b = 172, 34, 38, 32
    inner_w = width - pad_l - pad_r

    def x_pos(v: float) -> float:
        return pad_l + inner_w * max(0.0, min(1.0, float(v) / x_max))

    # Grid ticks
    step = 2000 if x_max >= 8000 else 1000
    grid_svg = []
    tick_val = 0
    while tick_val <= x_max:
        gx = x_pos(tick_val)
        grid_svg.append(
            f'<line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{height - pad_b}" '
            'stroke="#c4b5a5" stroke-width="1" stroke-dasharray="4 4"/>'
        )
        label = f"{tick_val // 1000}k" if tick_val >= 1000 else "0"
        grid_svg.append(
            f'<text x="{gx:.1f}" y="{height - 14}" text-anchor="middle" '
            'font-family="Space Mono, monospace" font-size="11" fill="#5c4a3d">'
            f"{label}</text>"
        )
        tick_val += step

    # Market reference vertical line
    ref_svg = ""
    mkt_mid = prec.get("mid")
    if mkt_mid is not None:
        rx = x_pos(mkt_mid)
        ref_svg = (
            f'<line x1="{rx:.1f}" y1="{pad_t - 8}" x2="{rx:.1f}" y2="{height - pad_b + 4}" '
            'stroke="#2d1f14" stroke-width="2" stroke-dasharray="5 3"/>'
            f'<text x="{rx:.1f}" y="{pad_t - 13}" text-anchor="middle" '
            'font-family="Space Mono, monospace" font-size="10" font-weight="700" fill="#2d1f14">'
            f'MKT {int(mkt_mid):,}</text>'
        )

    # Four horizontal Football Field bars
    row_h = 37
    bar_h = 20
    bars_svg = []
    for idx, (label, lo, mid, hi, color, sub) in enumerate(bars):
        cy = pad_t + 16 + idx * row_h
        bars_svg.append(
            f'<text x="{pad_l - 12}" y="{cy + 2}" text-anchor="end" '
            'font-family="Space Mono, monospace" font-size="12" font-weight="700" fill="#2d1f14">'
            f"{escape(label)}</text>"
            f'<text x="{pad_l - 12}" y="{cy + 15}" text-anchor="end" '
            'font-family="Space Mono, monospace" font-size="10" fill="#8a7565">'
            f"{escape(sub)}</text>"
        )
        if mid is None:
            bars_svg.append(
                f'<text x="{pad_l + 8}" y="{cy + 4}" font-family="Space Mono, monospace" '
                'font-size="11" fill="#8a7565">Unpriced in source</text>'
            )
            continue
        x1 = x_pos(lo if lo is not None else mid)
        x2 = x_pos(hi if hi is not None else mid)
        xm = x_pos(mid)
        rect_w = max(8.0, x2 - x1)
        bars_svg.append(
            f'<rect x="{x1:.1f}" y="{cy - bar_h / 2:.1f}" width="{rect_w:.1f}" height="{bar_h}" '
            f'rx="5" fill="{color}" fill-opacity="0.82" stroke="#2d1f14" stroke-width="2.2"/>'
            f'<circle cx="{xm:.1f}" cy="{cy:.1f}" r="5.5" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.4"/>'
        )
        val_txt = f"{int(mid):,}"
        txt_x = min(width - 6, max(x2 + 8, xm + 12))
        anchor = "start" if txt_x < width - 58 else "end"
        if anchor == "end":
            txt_x = max(pad_l + 40, x1 - 8)
        bars_svg.append(
            f'<text x="{txt_x:.1f}" y="{cy + 4:.1f}" text-anchor="{anchor}" '
            'font-family="Space Mono, monospace" font-size="11" font-weight="700" fill="#2d1f14">'
            f"{val_txt}</text>"
        )

    edge_pct = val.get("mispricingPct")
    signal = val.get("signal") or ""
    if edge_pct is not None:
        annot = f"{val.get('name', '')} · DCF vs Market: {edge_pct:+.1f}% ({signal})"
    else:
        annot = f"{val.get('name', '')} · Intrinsic DCF: {int(inc.get('mid') or 0):,}"

    return (
        f'<div class="chart-wrap ff-wrap">'
        f'<svg id="{escape(chart_id)}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'class="tear-chart ff-chart" role="img" aria-label="Four-pillar Valuation Football Field">'
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#f7efe5" rx="8"/>'
        f'<text x="16" y="23" font-family="Caveat, cursive" font-size="19" font-weight="600" fill="#5c4a3d">'
        f"{escape(annot)}</text>"
        f"{''.join(grid_svg)}"
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{height - pad_b}" stroke="#2d1f14" stroke-width="2"/>'
        f'<line x1="{pad_l}" y1="{height - pad_b}" x2="{width - pad_r}" y2="{height - pad_b}" stroke="#2d1f14" stroke-width="2"/>'
        f"{ref_svg}{''.join(bars_svg)}"
        f'<text x="{width - 12}" y="{height - 10}" text-anchor="end" '
        'font-family="Caveat, cursive" font-size="15" fill="#8a7565">razzle.lol</text>'
        "</svg>"
        f'<div class="chart-actions">'
        f'<button type="button" class="btn-export" data-export-svg="{escape(chart_id)}" '
        f'data-export-name="razzle-football-field-{escape(val.get("name", "player").lower().replace(" ", "-"))}">'
        "Save PNG</button>"
        f'<a class="btn-export" href="/lab?p1={urllib.parse.quote(str(val.get("gsisId") or ""))}">Compare in Lab →</a>'
        "</div></div>"
    )


import math


def _svg_weekly_chart(points: list[dict], proj_week: int) -> str:
    if not points:
        return '<p class="sheet-empty">No weekly game log in nflverse for this season yet.</p>'
    width, height = 640, 230
    pad_l, pad_r, pad_t, pad_b = 44, 18, 28, 36
    vals = []
    for p in points:
        for key in ("actual", "proj", "ceiling", "floor"):
            if p.get(key) is not None:
                vals.append(float(p[key]))
        if p.get("proj") is not None and p.get("sd") is not None:
            vals.append(max(0.0, float(p["proj"]) - float(p["sd"])))
            vals.append(float(p["proj"]) + float(p["sd"]))
    if not vals:
        return '<p class="sheet-empty">Chart needs at least one scored week.</p>'
    y_min = max(0.0, min(vals) - 2.0)
    y_max = max(vals) + 2.5
    if y_max <= y_min:
        y_max = y_min + 10.0

    def x_pos(i: int, n: int) -> float:
        inner = width - pad_l - pad_r
        return pad_l + (inner * i / max(1, n - 1))

    def y_pos(v: float) -> float:
        inner = height - pad_t - pad_b
        return pad_t + inner * (1.0 - (v - y_min) / (y_max - y_min))

    n = len(points)
    band_parts = []
    line_proj = []
    line_act = []
    dots = []
    proj_dots = []
    grid = []
    for frac in (0.0, 0.33, 0.66, 1.0):
        yv = y_min + frac * (y_max - y_min)
        gy = y_pos(yv)
        grid.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width - pad_r}" y2="{gy:.1f}" '
            'stroke="#c4b5a5" stroke-width="1" stroke-dasharray="3 4"/>'
            f'<text x="{pad_l - 8}" y="{gy + 3:.1f}" text-anchor="end" class="chart-tick">{yv:.0f}</text>'
        )

    for i, p in enumerate(points):
        x = x_pos(i, n)
        if p.get("proj") is not None and p.get("sd") is not None:
            floor = max(0.0, float(p["proj"]) - float(p["sd"]))
            ceil = float(p["proj"]) + float(p["sd"])
            y_top = y_pos(ceil)
            y_bot = y_pos(floor)
            band_h = max(2.0, y_bot - y_top)
            band_parts.append(
                f'<rect x="{x - 7:.1f}" y="{y_top:.1f}" width="14" height="{band_h:.1f}" '
                'rx="3" class="chart-band" opacity="0.28"/>'
            )
        if p.get("proj") is not None:
            py = y_pos(float(p["proj"]))
            line_proj.append(f"{x:.1f},{py:.1f}")
            if p.get("actual") is None:
                proj_dots.append(f'<circle cx="{x:.1f}" cy="{py:.1f}" r="3.5" fill="#d97757" stroke="#2d1f14" stroke-width="1.5"/>')
        if p.get("actual") is not None:
            ay = y_pos(float(p["actual"]))
            line_act.append(f"{x:.1f},{ay:.1f}")
            dots.append(f'<circle cx="{x:.1f}" cy="{ay:.1f}" r="4.5" class="chart-dot-actual"/>')

    proj_path = f'<polyline points="{" ".join(line_proj)}" class="chart-line-proj" fill="none"/>' if line_proj else ""
    act_path = f'<polyline points="{" ".join(line_act)}" class="chart-line-actual" fill="none"/>' if line_act else ""
    ticks = ""
    for i, p in enumerate(points):
        if n > 10 and i % 2 != 0 and i != n - 1:
            continue
        x = x_pos(i, n)
        ticks += f'<text x="{x:.0f}" y="{height - 10}" text-anchor="middle" class="chart-tick">W{p["week"]}</text>'
    axes = (
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{height - pad_b}" stroke="#2d1f14" stroke-width="2"/>'
        f'<line x1="{pad_l}" y1="{height - pad_b}" x2="{width - pad_r}" y2="{height - pad_b}" stroke="#2d1f14" stroke-width="2"/>'
    )
    forecast = f'<text x="{pad_l}" y="18" class="chart-annotation">Solid = actual PPR · Dashed orange = engine forecast &amp; ±1σ band (W{proj_week}–W17)</text>'
    return (
        f'<div class="chart-wrap"><svg viewBox="0 0 {width} {height}" class="tear-chart" role="img" '
        f'aria-label="Weekly fantasy points vs engine projection">'
        f"{forecast}{''.join(grid)}{axes}{''.join(band_parts)}{proj_path}{act_path}{''.join(proj_dots)}{''.join(dots)}{ticks}"
        f"</svg><p class=\"chart-watermark\">razzle.lol</p></div>"
    )


def _svg_season_chart(rows: list[dict]) -> str:
    pts = [r for r in rows if r.get("ppr") is not None]
    if len(pts) < 2:
        return '<p class="sheet-empty">Need two or more seasons with PPR totals for a career trend.</p>'
    width, height = 640, 165
    pad_l, pad_r, pad_t, pad_b = 44, 16, 22, 32
    vals = [float(r["ppr"]) for r in pts]
    y_min = max(0.0, min(vals) * 0.8)
    y_max = max(vals) * 1.08

    def x_pos(i: int) -> float:
        inner = width - pad_l - pad_r
        return pad_l + inner * i / max(1, len(pts) - 1)

    def y_pos(v: float) -> float:
        inner = height - pad_t - pad_b
        return pad_t + inner * (1.0 - (v - y_min) / max(1.0, (y_max - y_min)))

    coords = " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(vals))
    bars = ""
    for i, r in enumerate(pts):
        x = x_pos(i)
        top_y = y_pos(float(r["ppr"]))
        bars += f'<rect x="{x - 11:.0f}" y="{top_y:.0f}" width="22" height="{max(2, height - pad_b - top_y):.0f}" rx="3" class="chart-bar"/>'
        bars += f'<text x="{x:.0f}" y="{height - 10}" text-anchor="middle" class="chart-tick">{r["year"]}</text>'
    return (
        f'<div class="chart-wrap"><svg viewBox="0 0 {width} {height}" class="tear-chart" role="img" '
        f'aria-label="Season PPR totals">'
        f'<text x="{pad_l}" y="15" class="chart-annotation">Career PPR history ({pts[0]["year"]}–{pts[-1]["year"]})</text>'
        f"{bars}<polyline points=\"{coords}\" class=\"chart-line-actual\" fill=\"none\"/>"
        f"</svg><p class=\"chart-watermark\">razzle.lol</p></div>"
    )


def render_tear_sheet(ctx: PlayerSheetContext, escape: Callable[[Any], str], sample_badge_html: str) -> str:
    pos = ctx.pos or "WR"
    pos_cls = escape(pos)
    stripe = f" stripe-{pos.lower()}" if pos in ("QB", "RB", "WR", "TE") else ""
    eng = ctx.engine_summary or {}
    det = ctx.engine_detail or {}
    bd = det.get("breakdown") or {}
    val = ctx.valuation or {}
    proj_week = ctx.bio.get("__proj_week__") or bd.get("week") or 14

    # Hero equity price = Intrinsic DCF (0..10,000 scale) with Market comparison
    intrinsic = val.get("intrinsicValue")
    market = val.get("marketValue")
    edge_pct = val.get("mispricingPct")
    signal = val.get("signal") or ""
    sig_cls = "edge-pos" if (edge_pct or 0) >= 10 else ("edge-neg" if (edge_pct or 0) <= -10 else "edge-fair")

    if intrinsic is not None:
        edge_pill = (
            f'<span class="edge-pill {sig_cls}">{edge_pct:+.1f}% vs Mkt · {escape(signal)}</span>'
            if edge_pct is not None
            else '<span class="edge-pill edge-fair">Intrinsic DCF</span>'
        )
        price_html = (
            f'<p class="ticker-price">{_fmt_int(intrinsic)}</p>'
            f'<p class="ticker-price-label">Intrinsic DCF Equity Value · {edge_pill}</p>'
        )
    else:
        price = eng.get("titleOddsPp")
        price_html = (
            f'<p class="ticker-price">{escape(_fmt_num(price, 1, ""))}<span class="ticker-unit">pp</span></p>'
            f'<p class="ticker-price-label">Title odds vs replacement</p>'
            if price is not None
            else '<p class="ticker-price missing">—</p><p class="ticker-price-label">No valuation row</p>'
        )

    bio_bits = []
    age = val.get("age") if val.get("age") is not None else (ctx.season_stats or {}).get("age")
    if age is not None:
        bio_bits.append(f"Age {age}")
    if ctx.bio.get("height"):
        bio_bits.append(str(ctx.bio["height"]))
    if ctx.bio.get("weight"):
        bio_bits.append(f'{ctx.bio["weight"]} lb')
    if ctx.bio.get("college"):
        bio_bits.append(str(ctx.bio["college"]))
    draft_bits = []
    if ctx.bio.get("draftPick"):
        draft_bits.append(f'NFL Pick #{ctx.bio["draftPick"]}')
    if ctx.bio.get("rookieYear"):
        draft_bits.append(f'Class {ctx.bio["rookieYear"]}')
    if ctx.bio.get("yearsExp") is not None:
        draft_bits.append(f'{ctx.bio["yearsExp"]} yr exp')
    if val.get("intrinsicRank"):
        draft_bits.append(f'Razzle #{val["intrinsicRank"]} ({pos}{val.get("intrinsicPosRank")})')

    key_stats = [
        ("Market (Trades)", _fmt_int(market), False),
        ("Proj PPG", _fmt_num(val.get("thesisPpg") if val else eng.get("proj"), 1), False),
        ("Weekly σ", _fmt_num(val.get("weeklySd") if val else eng.get("sd"), 1), True),
        ("Leverage", f"{val['leverage']['score']} · {val['leverage']['tier']}" if val.get("leverage") else "—", False),
    ]

    header = f"""
<header class="ticker-strip card{stripe}">
  <div class="ticker-id">
    <p class="ticker-name">{escape(ctx.name)}</p>
    <p class="ticker-meta">
      <span class="pos {pos_cls}">{pos_cls}</span>
      <span class="ticker-team">{escape(ctx.team or "—")}</span>
      {f'<span class="ticker-inj">{escape(ctx.bio["injury_status"])}</span>' if ctx.bio.get("injury_status") else ""}
    </p>
    <p class="ticker-bio">{escape(" · ".join(bio_bits) or "Bio not in roster file.")}</p>
    <p class="ticker-bio faint">{escape(" · ".join(draft_bits))}</p>
  </div>
  <div class="ticker-quote">
    {price_html}
    <div class="ticker-keys">
      {"".join(
        f'<div class="ticker-key"><span class="label{" keep-case" if kc else ""}">{escape(label)}</span>'
        f'<span class="value">{escape(v)}</span></div>'
        for label, v, kc in key_stats
      )}
    </div>
  </div>
</header>
"""

    # 1. Hero Football Field + Quick Player Aura Nudge (Quantify Your Gut right on the Tear Sheet!)
    ff_section = ""
    if val:
        nudge_val = int(round(ctx.active_nudge_pct))
        thesis_bar = escape(" · ".join(ctx.thesis_summary)) if ctx.thesis_summary else "Razzle Baseline"
        nudge_form = f"""
<form method="post" action="/thesis/nudge" class="nudge-bar">
  <input type="hidden" name="nudge_gsis" value="{escape(ctx.gsis_id)}">
  <input type="hidden" name="nudge_name" value="{escape(ctx.name)}">
  <input type="hidden" name="return_to" value="/player?gsis={urllib.parse.quote(ctx.gsis_id)}&season={ctx.season}">
  <label class="nudge-label">Gut nudge on {escape(ctx.name)}:
    <input type="range" name="nudge_pct" min="-25" max="25" step="5" value="{nudge_val}"
      oninput="this.nextElementSibling.textContent=(this.value>0?'+':'')+this.value+'%'">
    <strong class="nudge-readout">{nudge_val:+d}%</strong>
  </label>
  <button type="submit" class="primary btn-sm">Apply</button>
  <button type="button" class="btn-export btn-sm" data-open-drawer>Tune 8 Levers ⚙</button>
</form>
<p class="sheet-note" style="margin-bottom:0;">Active model: <strong>{thesis_bar}</strong></p>
"""
        ff_section = _section(
            "Valuation Football Field (4-Pillar CBV Framework)",
            render_football_field_svg(val, escape) + nudge_form,
        )

    # 2. Staff Desk Notes (Real, data-backed staff observations — zero AI copy, zero Sample stub)
    staff_section = ""
    if ctx.staff_notes:
        cards = []
        for note in ctx.staff_notes:
            cards.append(
                f'<div class="staff-note staff-{escape(note.get("tone", "razzle"))}">'
                f'<p class="staff-who">{escape(note.get("icon", ""))} {escape(note.get("staff", "Staff"))} '
                f'<span class="staff-role">{escape(note.get("role", ""))}</span></p>'
                f'<p class="staff-body">{escape(note.get("body", ""))}</p>'
                "</div>"
            )
        staff_section = _section("Film-Room Desk Notes", '<div class="staff-notes-grid">' + "".join(cards) + "</div>")

    # 3. DCF Cash-Flow Accounting Schedule (Show Your Work — real year-by-year math!)
    dcf_section = ""
    cfs = ((val.get("pillars") or {}).get("income") or {}).get("cashFlows") or []
    if cfs:
        cf_rows = "".join(
            f"<tr><td>{r['year']}</td><td class='num'>{r['age']:.1f}</td>"
            f"<td class='num'>{r['ppg']:.1f}</td><td class='num'>{r['par']:.1f}</td>"
            f"<td class='num'>{r['ageFactor']:.2f}×</td><td class='num'>{r['discountFactor']:.3f}</td>"
            f"<td class='num'><strong>{r['pvPar']:.1f}</strong></td></tr>"
            for r in cfs
        )
        cost_p = (val.get("pillars") or {}).get("cost") or {}
        dcf_table = (
            "<table class='sheet-table compact'><thead><tr>"
            "<th>Year</th><th class='num'>Age</th><th class='num'>Proj PPG</th><th class='num'>Annual PAR</th>"
            "<th class='num'>Age Curve</th><th class='num'>Disc Factor</th><th class='num'>PV(PAR)</th>"
            "</tr></thead><tbody>"
            + cf_rows
            + "</tbody></table>"
            + f"<p class='sheet-note'>Total PV(PAR): <strong>{val['pillars']['income']['pvPar']:.1f}</strong> · "
            f"Factor tilt: <strong>{val.get('factorTilt', 1.0):.2f}×</strong> · "
            f"Cost Approach ({escape(cost_p.get('label', ''))}): NFL Capital {_fmt_int(cost_p.get('nflCapitalVal'))} "
            f"({int(round((cost_p.get('nflCapitalWeight') or 0)*100))}% wt) + Replacement {_fmt_int(cost_p.get('replacementVal'))}.</p>"
        )
        dcf_section = _disclosure("Income Approach — DCF Cash-Flow Schedule", "Show your work · Year-by-year PAR", dcf_table, opened=True)

    # 4. Charts (Weekly actuals + forecast ±1σ, Career PPR)
    performance = _section(
        "Price & performance",
        _svg_weekly_chart(ctx.weekly_chart, proj_week) + _svg_season_chart(ctx.season_chart),
        "Recorded nflverse PPR vs Bayesian weekly forecast and ±1σ volatility band.",
    )

    # 5. Comparable Players (Aligned 4-column Trading Comps table — zero awkward wrapping!)
    comp_rows = ""
    for c in ctx.comps:
        if "marketValue" in c:
            comp_rows += (
                f'<tr><td><a href="/player?gsis={escape(c["gsisId"])}&season={ctx.season}">'
                f'<strong>{escape(c.get("name") or c["gsisId"])}</strong></a> '
                f'<span class="meta">{escape(c.get("team") or "")} · {escape(_fmt_num(c.get("age"), 0))}y</span></td>'
                f'<td class="num nowrap">{c["similarity"]}%</td>'
                f'<td class="num nowrap">{_fmt_int(c.get("marketValue"))}</td>'
                f'<td class="num nowrap"><strong>{_fmt_int(c.get("intrinsicValue"))}</strong></td></tr>'
            )
        else:
            comp_rows += (
                f'<tr><td><a href="/player?gsis={escape(c["gsisId"])}&season={ctx.season}">'
                f'<strong>{escape(c.get("name") or c["gsisId"])}</strong></a></td>'
                f'<td class="num">—</td><td class="num">{escape(_fmt_num(c.get("titleOddsPp"), 1))} pp</td>'
                f'<td class="num">{escape(_fmt_num(c.get("ros"), 1))}</td></tr>'
            )
    comps = _section(
        "Comparable players (Trading Comps)",
        "<table class='sheet-table compact'><thead><tr><th>Peer</th><th class='num'>Match</th><th class='num'>Mkt</th><th class='num'>DCF</th></tr></thead><tbody>"
        + (comp_rows or "<tr><td colspan='4'>No peer comps found.</td></tr>")
        + "</tbody></table>",
    )

    # 6. In-League Precedent Trades (if player was traded in user's connected Sleeper league)
    trades_section = ""
    if ctx.in_league_trades:
        t_items = "".join(
            f"<li><strong>W{t['week']}</strong>: {escape(t['summary'])} "
            f"<span class='meta'>({escape(t.get('deltaLabel', ''))})</span></li>"
            for t in ctx.in_league_trades[:6]
        )
        trades_section = _section("In-League Precedent Trades", f"<ul class='comp-list'>{t_items}</ul>")

    # 7. Football Inputs (One click down — progressive disclosure!)
    val_rows = ""
    if bd:
        val_rows = "<table class='sheet-table'><tbody>"
        for label, key in (
            ("Receiving FP", "recFp"),
            ("Rushing FP", "rushFp"),
            ("Passing FP", "passFp"),
            ("Mean if active", "mean"),
            ("Team expected pts", "teamExpectedPts"),
            ("Yards multiplier", "matchupYardsMult"),
            ("TD multiplier", "matchupTdMult"),
            ("Team dropbacks", "dropbacks"),
            ("Team carries", "carries"),
            ("Team targets", "targets"),
        ):
            val_rows += f"<tr><th>{escape(label)}</th><td class='num'>{escape(_fmt_num(bd.get(key), 2))}</td></tr>"
        val_rows += "</tbody></table>"
    else:
        val_rows = "<p class='sheet-empty'>Derived from live 2024–2026 nflverse accounting + compiled league scoring.</p>"
    valuation_inputs = _disclosure(f"Football inputs · Accounting & Model (W{proj_week})", "One click down", val_rows, opened=False)

    pct = det.get("percentiles") or {}
    radar = val.get("radar") or {}
    usage_body = "<table class='sheet-table'><tbody>"
    for label, pval in (
        ("Production percentile", radar.get("production")),
        ("Opportunity / Volume percentile", radar.get("volume")),
        ("Efficiency percentile", radar.get("efficiency")),
        ("Consistency / Floor percentile", radar.get("consistency")),
        ("Age runway percentile", radar.get("ageRunway")),
        ("Draft capital percentile", radar.get("draftCapital")),
    ):
        if pval is not None:
            usage_body += f"<tr><th>{escape(label)}</th><td class='num'><strong>P{int(pval)}</strong></td></tr>"
    for label, key, v, pctl_key in (
        ("Target share", "tgtShare", bd.get("tgtShare"), "tgtShare"),
        ("Rush share", "rushShare", bd.get("rushShare"), "rushShare"),
        ("Catch rate", "catchRate", bd.get("catchRate"), None),
        ("Yards per target", "ypt", bd.get("ypt"), None),
        ("Yards per carry", "ypc", bd.get("ypc"), None),
        ("Yards per attempt", "ypa", bd.get("ypa"), None),
    ):
        if v is not None:
            pctl = pct.get(pctl_key) if pctl_key else None
            pctl_txt = f" <span class='pct-rank'>P{pctl}</span>" if pctl is not None else ""
            usage_body += f"<tr><th>{escape(label)}</th><td class='num'>{escape(_fmt_num(v, 3))}{pctl_txt}</td></tr>"
    usage_body += "</tbody></table>"
    usage = _disclosure("Usage, efficiency & 6-axis profile", "Positional percentiles", usage_body, opened=True)

    wk_row = next((r for r in (det.get("weekly") or []) if r.get("week") == proj_week), {})
    lev = val.get("leverage") or {}
    risk_body = f"""
<table class="sheet-table"><tbody>
<tr><th>Weekly σ</th><td class="num">{escape(_fmt_num(val.get("weeklySd") if val else eng.get("sd")))}</td></tr>
<tr><th>Floor (μ−σ)</th><td class="num">{escape(_fmt_num(wk_row.get("floor") if wk_row else (max(0.0, (val.get("thesisPpg") or 0) - (val.get("weeklySd") or 0)) if val else None)))}</td></tr>
<tr><th>Ceiling (μ+σ)</th><td class="num">{escape(_fmt_num(wk_row.get("ceiling") if wk_row else (((val.get("thesisPpg") or 0) + (val.get("weeklySd") or 0)) if val else None)))}</td></tr>
<tr><th>Empirical Leverage</th><td class="num">{escape(f"{lev.get('score')} ({lev.get('tier')})" if lev else "—")}</td></tr>
<tr><th>Team Scoring Share</th><td class="num">{escape(f"{lev.get('teamSharePct')}%" if lev else "—")}</td></tr>
<tr><th>Injury (Sleeper)</th><td>{escape(ctx.bio.get("injury_status") or ctx.bio.get("status") or "Active / Healthy")}</td></tr>
</tbody></table>
<p class="sheet-note">{escape(lev.get("note") or "")}</p>
"""
    risk = _section("Risk & empirical leverage", risk_body)

    sched_rows = ""
    eng_up_by_wk = {int(r["week"]): r for r in (det.get("upcoming") or []) if r.get("week") is not None}
    live_sched = ctx.bio.get("__upcoming_sched__") or []
    if live_sched:
        for row in live_sched:
            wk = int(row["week"])
            eu = eng_up_by_wk.get(wk) or {}
            ha = "vs " if row.get("homeSign") == 1 else "@ "
            sched_rows += (
                f"<tr><td>W{wk}</td><td>{ha}{escape(row.get('opponent') or '')}</td>"
                f"<td class='num'>{escape(_fmt_num(eu.get('teamPts'), 1))}</td>"
                f"<td class='num'>{escape(_fmt_num(eu.get('yardsMult'), 3))}</td>"
                f"<td class='num'>{escape(_fmt_num(eu.get('tdMult'), 3))}</td></tr>"
            )
    else:
        for row in det.get("upcoming") or []:
            if int(row.get("week") or 0) < int(proj_week):
                continue
            sched_rows += (
                f"<tr><td>W{row['week']}</td><td>{escape(row.get('opp') or '')}</td>"
                f"<td class='num'>{escape(_fmt_num(row.get('teamPts'), 1))}</td>"
                f"<td class='num'>{escape(_fmt_num(row.get('yardsMult'), 3))}</td>"
                f"<td class='num'>{escape(_fmt_num(row.get('tdMult'), 3))}</td></tr>"
            )
    schedule = _disclosure(
        f"Schedule & matchup (W{proj_week}–W17)",
        "Remaining games",
        "<table class='sheet-table'><thead><tr><th>Wk</th><th>Opp</th><th>Team E[pts]</th>"
        "<th>Yds mult</th><th>TD mult</th></tr></thead><tbody>"
        + (sched_rows or "<tr><td colspan='5'>No remaining regular-season games.</td></tr>")
        + "</tbody></table>",
        opened=False,
    )

    fin_head = "<table class='sheet-table'><thead><tr><th>Season</th><th>Team</th><th>GP</th><th>PPR</th><th>PPG</th></tr></thead><tbody>"
    fin_rows = ""
    for r in ctx.career_rows:
        fin_rows += (
            f"<tr><td>{r['year']}</td><td>{escape(r.get('team') or '')}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('gp'), 0))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('ppr'), 1))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('ppg'), 1))}</td></tr>"
        )
    financials = _disclosure("Career financials (2015–2026)", f"{len(ctx.career_rows)} seasons", fin_head + fin_rows + "</tbody></table>", opened=True)

    log_head = "<table class='sheet-table compact'><thead><tr><th>Wk</th><th>Opp</th><th>PPR</th><th>TGT</th><th>REC</th><th>RY</th><th>PY</th></tr></thead><tbody>"
    log_rows = ""
    for r in ctx.game_log:
        log_rows += (
            f"<tr><td>{r['week']}</td><td>{escape(r.get('opp') or '')}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('ppr'), 1))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('tgt'), 0))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('rec'), 0))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('ry'), 0))}</td>"
            f"<td class='num'>{escape(_fmt_num(r.get('py'), 0))}</td></tr>"
        )
    game_log = _disclosure("Game log", f"{ctx.season} weekly ledger", log_head + (log_rows or "<tr><td colspan='7'>No weekly rows.</td></tr>") + "</tbody></table>", opened=False)

    league = ""
    lg_name = ctx.bio.get("__league_name__") or ""
    if ctx.league_owners:
        lg_bit = f" ({escape(lg_name)})" if lg_name else ""
        league = _section("Your league", f"<p>Rostered on: <strong>{escape(', '.join(ctx.league_owners))}</strong>{lg_bit}</p>")
    elif lg_name:
        league = _section("Your league", f"<p class='sheet-note'>Currently unrostered (Free Agent) in <strong>{escape(lg_name)}</strong>.</p>")
    elif ctx.kind == "nfl_skill":
        league = _section("Your league", "<p class='sheet-note'>Connect a Sleeper league on <a href='/home'>Home</a> to see roster ownership &amp; trade fits here.</p>")

    notes_html = "".join(f"<p class='sheet-note'>{escape(n)}</p>" for n in ctx.notes)
    source = f'<p class="source-line">Sources: <a href="{escape(ctx.source_url)}">nflverse regular season</a> · FantasyCalc live completed trades</p>' if ctx.source_url else ""

    return f"""
<div class="tear-sheet">
{header}
{ff_section}
{staff_section}
<div class="tear-grid">
  <div class="tear-main">{dcf_section}{performance}{financials}{game_log}</div>
  <div class="tear-side">{comps}{trades_section}{usage}{risk}{valuation_inputs}{schedule}{league}</div>
</div>
{notes_html}
{source}
</div>
"""


def render_college_tear(ctx: PlayerSheetContext, escape: Callable, sample_badge_html: str) -> str:
    rows = ""
    if ctx.season_stats:
        for key, label in (
            ("team", "School"),
            ("conference", "Conference"),
            ("pos", "Position"),
            ("gp", "GP"),
            ("ty", "Total yds"),
            ("td", "Total TD"),
            ("py", "Pass yds"),
            ("ptd", "Pass TD"),
            ("ry", "Rush yds"),
            ("rtd", "Rush TD"),
            ("rey", "Rec yds"),
            ("retd", "Rec TD"),
        ):
            if ctx.season_stats.get(key) is not None and ctx.season_stats.get(key) != "":
                rows += f"<tr><th>{label}</th><td class='num'>{escape(ctx.season_stats[key])}</td></tr>"
    body = f"<table class='sheet-table'><tbody>{rows}</tbody></table>" if rows else "<p class='sheet-empty'>No college stat row.</p>"
    header = (
        f'<header class="ticker-strip card stripe-qb">'
        f'<div class="ticker-id"><p class="ticker-name">{escape(ctx.name)}</p>'
        f'<p class="ticker-meta"><span class="badge prospect">PROSPECT</span> '
        f'<span class="pos {escape(ctx.pos)}">{escape(ctx.pos)}</span> '
        f'<span class="ticker-team">{escape(ctx.team)}</span></p></div></header>'
    )
    return header + _section(f"{ctx.season} College Accounting Ledger", body)


def render_sparse_card(title: str, lines: list[str], escape: Callable) -> str:
    return "<section class='card'>" + f"<p class='ticker-name'>{escape(title)}</p>" + "".join(
        f"<p class='sheet-note'>{escape(line)}</p>" for line in lines
    ) + "</section>"
