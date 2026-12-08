"""Equity-style 3-mode player tear sheet: Headshots, Valuation Bridge, Quantified Intel Ledger, and 4-Pillar CBV."""

from __future__ import annotations

import json
import math
from typing import Any, Callable
import urllib.parse


def _tip(key: str, label: str = "") -> str:
    try:
        from razzle.glossary import glossary_tip
        return glossary_tip(key, label)
    except Exception:
        btn = f'<button type="button" class="gl-tip-btn" data-glossary="{key}" aria-label="Explain {label or key}">?</button>'
        return f'<span class="gl-tip-wrap">{label} {btn}</span>' if label else btn


def _safe_json(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")

from razzle.headshots import headshot_url_for_player, resolve_sleeper_player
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
    intel_summary: dict[str, Any] | None = None,
    team_ripples: list[dict[str, Any]] | None = None,
    poller_status: dict[str, Any] | None = None,
    val_mode: str = "dynasty",
    view_mode: str = "sheet",
    load_pack: Callable[[int], dict | None],
    catalog_years: set[int],
    week_pack_loader: Callable[[int], dict | None],
) -> PlayerSheetContext:
    meta_all = load_player_meta()
    bio = dict(meta_all.get(gsis) or {})
    eff_name = name or (season_player or {}).get("name") or bio.get("name") or gsis
    eff_pos = pos or (season_player or {}).get("pos") or bio.get("pos") or ""
    eff_team = (team or (season_player or {}).get("team") or bio.get("team") or "").upper()

    # Unified Sleeper fallback (fixes blank gsis_id for 2023+ rookies like Puka Nacua)
    sl_resolved = resolve_sleeper_player(gsis_id=gsis, name=eff_name, pos=eff_pos, sleeper_id=sleeper_id)
    eff_sleeper_id = sleeper_id or (sl_resolved.get("sleeper_id") if sl_resolved else "") or str((valuation or {}).get("sleeperId") or "")
    jersey = ""
    if sl_resolved and sl_resolved.get("number") not in (None, ""):
        jersey = str(sl_resolved["number"])
    elif valuation and valuation.get("jerseyNumber") not in (None, ""):
        jersey = str(valuation["jerseyNumber"])

    if sleeper_rec:
        for key in ("injury_status", "status"):
            if sleeper_rec.get(key):
                bio[key] = sleeper_rec[key]
    elif sl_resolved:
        for key in ("injury_status", "status", "injury_body_part", "injury_notes"):
            if sl_resolved.get(key):
                bio[key] = sl_resolved[key]

    detail_all = load_engine_details()
    detail = detail_all.get(gsis)
    notes = []
    if not valuation and not engine_summary:
        notes.append("Valuation engine has no row for this player yet.")

    career = career_for_gsis(gsis, catalog_years, load_pack)
    game_log = game_log_for_gsis(gsis, season, week_pack_loader)
    proj_week = 14

    # Pull real remaining schedule for this player's team (W14..W17)
    sched_rows = [
        r for r in load_nfl_schedule(season)
        if str(r.get("team") or "").upper() == eff_team and int(r.get("week") or 0) >= proj_week
    ]
    sched_rows.sort(key=lambda r: int(r["week"]))
    upcoming_weeks = [int(r["week"]) for r in sched_rows] if sched_rows else list(range(proj_week, 18))

    live_ppg = float(valuation["thesisPpg"]) if valuation and valuation.get("thesisPpg") is not None else None
    live_sd = float(valuation["weeklySd"]) if valuation and valuation.get("weeklySd") is not None else None
    wk_probs = (intel_summary or {}).get("weekPlayProbs") or ((valuation or {}).get("intel") or {}).get("weekPlayProbs") or {}
    weekly_chart = weekly_actuals_chart(
        game_log,
        (detail or {}).get("weekly"),
        proj_week,
        live_ppg=live_ppg,
        live_sd=live_sd,
        upcoming_weeks=upcoming_weeks,
        week_play_probs=wk_probs,
    )
    season_chart = [{"year": r["year"], "ppr": r.get("ppr"), "gp": r.get("gp")} for r in career]
    bio["__proj_week__"] = proj_week
    bio["__upcoming_sched__"] = sched_rows

    comps = []
    if valuation and (valuation.get("pillars") or {}).get("comps", {}).get("peers"):
        comps = valuation["pillars"]["comps"]["peers"]
    elif engine_summary and gsis:
        full = engine_summary.get("__full_index__") or {}
        comps = engine_comps(gsis, eff_pos, {}, full)

    owners = []
    league_name = ""
    if league_snapshot:
        league_name = str(((league_snapshot.get("league") or {}).get("name")) or "")
        from razzle.market import norm_name

        want_norm = norm_name(eff_name)
        for team_row in league_snapshot.get("teams") or []:
            label = team_row.get("label") or ""
            matched = False
            for key in ("starters", "bench"):
                for entry in team_row.get(key) or []:
                    pid, ename = entry if isinstance(entry, tuple) else (None, str(entry))
                    if eff_sleeper_id and pid and str(pid) == str(eff_sleeper_id):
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

    headshot_url = (valuation or {}).get("headshotUrl") or headshot_url_for_player(
        gsis, sleeper_id=eff_sleeper_id, name=eff_name, pos=eff_pos, team=eff_team
    )
    clean_view = view_mode if view_mode in ("sheet", "terminal", "film") else "sheet"

    return PlayerSheetContext(
        kind="nfl_skill",
        name=eff_name,
        pos=eff_pos,
        team=eff_team,
        gsis_id=gsis,
        sleeper_id=eff_sleeper_id,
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
        headshot_url=headshot_url,
        jersey_number=jersey,
        val_mode=val_mode or "dynasty",
        view_mode=clean_view,
        intel_summary=intel_summary or ((valuation or {}).get("intel") or {}),
        team_ripples=team_ripples or [],
        poller_status=poller_status or {},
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


def _fmt_signed_int(value) -> str:
    if value is None:
        return "—"
    n = int(round(float(value)))
    if n == 0:
        return "0"
    return f"{n:+,}"


def _section(title: str, body: str, note: str = "", *, extra_cls: str = "", block_id: str = "", tip_key: str = "") -> str:
    note_html = f'<p class="sheet-note">{note}</p>' if note else ""
    cls = f"sheet-section card {extra_cls}".strip()
    id_attr = f' id="{block_id}"' if block_id else ""
    title_html = f"{title} {_tip(tip_key)}" if tip_key else title
    return f'<section class="{cls}"{id_attr}><p class="kicker">{title_html}</p>{note_html}{body}</section>'


def _disclosure(title: str, subtitle: str, body: str, *, opened: bool = False, extra_cls: str = "") -> str:
    open_attr = " open" if opened else ""
    sub_html = f'<span class="disc-sub">{subtitle}</span>' if subtitle else ""
    cls = f"sheet-section card sheet-disclosure {extra_cls}".strip()
    return (
        f'<details class="{cls}"{open_attr}>'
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

    x_max = max(2000.0, max(all_nums) * 1.12)
    x_max = math.ceil(x_max / 1000.0) * 1000.0 if x_max > 1000 else 2000.0
    width, height = 700, 224
    pad_l, pad_r, pad_t, pad_b = 172, 34, 38, 32
    inner_w = width - pad_l - pad_r

    def x_pos(v: float) -> float:
        return pad_l + inner_w * max(0.0, min(1.0, float(v) / x_max))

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


def _svg_radar_chart(radar: dict[str, int], name: str, escape: Callable[[Any], str]) -> str:
    """Compact 6-axis positional percentile spider chart for Film Room & Scouting Dossier."""
    if not radar:
        return '<p class="sheet-empty">Percentile profile unavailable.</p>'
    axes = [
        ("Production", int(radar.get("production", 50))),
        ("Volume", int(radar.get("volume", 50))),
        ("Efficiency", int(radar.get("efficiency", 50))),
        ("Floor", int(radar.get("consistency", 50))),
        ("Age Runway", int(radar.get("ageRunway", 50))),
        ("Draft Cap", int(radar.get("draftCapital", 50))),
    ]
    cx, cy, r = 150.0, 126.0, 82.0
    rings = ""
    for frac in (0.33, 0.66, 1.0):
        pts = []
        for i in range(6):
            ang = -math.pi / 2 + i * (2 * math.pi / 6)
            pts.append(f"{cx + r * frac * math.cos(ang):.1f},{cy + r * frac * math.sin(ang):.1f}")
        rings += f'<polygon points="{" ".join(pts)}" fill="none" stroke="#c4b5a5" stroke-width="1" stroke-dasharray="3 3"/>'

    spokes = ""
    labels = ""
    poly = []
    dots = ""
    for i, (lbl, pct) in enumerate(axes):
        ang = -math.pi / 2 + i * (2 * math.pi / 6)
        x_end = cx + r * math.cos(ang)
        y_end = cy + r * math.sin(ang)
        spokes += f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="#c4b5a5" stroke-width="1"/>'
        frac = max(0.08, min(1.0, pct / 100.0))
        px = cx + r * frac * math.cos(ang)
        py = cy + r * frac * math.sin(ang)
        poly.append(f"{px:.1f},{py:.1f}")
        dots += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#d97757" stroke="#2d1f14" stroke-width="1.6"/>'
        lx = cx + (r + 22) * math.cos(ang)
        ly = cy + (r + 18) * math.sin(ang) + 4
        anchor = "middle" if abs(math.cos(ang)) < 0.25 else ("start" if math.cos(ang) > 0 else "end")
        labels += (
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" '
            f'font-family="Space Mono, monospace" font-size="10" font-weight="700" fill="#2d1f14">'
            f'{escape(lbl)} P{pct}</text>'
        )

    return (
        '<div class="chart-wrap radar-mini-wrap">'
        '<svg viewBox="0 0 300 250" class="tear-chart radar-mini-svg" role="img" '
        f'aria-label="{escape(name)} 6-axis percentile radar">'
        '<rect x="0" y="0" width="300" height="250" fill="#f7efe5" rx="8"/>'
        f'{rings}{spokes}'
        f'<polygon points="{" ".join(poly)}" fill="#d97757" fill-opacity="0.28" stroke="#d97757" stroke-width="2.4"/>'
        f'{dots}{labels}'
        '</svg></div>'
    )


def _svg_weekly_chart(points: list[dict], proj_week: int) -> str:
    if not points:
        return '<p class="sheet-empty">No weekly game log in nflverse for this season yet.</p>'
    width, height = 640, 232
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
    y_min = 0.0
    y_max = max(max(vals) + 2.5, 14.0)

    def x_pos(i: int, n: int) -> float:
        inner = width - pad_l - pad_r
        return pad_l + (inner * i / max(1, n - 1))

    def y_pos(v: float) -> float:
        inner = height - pad_t - pad_b
        return pad_t + inner * (1.0 - (v - y_min) / (y_max - y_min))

    n = len(points)
    band_parts = []
    dnp_parts = []
    line_proj = []
    act_segments: list[list[str]] = []
    cur_seg: list[str] = []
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
        if p.get("dnp"):
            if cur_seg:
                act_segments.append(cur_seg)
                cur_seg = []
            dnp_parts.append(
                f'<rect x="{x - 9:.1f}" y="{pad_t}" width="18" height="{height - pad_b - pad_t:.1f}" '
                'fill="#b63d2d" opacity="0.09" rx="3"/>'
                f'<text x="{x:.1f}" y="{height - pad_b - 6:.1f}" text-anchor="middle" '
                'font-family="Space Mono, monospace" font-size="8" font-weight="700" fill="#a23b2c">DNP</text>'
            )
            continue

        if p.get("forecast"):
            if cur_seg:
                act_segments.append(cur_seg)
                cur_seg = []
            if float(p.get("playProb", 1.0)) <= 0.01:
                dnp_parts.append(
                    f'<rect x="{x - 9:.1f}" y="{pad_t}" width="18" height="{height - pad_b - pad_t:.1f}" '
                    'fill="#b63d2d" opacity="0.16" rx="3"/>'
                    f'<text x="{x:.1f}" y="{height - pad_b - 6:.1f}" text-anchor="middle" '
                    'font-family="Space Mono, monospace" font-size="8" font-weight="700" fill="#a23b2c">OUT</text>'
                )
            elif p.get("proj") is not None and p.get("sd") is not None:
                floor = max(0.0, float(p["proj"]) - float(p["sd"]))
                ceil = float(p["proj"]) + float(p["sd"])
                y_top = y_pos(ceil)
                y_bot = y_pos(floor)
                band_h = max(2.0, y_bot - y_top)
                band_parts.append(
                    f'<rect x="{x - 7:.1f}" y="{y_top:.1f}" width="14" height="{band_h:.1f}" '
                    'rx="3" class="chart-band" opacity="0.28"/>'
                )
                py = y_pos(float(p["proj"]))
                line_proj.append(f"{x:.1f},{py:.1f}")
                proj_dots.append(f'<circle cx="{x:.1f}" cy="{py:.1f}" r="3.8" fill="#d97757" stroke="#2d1f14" stroke-width="1.5"/>')
            continue

        if p.get("actual") is not None:
            ay = y_pos(float(p["actual"]))
            cur_seg.append(f"{x:.1f},{ay:.1f}")
            dots.append(f'<circle cx="{x:.1f}" cy="{ay:.1f}" r="4.5" class="chart-dot-actual"/>')

    if cur_seg:
        act_segments.append(cur_seg)

    proj_path = f'<polyline points="{" ".join(line_proj)}" class="chart-line-proj" fill="none"/>' if len(line_proj) >= 2 else ""
    act_paths = "".join(
        f'<polyline points="{" ".join(seg)}" class="chart-line-actual" fill="none"/>'
        for seg in act_segments if len(seg) >= 2
    )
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
    forecast = f'<text x="{pad_l}" y="18" class="chart-annotation">Solid = W1–13 actuals · Shaded red = DNP/OUT · Orange = W{proj_week}–W17 forecast ±1σ</text>'
    return (
        f'<div class="chart-wrap"><svg viewBox="0 0 {width} {height}" class="tear-chart" role="img" '
        f'aria-label="Weekly fantasy points vs engine projection">'
        f"{forecast}{''.join(grid)}{''.join(dnp_parts)}{axes}{''.join(band_parts)}{proj_path}{act_paths}{''.join(proj_dots)}{''.join(dots)}{ticks}"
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


def _agent_icon(agent: str) -> str:
    return {
        "Dr. Dolphin": "🐬",
        "Octo": "🐙",
        "Hawkeye": "🎯",
        "Atlas": "📚",
        "Bones": "🦴",
        "Razzle": "🐯",
    }.get(agent, "📋")


def _render_valuation_bridge(
    ctx: PlayerSheetContext,
    val: dict[str, Any],
    return_to: str,
    escape: Callable[[Any], str],
) -> str:
    bridge = val.get("valuationBridge") or {}
    if not bridge:
        return ""
    healthy = int(bridge.get("healthyBase") or 0)
    gut_d = int(bridge.get("gutDelta") or 0)
    avail_d = int(bridge.get("availabilityDelta") or 0)
    news_d = int(bridge.get("newsDelta") or 0)
    final_v = int(bridge.get("finalIntrinsic") or 0)
    market_v = val.get("marketValue")
    mode_lbl = "Redraft ROS (W14–W17)" if ctx.val_mode == "redraft" else "Dynasty (2026 ROS + 2027–2030)"

    def _dcls(n: int) -> str:
        return "delta-pos" if n > 0 else ("delta-neg" if n < 0 else "delta-flat")

    avail_sub = bridge.get("returnLabel") or "Active · 4/4 ROS games"
    if float(bridge.get("year1RecoveryPct") or 0.0) < 0 and ctx.val_mode == "dynasty":
        avail_sub += f" · {bridge['year1RecoveryPct']:+.1f}% 2027 recovery"
    news_sub = f"{bridge.get('rosPpgDeltaPct', 0.0):+.1f}% ROS PPG from active intel" if abs(float(bridge.get("rosPpgDeltaPct") or 0.0)) > 0.01 else "No active role/scheme delta"
    gut_sub = f"Player nudge {ctx.active_nudge_pct:+.0f}%" if abs(ctx.active_nudge_pct) > 0.1 else "Baseline (0% nudge)"

    ov = (ctx.intel_summary or {}).get("override") or {}
    ov_status = str(ov.get("status_override") or "")
    ov_ret = ov.get("return_week_override")
    ov_ppg = "" if ov.get("ros_ppg_delta_pct") is None else str(ov.get("ros_ppg_delta_pct"))
    ov_rec = "" if ov.get("year1_recovery_pct") is None else str(ov.get("year1_recovery_pct"))
    ov_note = str(ov.get("note") or "")
    ov_badge = '<span class="intel-pill pill-warn">GM Override Active</span>' if bridge.get("hasOverride") else ""

    status_opts = "".join(
        f'<option value="{escape(opt)}"{" selected" if ov_status == opt else ""}>{escape(lbl)}</option>'
        for opt, lbl in (
            ("", "Auto (Live Feeds)"),
            ("Active", "Active (Healthy)"),
            ("Questionable", "Questionable"),
            ("Doubtful", "Doubtful"),
            ("Out", "Out (This Week)"),
            ("IR", "IR (Short-Term)"),
            ("Season-Ending IR", "Season-Ending IR (Out for 2026)"),
        )
    )
    ret_opts = "".join(
        f'<option value="{val_opt}"{" selected" if str(ov_ret if ov_ret is not None else "") == val_opt else ""}>{lbl}</option>'
        for val_opt, lbl in (
            ("", "Auto"),
            ("14", "Week 14 (Now)"),
            ("15", "Week 15"),
            ("16", "Week 16"),
            ("17", "Week 17"),
            ("99", "Out for 2026 (2027 Return)"),
        )
    )

    is_redraft = ctx.val_mode == "redraft"
    has_sess_ov = bool((ctx.intel_summary or {}).get("hasSessionOverride") or bridge.get("hasOverride"))
    sess_badge = (
        '<span class="session-note-pill">Private to your session</span>'
        if has_sess_ov
        else ""
    )
    y27_field = (
        ""
        if is_redraft
        else (
            f'<label>2027 Recovery %'
            f'<input type="number" name="year1_recovery_pct" step="1" min="-25" max="0" placeholder="Auto" value="{escape(ov_rec)}">'
            f'</label>'
        )
    )
    note_placeholder = (
        "e.g. Coach confirmed out through Week 17"
        if is_redraft
        else "e.g. Coach confirmed done until 2027 camp"
    )

    rd = val.get("relativeDominance") or {}
    pl = val.get("pillars") or {}
    share_obj = {
        "name": ctx.name,
        "pos": ctx.pos,
        "team": ctx.team,
        "mode": ctx.val_mode,
        "intrinsic": final_v,
        "market": market_v,
        "edgePct": val.get("mispricingPct"),
        "signal": val.get("signal") or "",
        "ppg": val.get("thesisPpg"),
        "sd": val.get("weeklySd"),
        "vorpAvg": rd.get("weeklyVorpAvg"),
        "vorpBadge": rd.get("badgeText") or "",
        "bridge": {
            "healthyBase": healthy,
            "availabilityDelta": avail_d,
            "newsDelta": news_d,
            "gutDelta": gut_d,
            "finalIntrinsic": final_v,
        },
        "pillars": {
            "income": (pl.get("income") or {}).get("mid"),
            "comps": (pl.get("comps") or {}).get("mid"),
            "precedent": (pl.get("precedent") or {}).get("mid"),
            "cost": (pl.get("cost") or {}).get("mid"),
        },
    }

    bridge_html = f"""
<script type="application/json" id="rz-player-share-data">{_safe_json(share_obj)}</script>
<div class="bridge-grid">
  <div class="bridge-step">
    <span class="bridge-lbl">Healthy Base</span>
    <strong class="bridge-val">{healthy:,}</strong>
    <span class="bridge-sub">{escape(mode_lbl)}</span>
  </div>
  <div class="bridge-arrow">→</div>
  <div class="bridge-step">
    <span class="bridge-lbl">Availability / Injury</span>
    <strong class="bridge-val {_dcls(avail_d)}">{_fmt_signed_int(avail_d)}</strong>
    <span class="bridge-sub">{escape(avail_sub)}</span>
  </div>
  <div class="bridge-arrow">→</div>
  <div class="bridge-step">
    <span class="bridge-lbl">News &amp; Role Intel</span>
    <strong class="bridge-val {_dcls(news_d)}">{_fmt_signed_int(news_d)}</strong>
    <span class="bridge-sub">{escape(news_sub)}</span>
  </div>
  <div class="bridge-arrow">→</div>
  <div class="bridge-step">
    <span class="bridge-lbl">Your Gut</span>
    <strong class="bridge-val {_dcls(gut_d)}">{_fmt_signed_int(gut_d)}</strong>
    <span class="bridge-sub">{escape(gut_sub)}</span>
  </div>
  <div class="bridge-arrow">=</div>
  <div class="bridge-step bridge-final">
    <span class="bridge-lbl">Final Intrinsic</span>
    <strong class="bridge-val">{final_v:,}</strong>
    <span class="bridge-sub">Market: {_fmt_int(market_v)}</span>
  </div>
</div>
<div class="share-action-bar">
  <button type="button" class="share-btn" data-player-copy-md>Copy Reddit Table</button>
  <button type="button" class="share-btn primary-subtle" data-player-save-png>Save 2x PNG Card</button>
  {sess_badge}
</div>
<details class="override-drawer"{' open' if has_sess_ov else ''}>
  <summary class="override-summary">Override Dr. Dolphin / Return Timeline {ov_badge} <span class="session-note-pill">Private to your session</span></summary>
  <form method="post" action="/api/intel/override" class="override-form">
    <input type="hidden" name="gsis_id" value="{escape(ctx.gsis_id)}">
    <input type="hidden" name="return_to" value="{escape(return_to)}">
    <label>Status
      <select name="status_override">{status_opts}</select>
    </label>
    <label>Expected Return
      <select name="return_week_override">{ret_opts}</select>
    </label>
    <label>ROS PPG %
      <input type="number" name="ros_ppg_delta_pct" step="1" min="-45" max="35" placeholder="Auto" value="{escape(ov_ppg)}">
    </label>
    {y27_field}
    <label class="span-2">Your Desk Note (Private to your session)
      <input type="text" name="note" placeholder="{escape(note_placeholder)}" value="{escape(ov_note)}">
    </label>
    <div class="override-actions">
      <button type="submit" class="primary btn-sm">Save Private Override</button>
      <button type="submit" name="clear" value="1" class="btn-export btn-sm">Reset to Live Feeds</button>
    </div>
  </form>
</details>
"""
    return _section(
        "Valuation Bridge — Strict Cash-Flow Audit",
        bridge_html,
        "Every point from healthy baseline to final equity value reconciles to the exact unit.",
        extra_cls="block-bridge",
        tip_key="valuation_bridge",
    )


def _render_player_math_builder(
    ctx: PlayerSheetContext,
    val: dict[str, Any],
    escape: Callable[[Any], str],
) -> str:
    """Collapsible, buildable 'Show the Math · Build This Valuation' interactive DCF workbench."""
    mb = val.get("mathBreakdown") or {}
    bridge = val.get("valuationBridge") or {}
    inc_p = (val.get("pillars") or {}).get("income") or {}
    cfs = mb.get("cashFlows") or inc_p.get("cashFlows") or []
    if not cfs:
        return ""

    ppg_steps = mb.get("ppgSteps") or {}
    dcf = mb.get("dcfModel") or {}
    p_notes = mb.get("pillarNotes") or {}

    final_ppg = float(ppg_steps.get("finalPpg") if ppg_steps.get("finalPpg") is not None else (val.get("thesisPpg") or 12.0))
    base_ppg = float(ppg_steps.get("basePpg") if ppg_steps.get("basePpg") is not None else final_ppg)
    rep_ppg = float(dcf.get("replacementPpg") if dcf.get("replacementPpg") is not None else 10.0)
    disc_rate = float(dcf.get("discountRate") if dcf.get("discountRate") is not None else 0.15)
    disc_pct = int(round(disc_rate * 100))
    ros_games = float(dcf.get("rosExpectedGames") if dcf.get("rosExpectedGames") is not None else float(bridge.get("rosExpectedGames", 4.0)))
    horizon = max(1, int(dcf.get("horizonYears") or len(cfs)))
    final_intr = int(dcf.get("finalIntrinsic") if dcf.get("finalIntrinsic") is not None else (val.get("intrinsicValue") or 0))
    pv_total = float(dcf.get("pvTotal") if dcf.get("pvTotal") is not None else (inc_p.get("pvPar") or 0.0))

    # Build Step 1 PPG season blend readout
    season_parts = []
    for yr_lbl, s_key in (("2026", "season26"), ("2025", "season25"), ("2024", "season24")):
        sr = ppg_steps.get(s_key)
        if isinstance(sr, dict) and sr.get("ppg") is not None and float(sr.get("weight") or 0) > 0:
            season_parts.append(f"{yr_lbl}: {float(sr['ppg']):.1f} PPG ({int(round(float(sr['weight']) * 100))}% wt, {int(sr.get('gp') or 0)} GP)")
    eng_prior = ppg_steps.get("enginePrior")
    if isinstance(eng_prior, dict) and eng_prior.get("ppg") is not None and float(eng_prior.get("weight") or 0) > 0:
        season_parts.append(f"Engine Prior: {float(eng_prior['ppg']):.1f} PPG ({int(round(float(eng_prior['weight']) * 100))}% wt)")
    blend_str = " + ".join(season_parts) if season_parts else f"Blended baseline: {base_ppg:.1f} PPG"

    adj_bits = []
    pos_m = float(ppg_steps.get("posMult") or 1.0)
    if abs(pos_m - 1.0) >= 0.005:
        adj_bits.append(f"Scoring ×{pos_m:.2f}")
    td_adj = float(ppg_steps.get("tdAdjPct") or 0.0)
    if abs(td_adj) >= 0.1:
        adj_bits.append(f"TD Lever {td_adj:+.1f}%")
    kon_m = float(ppg_steps.get("konamiMult") or 1.0)
    if abs(kon_m - 1.0) >= 0.005:
        adj_bits.append(f"Konami ×{kon_m:.2f}")
    med_adj = float(ppg_steps.get("medianFloorAdj") or 0.0)
    if abs(med_adj) >= 0.05:
        adj_bits.append(f"Median Floor {med_adj:+.2f}")
    cf_adj = float(ppg_steps.get("ceilingFloorAdj") or 0.0)
    if abs(cf_adj) >= 0.05:
        adj_bits.append(f"Ceiling/Floor {cf_adj:+.2f}")
    tm_m = float(ppg_steps.get("teamMult") or 1.0)
    if abs(tm_m - 1.0) >= 0.005:
        adj_bits.append(f"Team Call ×{tm_m:.2f}")
    nd_m = float(ppg_steps.get("nudgeMult") or 1.0)
    if abs(nd_m - 1.0) >= 0.005:
        adj_bits.append(f"Gut Nudge ×{nd_m:.2f}")
    adj_str = " · ".join(adj_bits) if adj_bits else "Baseline balanced levers (no custom tilt)"

    # Normalize cashFlows for SSR table & JSON payload
    norm_flows = []
    ssr_rows = []
    for r in cfs:
        proj_p = float(r.get("projPpg") if r.get("projPpg") is not None else (r.get("ppg") or 0.0))
        rep_r = float(r.get("repPpg") if r.get("repPpg") is not None else rep_ppg)
        par_pg = float(r.get("parPg") if r.get("parPg") is not None else max(0.0, proj_p - rep_r))
        gms = float(r.get("games") or 0.0)
        ann_par = float(r.get("annualPar") if r.get("annualPar") is not None else (r.get("par") or 0.0))
        df = float(r.get("discFactor") if r.get("discFactor") is not None else (r.get("discountFactor") or 1.0))
        pv_p = float(r.get("pvPar") or 0.0)
        age_r = float(r.get("age") or 25.0)
        lbl_r = str(r.get("label") or r.get("year") or "")
        age_m = float(r.get("ageMult") if r.get("ageMult") is not None else (r.get("ageFactor") or 1.0))
        norm_flows.append(
            {
                "year": r.get("year"),
                "label": lbl_r,
                "age": age_r,
                "ageMult": age_m,
                "projPpg": proj_p,
                "repPpg": rep_r,
                "parPg": par_pg,
                "games": gms,
                "annualPar": ann_par,
                "discFactor": df,
                "pvPar": pv_p,
            }
        )
        ssr_rows.append(
            f"<tr><td>{escape(lbl_r)}</td><td class='num'>{age_r:.1f}</td>"
            f"<td class='num'>{gms:.1f}</td><td class='num'>{proj_p:.1f}</td>"
            f"<td class='num'>{par_pg:.1f}</td><td class='num'>{ann_par:.1f}</td>"
            f"<td class='num'>{df:.3f}</td><td class='num'><strong>{pv_p:.1f}</strong></td></tr>"
        )

    client_payload = {
        "ppgSteps": ppg_steps if ppg_steps else {"basePpg": base_ppg, "finalPpg": final_ppg},
        "dcfModel": {
            "effectiveDynasty": bool(dcf.get("effectiveDynasty", ctx.val_mode == "dynasty")),
            "horizonYears": horizon,
            "discountRate": disc_rate,
            "replacementPpg": rep_ppg,
            "durabilityGames": float(dcf.get("durabilityGames") or 15.0),
            "rosGamesTotal": float(dcf.get("rosGamesTotal") or 4.0),
            "rosExpectedGames": ros_games,
            "rosAvailRatio": float(dcf.get("rosAvailRatio") if dcf.get("rosAvailRatio") is not None else (ros_games / 4.0)),
            "rosNewsPct": float(dcf.get("rosNewsPct") or 0.0),
            "y1RecoveryPct": float(dcf.get("y1RecoveryPct") or 0.0),
            "posScale": float(dcf.get("posScale") or 1.0),
            "factorTilt": float(dcf.get("factorTilt") or val.get("factorTilt") or 1.0),
            "optionVal": float(dcf.get("optionVal") or 0.0),
            "normAnchor": float(dcf.get("normAnchor") or (470.0 if ctx.val_mode == "dynasty" else 46.0)),
            "pvTotal": pv_total,
            "finalIntrinsic": final_intr,
            "yearCurve": dcf.get("yearCurve") or [],
        },
        "cashFlows": norm_flows,
    }

    ppg_min = max(1.0, round(final_ppg - 10.0, 2))
    ppg_max = round(final_ppg + 10.0, 2)
    rep_min = max(2.0, round(rep_ppg - 6.0, 2))
    rep_max = round(rep_ppg + 8.0, 2)
    healthy = int(bridge.get("healthyBase") or final_intr)
    gut_d = int(bridge.get("gutDelta") or 0)
    avail_d = int(bridge.get("availabilityDelta") or 0)
    news_d = int(bridge.get("newsDelta") or 0)

    pillar_note_rows = ""
    pillar_spec = (
        (("income", "Income (DCF)", "dcf"), ("comps", "Peer Comps", "comps"), ("precedent", "Market Trades", "market"))
        if ctx.val_mode == "redraft"
        else (("income", "Income (DCF)", "dcf"), ("comps", "Peer Comps", "comps"), ("precedent", "Market Trades", "market"), ("cost", "Draft Cost", "cost"))
    )
    for pk, plbl, gkey in pillar_spec:
        txt = p_notes.get(pk)
        if txt:
            pillar_note_rows += f"<li><strong>{_tip(gkey, plbl)}:</strong> {escape(txt)}</li>"
    pillar_notes_html = f'<ul class="meta-sm" style="margin:8px 0 0;padding-left:18px;">{pillar_note_rows}</ul>' if pillar_note_rows else ""

    option_note = str(dcf.get("optionNote") or "")
    option_note_html = f'<p class="meta-sm" style="margin:6px 0 0;">{escape(option_note)}</p>' if option_note else ""
    sunday_ppg = float(ppg_steps.get("sundayPpg") if ppg_steps.get("sundayPpg") is not None else final_ppg)
    adj_summary = str(ppg_steps.get("adjSummary") or "")
    ppg_note_extra = f" · {escape(adj_summary)}" if adj_summary else ""

    # Step 04: Week-by-Week Empirical Weekly VORP ("Relative Dominance") proof table
    rd = val.get("relativeDominance") or {}
    vorp_weeks = rd.get("weeks") or []
    vorp_step_html = ""
    if rd:
        vw_rows = "".join(
            f"<tr><td>W{int(w['week'])}</td>"
            f"<td class='num'>{float(w['pts']):.1f}</td>"
            f"<td class='num'>{float(w['repPts']):.1f}</td>"
            f"<td class='num {'vorp-pos' if float(w['vorp']) >= 0 else 'vorp-neg'}'><strong>{float(w['vorp']):+.1f}</strong></td>"
            f"<td class='num'>{float(w['z']):+.2f}σ</td></tr>"
            for w in vorp_weeks
        )
        vw_table = (
            "<div class='standings-wrap' style='margin-top:8px;'><table class='sheet-table compact vorp-week-table'>"
            "<thead><tr><th>Wk</th><th class='num'>Pts</th><th class='num'>Pos Repl</th>"
            "<th class='num'>Weekly VORP</th><th class='num'>Pos Z</th></tr></thead>"
            f"<tbody>{vw_rows}</tbody></table></div>"
            if vw_rows
            else "<p class='meta-sm' style='margin:6px 0 0;'>No recorded 2026 weekly starts yet — VORP uses projected PPG vs empirical replacement.</p>"
        )
        vorp_step_html = f"""
    <div class="math-step">
      <div class="math-step-head">
        <span class="math-step-num">04</span>
        <span class="math-step-title">Relative Dominance · Week-by-Week VORP {_tip('weekly_vorp')}</span>
        <span class="math-step-out">{float(rd.get('weeklyVorpAvg') or 0):+.1f} VORP/wk</span>
      </div>
      <div class="vorp-stat-row">
        <div class="vorp-stat-box"><span class="label">Avg VORP / Wk</span><strong>{float(rd.get('weeklyVorpAvg') or 0):+.1f}</strong></div>
        <div class="vorp-stat-box"><span class="label">2026 Total VORP</span><strong>{float(rd.get('weeklyVorpTotal') or 0):+.1f}</strong></div>
        <div class="vorp-stat-box"><span class="label">Empirical Repl ({escape(ctx.pos)}{int(rd.get('starterCutoff') or 0)})</span><strong>{float(rd.get('empiricalRepPpg') or rep_ppg):.1f} PPG</strong></div>
        <div class="vorp-stat-box"><span class="label">Positive VORP Wks</span><strong>{float(rd.get('positiveVorpRate') or 0):.0f}%</strong></div>
      </div>
      {vw_table}
    </div>
"""

    return f"""
<script type="application/json" id="rz-player-math-data">{_safe_json(client_payload)}</script>
<details class="math-disclosure block-math-builder" id="rz-dcf-builder">
  <summary>
    Show the Math · Build This Valuation
    <span class="math-summary-meta">Interactive DCF · {final_ppg:.1f} PPG → {final_intr:,} Eq</span>
  </summary>
  <div class="math-body">
    <div class="math-step">
      <div class="math-step-head">
        <span class="math-step-num">01</span>
        <span class="math-step-title">Projected PPG Recipe {_tip('par')}</span>
        <span class="math-step-out">{sunday_ppg:.1f} Sunday · {final_ppg:.2f} DCF</span>
      </div>
      <div class="math-formula-bar">{escape(blend_str)} → Sunday PPG {sunday_ppg:.1f} → DCF PPG {final_ppg:.2f}</div>
      <p class="meta-sm" style="margin:6px 0 0;">Active adjustments: {escape(adj_str)}{ppg_note_extra}.</p>
    </div>

    <div class="math-step">
      <div class="math-step-head">
        <span class="math-step-num">02</span>
        <span class="math-step-title">Live Buildable DCF Calculator {_tip('dcf')}</span>
        <span class="math-step-out">Drag any input to rebuild</span>
      </div>
      <div class="math-builder-grid">
        <div class="math-slider-card">
          <div class="math-slider-top">
            <label for="mb-ppg">Projected PPG</label>
            <span class="math-slider-val" id="mb-val-ppg">{final_ppg:.1f} PPG</span>
          </div>
          <input type="range" id="mb-ppg" min="{ppg_min:.2f}" max="{ppg_max:.2f}" step="0.1" value="{final_ppg:.2f}">
          <span class="math-slider-hint">Expected weekly PPR output when healthy</span>
        </div>
        <div class="math-slider-card">
          <div class="math-slider-top">
            <label for="mb-rep">Replacement PPG {_tip('par')}</label>
            <span class="math-slider-val" id="mb-val-rep">{rep_ppg:.1f} PPG</span>
          </div>
          <input type="range" id="mb-rep" min="{rep_min:.2f}" max="{rep_max:.2f}" step="0.1" value="{rep_ppg:.2f}">
          <span class="math-slider-hint">Waiver-wire baseline for this position</span>
        </div>
        <div class="math-slider-card">
          <div class="math-slider-top">
            <label for="mb-disc">Discount Rate {_tip('horizon_tilt')}</label>
            <span class="math-slider-val" id="mb-val-disc">{disc_pct}%</span>
          </div>
          <input type="range" id="mb-disc" min="5" max="35" step="1" value="{disc_pct}">
          <span class="math-slider-hint">Higher rate favors win-now points</span>
        </div>
        <div class="math-slider-card">
          <div class="math-slider-top">
            <label for="mb-ros">ROS Games (W14–W17) {_tip('ros_availability')}</label>
            <span class="math-slider-val" id="mb-val-ros">{ros_games:.1f} / 4</span>
          </div>
          <input type="range" id="mb-ros" min="0" max="4" step="0.1" value="{ros_games:.1f}">
          <span class="math-slider-hint">Expected active games left in 2026</span>
        </div>
        <div class="math-slider-card">
          <div class="math-slider-top">
            <label for="mb-horizon">Horizon (Years)</label>
            <span class="math-slider-val" id="mb-val-horizon">{horizon} {'yr (ROS)' if horizon == 1 else 'yrs'}</span>
          </div>
          <input type="range" id="mb-horizon" min="1" max="8" step="1" value="{horizon}">
          <span class="math-slider-hint">1 yr = Redraft ROS · 5–7 yrs = Dynasty</span>
        </div>
      </div>

      <div class="math-calc-out">
        <div class="math-calc-metric">
          <span class="label">Your Built Value {_tip('equity_scale')}</span>
          <strong class="value" id="mb-built-val">{final_intr:,}</strong>
        </div>
        <div class="math-calc-metric">
          <span class="label">Razzle Baseline</span>
          <strong class="value">{final_intr:,}</strong>
        </div>
        <div class="math-calc-metric">
          <span class="label">Total PV(PAR)</span>
          <strong class="value" id="mb-pv-total">{pv_total:.1f}</strong>
        </div>
        <span class="edge-pill edge-fair" id="mb-built-delta">Matches Baseline</span>
        <button type="button" class="btn-export btn-sm" id="mb-reset">Reset to Model</button>
      </div>

      <div class="math-formula-bar" id="mb-formula-live">PV(PAR) = {pv_total:.1f} → Equity Value = {final_intr:,}</div>
      {option_note_html}

      <div class="standings-wrap" style="margin-top:10px;">
        <table class="sheet-table compact">
          <thead>
            <tr>
              <th>Period</th><th class="num">Age</th><th class="num">E[G]</th>
              <th class="num">Proj PPG</th><th class="num">PAR/G</th><th class="num">Annual PAR</th>
              <th class="num">Disc</th><th class="num">PV(PAR)</th>
            </tr>
          </thead>
          <tbody id="rz-dcf-calc-tbody">{''.join(ssr_rows)}</tbody>
        </table>
      </div>
    </div>

    <div class="math-step">
      <div class="math-step-head">
        <span class="math-step-num">03</span>
        <span class="math-step-title">Auditable Valuation Bridge &amp; 4-Pillar Summary {_tip('valuation_bridge')}</span>
        <span class="math-step-out">{final_intr:,} Final</span>
      </div>
      <div class="math-formula-bar">
        Healthy Base ({healthy:,}) + Your Gut ({_fmt_signed_int(gut_d)}) + Availability ({_fmt_signed_int(avail_d)}) + News ({_fmt_signed_int(news_d)}) = {final_intr:,}
      </div>
      {pillar_notes_html}
    </div>
    {vorp_step_html}
  </div>
</details>
"""


def _render_intel_ledger(
    ctx: PlayerSheetContext,
    return_to: str,
    escape: Callable[[Any], str],
) -> str:
    intel = ctx.intel_summary or {}
    events = intel.get("events") or []
    poller = ctx.poller_status or {}
    sources = poller.get("sources") or {}
    x_cfg = bool(poller.get("xConfigured"))
    x_handles = poller.get("xHandles") or []

    # 1-Click Drop Tweet / Breaking News Form (Private to visitor session)
    has_session_data = bool(intel.get("hasSessionOverlay") or intel.get("hasSessionOverride") or intel.get("sessionEventCount"))
    clear_sess_btn = (
        f'<form method="post" action="/api/intel/clear-session" style="margin:0;">'
        f'<input type="hidden" name="gsis_id" value="{escape(ctx.gsis_id)}">'
        f'<input type="hidden" name="return_to" value="{escape(return_to)}">'
        f'<button type="submit" class="session-reset-btn">Clear Private Notes</button></form>'
        if has_session_data
        else ""
    )
    session_banner = (
        '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">'
        '<span class="session-note-pill">Private to your session — never alters other managers</span>'
        + clear_sess_btn
        + "</div>"
    )
    drop_form = f"""
{session_banner}
<form method="post" action="/api/intel/ingest" class="intel-drop-form">
  <input type="hidden" name="gsis_id" value="{escape(ctx.gsis_id)}">
  <input type="hidden" name="return_to" value="{escape(return_to)}">
  <div class="intel-drop-row">
    <textarea name="text" rows="2" required placeholder="Paste a breaking tweet, injury update, or beat report on {escape(ctx.name)} (e.g. '@AdamSchefter: Placed on season-ending IR' or 'Promoted to lead WR1 role, target share surging')..."></textarea>
  </div>
  <div class="intel-drop-controls">
    <input type="text" name="source_handle" placeholder="@AdamSchefter / Beat writer" class="inp-sm">
    <select name="status_hint" class="inp-sm" title="Optional status tag">
      <option value="">Auto-detect status</option>
      <option value="Active">Active / Cleared</option>
      <option value="Questionable">Questionable</option>
      <option value="Out">Out (1 wk)</option>
      <option value="IR">IR</option>
      <option value="Season-Ending IR">Season-Ending IR</option>
    </select>
    <input type="number" name="ppg_delta_pct" step="1" min="-45" max="35" placeholder="PPG % (auto)" class="inp-xs">
    <button type="submit" class="primary btn-sm">Quantify (Private)</button>
  </div>
</form>
"""

    # Stored Events List
    if events:
        items_html = []
        for ev in events[:12]:
            active = int(ev.get("active", 1)) == 1
            ag = str(ev.get("agent") or "Dr. Dolphin")
            icon = _agent_icon(ag)
            handle = str(ev.get("source_handle") or ev.get("source_type") or "")
            url = str(ev.get("source_url") or "")
            pub = str(ev.get("published_at") or "")[:16].replace("T", " ")
            tags = []
            if ev.get("injury_status"):
                st_cls = "pill-danger" if ev["injury_status"] in ("Season-Ending IR", "IR", "Out", "PUP", "Suspended") else ("pill-warn" if ev["injury_status"] in ("Questionable", "Doubtful") else "pill-ok")
                tags.append(f'<span class="intel-pill {st_cls}">{escape(ev["injury_status"])}</span>')
            if ev.get("body_part"):
                tags.append(f'<span class="intel-pill pill-muted">{escape(ev["body_part"])}</span>')
            if ev.get("return_week") == 99:
                tags.append('<span class="intel-pill pill-danger">Out for 2026</span>')
            elif ev.get("return_week"):
                tags.append(f'<span class="intel-pill pill-muted">Target W{int(ev["return_week"])}</span>')
            if abs(float(ev.get("ros_ppg_delta_pct") or 0.0)) >= 0.5:
                d_val = float(ev["ros_ppg_delta_pct"])
                tags.append(f'<span class="intel-pill {"pill-ok" if d_val > 0 else "pill-danger"}">{d_val:+.1f}% ROS PPG</span>')
            if float(ev.get("year1_recovery_pct") or 0.0) < -0.5:
                tags.append(f'<span class="intel-pill pill-warn">{float(ev["year1_recovery_pct"]):+.1f}% 2027 Rec</span>')

            src_html = (
                f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(handle)} ↗</a>'
                if url else escape(handle)
            )
            is_sess_ev = bool(ev.get("isSession"))
            sess_tag = ' <span class="session-note-pill">Private</span>' if is_sess_ev else ""
            toggle_lbl = "Mute" if active else "Restore"
            toggle_form = (
                f'<form method="post" action="/api/intel/toggle" class="intel-toggle-form">'
                f'<input type="hidden" name="event_id" value="{escape(ev["id"])}">'
                f'<input type="hidden" name="active" value="{0 if active else 1}">'
                f'<input type="hidden" name="return_to" value="{escape(return_to)}">'
                f'<button type="submit" class="btn-micro">{toggle_lbl}</button>'
                f'</form>'
                if is_sess_ev
                else ""
            )
            items_html.append(
                f'<article class="intel-item{" is-muted" if not active else ""}">'
                f'<div class="intel-item-top">'
                f'<span class="intel-agent">{icon} <strong>{escape(ag)}</strong>{sess_tag}</span>'
                f'<span class="intel-src">{src_html} · {escape(pub)}</span>'
                f'{toggle_form}</div>'
                f'<p class="intel-headline">{escape(ev.get("headline") or "")}</p>'
                f'<div class="intel-tags">{"".join(tags)}</div>'
                f'</article>'
            )
        ledger_list = '<div class="intel-list">' + "".join(items_html) + "</div>"
    else:
        ledger_list = (
            '<p class="sheet-empty">Clean wire — no active injury alerts or beat reports flagged. '
            'Paste any breaking tweet above to test its valuation impact privately in your session.</p>'
        )

    # Poller Status & Optional X API v2 Connector Settings
    sync_bits = []
    for key, label in (("sleeper_api", "Sleeper"), ("espn_injury", "ESPN Injuries"), ("free_news_rss", "News RSS"), ("x_api", "X API v2")):
        st = sources.get(key) or {}
        ts = str(st.get("last_sync_at") or "")[11:16]
        cnt = st.get("last_count", 0)
        if key == "x_api" and not x_cfg:
            sync_bits.append('<span class="intel-pill pill-muted">X API v2: Ready (add token)</span>')
        else:
            sync_bits.append(f'<span class="intel-pill pill-ok">{label}: {cnt} · {escape(ts or "live")} UTC</span>')

    feeds_panel = f"""
<details class="feeds-drawer">
  <summary class="override-summary">Live Wire Feed Status ({int(poller.get("activeEvents") or 0)} active records)</summary>
  <div class="feeds-body">
    <div class="intel-tags">{"".join(sync_bits)}</div>
    <form method="post" action="/api/intel/sync" class="inline-form">
      <input type="hidden" name="return_to" value="{escape(return_to)}">
      <button type="submit" class="btn-export btn-sm">↻ Sync Sleeper + ESPN + News Now</button>
    </form>
  </div>
</details>
"""
    ev_cnt = len(events)
    sub_lbl = f"{ev_cnt} active alert{'s' if ev_cnt != 1 else ''}" if ev_cnt else "Clean wire · Drop a private tweet"
    auto_open = bool(has_session_data or (ev_cnt > 0 and str(intel.get("status") or "Active") != "Active"))
    return _disclosure(
        "Live News, Tweets & Injury Ledger",
        sub_lbl,
        drop_form + ledger_list + feeds_panel,
        opened=auto_open,
        extra_cls="block-intel",
    )


def _render_ripples_section(
    ctx: PlayerSheetContext,
    return_to: str,
    escape: Callable[[Any], str],
) -> str:
    if not ctx.team_ripples:
        return ""
    rows = []
    for rp in ctx.team_ripples:
        t_gsis = str(rp.get("targetGsis") or "")
        t_name = str(rp.get("targetName") or "")
        boost = float(rp.get("boostPct") or 0.0)
        reason = str(rp.get("reason") or "")
        dest_url = f"/player?gsis={urllib.parse.quote(t_gsis)}&season={ctx.season}"
        rows.append(
            f'<div class="ripple-row">'
            f'<div class="ripple-copy">'
            f'<a href="{dest_url}"><strong>{escape(t_name)}</strong></a> '
            f'<span class="pos {escape(rp.get("targetPos") or "")}">{escape(rp.get("targetPos") or "")}</span>'
            f'<p class="sheet-note" style="margin:2px 0 0;">{escape(reason)}</p>'
            f'</div>'
            f'<form method="post" action="/api/intel/ingest" class="ripple-form">'
            f'<input type="hidden" name="gsis_id" value="{escape(t_gsis)}">'
            f'<input type="hidden" name="text" value="{escape(reason)}">'
            f'<input type="hidden" name="source_handle" value="Octo Ripple Desk">'
            f'<input type="hidden" name="agent_override" value="Octo">'
            f'<input type="hidden" name="ppg_delta_pct" value="{boost:.1f}">'
            f'<input type="hidden" name="return_to" value="{escape(return_to)}">'
            f'<button type="submit" class="btn-export btn-sm">Apply +{boost:.1f}% →</button>'
            f'</form></div>'
        )
    return _section(
        "Teammate Ripple Effects (1-Click Apply)",
        '<div class="ripple-list">' + "".join(rows) + "</div>",
        "Quantified target & touch redistribution on this offense — stays opt-in until you click Apply.",
        extra_cls="block-ripples",
    )


def render_tear_sheet(ctx: PlayerSheetContext, escape: Callable[[Any], str], sample_badge_html: str) -> str:
    pos = ctx.pos or "WR"
    pos_cls = escape(pos)
    stripe = f" stripe-{pos.lower()}" if pos in ("QB", "RB", "WR", "TE") else ""
    eng = ctx.engine_summary or {}
    det = ctx.engine_detail or {}
    bd = det.get("breakdown") or {}
    val = ctx.valuation or {}
    intel = ctx.intel_summary or {}
    bridge = val.get("valuationBridge") or {}
    proj_week = ctx.bio.get("__proj_week__") or 14

    base_url = f"/player?gsis={urllib.parse.quote(ctx.gsis_id)}&season={ctx.season}"
    return_to = f"{base_url}&view={escape(ctx.view_mode)}"

    # Hero equity price = Intrinsic DCF (0..10,000 scale) with Market comparison
    intrinsic = val.get("intrinsicValue")
    market = val.get("marketValue")
    edge_pct = val.get("mispricingPct")
    signal = val.get("signal") or ""
    if "Drop" in signal or "IR / Out" in signal:
        sig_cls = "edge-neg"
    else:
        sig_cls = "edge-pos" if (edge_pct or 0) >= 10 else ("edge-neg" if (edge_pct or 0) <= -10 else "edge-fair")

    if intrinsic is not None:
        if edge_pct is not None:
            edge_pill = f'<span class="edge-pill {sig_cls}">{edge_pct:+.1f}% vs Mkt · {escape(signal)}</span>'
        else:
            edge_pill = f'<span class="edge-pill {sig_cls}">{escape(signal or "Intrinsic DCF")}</span>'
        price_html = (
            f'<p class="ticker-price">{_fmt_int(intrinsic)}</p>'
            f'<p class="ticker-price-label">{_tip("dcf", f"Intrinsic DCF ({escape(ctx.val_mode.title())})")} · {edge_pill}</p>'
        )
    else:
        price = eng.get("titleOddsPp")
        price_html = (
            f'<p class="ticker-price">{escape(_fmt_num(price, 1, ""))}<span class="ticker-unit">pp</span></p>'
            f'<p class="ticker-price-label">Title odds vs replacement</p>'
            if price is not None
            else '<p class="ticker-price missing">—</p><p class="ticker-price-label">No valuation row</p>'
        )

    # Live status & 4-week availability strip (W14-W17)
    status_txt = str(bridge.get("status") or intel.get("status") or ctx.bio.get("injury_status") or "Active")
    sev = str(bridge.get("severity") or intel.get("severity") or ("ok" if status_txt == "Active" else "warn"))
    body_part = str(bridge.get("bodyPart") or intel.get("bodyPart") or "")
    ret_label = str(bridge.get("returnLabel") or intel.get("returnLabel") or "Active · 4/4 ROS games")
    wk_probs = intel.get("weekPlayProbs") or {"14": 1.0, "15": 1.0, "16": 1.0, "17": 1.0}
    wk_chips = []
    for wk in (14, 15, 16, 17):
        pr = float(wk_probs.get(str(wk), 1.0))
        c_cls = "wk-ok" if pr >= 0.85 else ("wk-warn" if pr >= 0.25 else "wk-out")
        c_lbl = "OUT" if pr <= 0.01 else f"{int(round(pr * 100))}%"
        wk_chips.append(f'<span class="wk-chip {c_cls}"><strong>W{wk}</strong> {c_lbl}</span>')

    # Avoid duplicate "Active · Active · 4/4 ROS games"
    if ret_label.lower().startswith(status_txt.lower()):
        status_banner_detail = ret_label if not body_part else f"{status_txt} · {body_part} · {ret_label[len(status_txt):].lstrip(' ·')}"
    else:
        status_banner_detail = f"{status_txt}" + (f" · {body_part}" if body_part else "") + f" · {ret_label}"
    headline_note = str(bridge.get("headline") or intel.get("headline") or "")
    status_banner = (
        f'<div class="status-banner sev-{escape(sev)}">'
        f'<div class="status-banner-main">'
        f'<span class="status-dot dot-{escape(sev)}"></span>'
        f'<strong>{escape(status_banner_detail)}</strong>'
        f'{f"<span class=status-headline> — {escape(headline_note[:120])}</span>" if headline_note and status_txt != "Active" else ""}'
        f'</div>'
        f'<div class="wk-avail-strip">{"".join(wk_chips)}</div>'
        f'</div>'
    )

    # Prominent "Relative Dominance (Weekly VORP)" badge (A1)
    rd_hero = val.get("relativeDominance") or {}
    vorp_badge_html = ""
    if rd_hero and rd_hero.get("badgeText"):
        v_avg = float(rd_hero.get("weeklyVorpAvg") or 0.0)
        v_cls = "is-elite" if v_avg >= 4.0 else ("is-pos" if v_avg > 0.2 else ("is-neg" if v_avg < -0.2 else "is-flat"))
        vorp_badge_html = (
            f'<div class="vorp-badge {v_cls}">'
            f'<span>Relative Dominance: <strong>{escape(rd_hero["badgeText"])}</strong></span>'
            f' {_tip("weekly_vorp")}'
            f'</div>'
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
        ("Market", _fmt_int(market), False, "market"),
        ("Proj PPG", _fmt_num(val.get("thesisPpg") if val else eng.get("proj"), 1), False, "par"),
        ("ROS Games", f"{float(bridge.get('rosExpectedGames', 4.0)):.1f}/4", False, "ros_availability"),
        ("Weekly σ", _fmt_num(val.get("weeklySd") if val else eng.get("sd"), 1), True, "weekly_sd"),
        ("Leverage", f"{val['leverage']['score']} · {val['leverage']['tier']}" if val.get("leverage") else "—", False, "leverage_score"),
    ]

    # Mode Switcher Bar (Tear Sheet | Terminal | Film Room + quick Dynasty/Redraft toggle)
    other_mode = "redraft" if ctx.val_mode == "dynasty" else "dynasty"
    mode_switcher = f"""
<div class="sheet-modebar card">
  <div class="mode-tabs" role="tablist" aria-label="Player sheet view mode">
    <button type="button" class="mode-tab{' is-active' if ctx.view_mode == 'sheet' else ''}" data-set-view="sheet">Tear Sheet</button>
    <button type="button" class="mode-tab{' is-active' if ctx.view_mode == 'terminal' else ''}" data-set-view="terminal">Terminal</button>
    <button type="button" class="mode-tab{' is-active' if ctx.view_mode == 'film' else ''}" data-set-view="film">Film Room</button>
  </div>
  <div class="mode-right">
    <form method="post" action="/engine/thesis" class="inline-form">
      <input type="hidden" name="mode" value="{other_mode}">
      <input type="hidden" name="return_to" value="{escape(return_to)}">
      <button type="submit" class="mode-format-pill" title="Switch valuation horizon between Dynasty and Redraft">
        Format: <strong>{escape(ctx.val_mode.upper())}</strong> ⇄
      </button>
    </form>
    <button type="button" class="btn-export btn-sm" data-open-drawer>Tune 8 Levers ⚙</button>
  </div>
</div>
"""

    jersey_badge = f'<span class="jersey-tag">#{escape(ctx.jersey_number)}</span>' if ctx.jersey_number else ""
    avatar_html = (
        f'<div class="hero-avatar-wrap ring-{escape(sev)}">'
        f'<img src="{escape(ctx.headshot_url)}" alt="{escape(ctx.name)}" class="hero-avatar" loading="eager" decoding="async">'
        f'{jersey_badge}'
        f'</div>'
    )

    header = f"""
<header class="ticker-strip hero-scouting card{stripe}">
  <div class="hero-top-row">
    <div class="hero-identity">
      {avatar_html}
      <div class="ticker-id">
        <p class="ticker-name">{escape(ctx.name)}</p>
        <p class="ticker-meta">
          <span class="pos {pos_cls}">{pos_cls}</span>
          <span class="ticker-team">{escape(ctx.team or "—")}</span>
          <span class="status-pill-inline sev-{escape(sev)}">{escape(status_txt)}</span>
        </p>
        <p class="ticker-bio">{escape(" · ".join(bio_bits) or "Bio not in roster file.")}</p>
        <p class="ticker-bio faint">{escape(" · ".join(draft_bits))}</p>
        {vorp_badge_html}
      </div>
    </div>
    <div class="ticker-quote">
      {price_html}
      <div class="ticker-keys">
        {"".join(
          f'<div class="ticker-key"><span class="label{" keep-case" if kc else ""}">{_tip(gkey, escape(label))}</span>'
          f'<span class="value">{escape(v)}</span></div>'
          for label, v, kc, gkey in key_stats
        )}
      </div>
    </div>
  </div>
  {status_banner}
</header>
"""

    # 1. Valuation Bridge (Strict Cash-Flow Audit) + Interactive "Show the Math · Build This Valuation"
    bridge_section = _render_valuation_bridge(ctx, val, return_to, escape) if val else ""
    math_builder_section = _render_player_math_builder(ctx, val, escape) if val else ""

    # 2. Football Field + Quick Player Gut Nudge
    ff_section = ""
    if val:
        nudge_val = int(round(ctx.active_nudge_pct))
        thesis_bar = escape(" · ".join(ctx.thesis_summary)) if ctx.thesis_summary else "Razzle Baseline"
        nudge_form = f"""
<form method="post" action="/thesis/nudge" class="nudge-bar">
  <input type="hidden" name="nudge_gsis" value="{escape(ctx.gsis_id)}">
  <input type="hidden" name="nudge_name" value="{escape(ctx.name)}">
  <input type="hidden" name="return_to" value="{escape(return_to)}">
  <label class="nudge-label">Gut nudge on {escape(ctx.name)}:
    <input type="range" name="nudge_pct" min="-25" max="25" step="5" value="{nudge_val}"
      oninput="this.nextElementSibling.textContent=(this.value>0?'+':'')+this.value+'%'">
    <strong class="nudge-readout">{nudge_val:+d}%</strong>
  </label>
  <button type="submit" class="primary btn-sm">Apply</button>
</form>
<p class="sheet-note" style="margin-bottom:0;">Active model: <strong>{thesis_bar}</strong></p>
"""
        ff_section = _section(
            "Valuation Football Field (4-Pillar CBV Framework)",
            render_football_field_svg(val, escape) + nudge_form,
            extra_cls="block-ff",
            tip_key="football_field",
        )

    # 3. Quantified News, Tweets & Injury Ledger
    intel_section = _render_intel_ledger(ctx, return_to, escape)

    # 4. Teammate Ripple Effects
    ripples_section = _render_ripples_section(ctx, return_to, escape)

    # 5. Film-Room Visual Radar + Weekly Chart Pair (promoted in Film Room mode!)
    radar_svg = _svg_radar_chart(val.get("radar") or {}, ctx.name, escape) if val else ""
    weekly_svg = _svg_weekly_chart(ctx.weekly_chart, proj_week)
    season_svg = _svg_season_chart(ctx.season_chart)
    performance = _section(
        "Price & performance (W1–W13 Actuals + W14–W17 ROS Forecast)",
        weekly_svg + season_svg,
        "Recorded nflverse 2026 PPR with shaded DNP/OUT weeks and live availability-weighted forecast.",
        extra_cls="block-perf",
    )
    radar_card = _section(
        "Film-Room Positional Radar",
        radar_svg,
        "Positional percentile ranks across production, volume, efficiency, floor, age runway, and draft capital.",
        extra_cls="block-radar",
    ) if val else ""

    # 6. Staff Desk Notes (6-Staff Film Room Briefing)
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
        staff_section = _section(
            "Film-Room Desk Notes",
            '<div class="staff-notes-grid">' + "".join(cards) + "</div>",
            extra_cls="block-staff",
        )

    # 7. DCF Cash-Flow Accounting Schedule
    dcf_section = ""
    cfs = ((val.get("pillars") or {}).get("income") or {}).get("cashFlows") or []
    if cfs:
        cf_rows = "".join(
            f"<tr><td>{escape(r.get('label') or r['year'])}</td><td class='num'>{r['age']:.1f}</td>"
            f"<td class='num'>{r.get('games', 15.0):.1f}</td>"
            f"<td class='num'>{r['ppg']:.1f}</td><td class='num'>{r['par']:.1f}</td>"
            f"<td class='num'>{r['discountFactor']:.3f}</td>"
            f"<td class='num'><strong>{r['pvPar']:.1f}</strong></td></tr>"
            for r in cfs
        )
        cost_p = (val.get("pillars") or {}).get("cost") or {}
        dcf_table = (
            "<table class='sheet-table compact'><thead><tr>"
            "<th>Period</th><th class='num'>Age</th><th class='num'>E[G]</th><th class='num'>Proj PPG</th>"
            "<th class='num'>PAR</th><th class='num'>Disc</th><th class='num'>PV(PAR)</th>"
            "</tr></thead><tbody>"
            + cf_rows
            + "</tbody></table>"
            + f"<p class='sheet-note'>Total PV(PAR): <strong>{val['pillars']['income']['pvPar']:.1f}</strong> · "
            f"Factor tilt: <strong>{val.get('factorTilt', 1.0):.2f}×</strong> · "
            f"Cost Approach ({escape(cost_p.get('label', ''))}): NFL Capital {_fmt_int(cost_p.get('nflCapitalVal'))} "
            f"({int(round((cost_p.get('nflCapitalWeight') or 0)*100))}% wt) + Replacement {_fmt_int(cost_p.get('replacementVal'))}.</p>"
        )
        dcf_section = _disclosure(
            "Income Approach — DCF Cash-Flow Schedule",
            "Period-by-period PAR",
            dcf_table,
            opened=False,
            extra_cls="block-dcf",
        )

    # 8. Comparable Players (Trading Comps — with mini MacBook headshots!)
    comp_rows = ""
    for c in ctx.comps:
        if "marketValue" in c:
            c_url = headshot_url_for_player(c["gsisId"], name=c.get("name") or "", pos=pos, team=c.get("team") or "")
            comp_rows += (
                f'<tr><td class="comp-peer-cell">'
                f'<img src="{escape(c_url)}" alt="" class="mini-avatar" loading="lazy">'
                f'<div><a href="/player?gsis={escape(c["gsisId"])}&season={ctx.season}">'
                f'<strong>{escape(c.get("name") or c["gsisId"])}</strong></a> '
                f'<span class="meta">{escape(c.get("team") or "")} · {escape(_fmt_num(c.get("age"), 0))}y</span></div></td>'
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
        extra_cls="block-comps",
        tip_key="comps",
    )

    # 9. In-League Precedent Trades
    trades_section = ""
    if ctx.in_league_trades:
        t_items = "".join(
            f"<li><strong>W{t['week']}</strong>: {escape(t['summary'])} "
            f"<span class='meta'>({escape(t.get('deltaLabel', ''))})</span></li>"
            for t in ctx.in_league_trades[:6]
        )
        trades_section = _section("In-League Precedent Trades", f"<ul class='comp-list'>{t_items}</ul>", extra_cls="block-trades")

    # 10. Football Inputs (Collapsible)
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
    valuation_inputs = _disclosure(
        f"Football inputs · Accounting & Model (W{proj_week})",
        "One click down",
        val_rows,
        opened=False,
        extra_cls="block-inputs",
    )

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
    usage = _disclosure("Usage, efficiency & 6-axis profile", "Positional percentiles", usage_body, opened=False, extra_cls="block-usage")

    wk_row = next((r for r in (det.get("weekly") or []) if r.get("week") == proj_week), {})
    lev = val.get("leverage") or {}
    risk_body = f"""
<table class="sheet-table"><tbody>
<tr><th>Live Status</th><td><strong>{escape(status_txt)}</strong>{f" ({escape(body_part)})" if body_part else ""}</td></tr>
<tr><th>Expected ROS Games</th><td class="num">{float(bridge.get("rosExpectedGames", 4.0)):.1f} / 4</td></tr>
<tr><th>Weekly σ</th><td class="num">{escape(_fmt_num(val.get("weeklySd") if val else eng.get("sd")))}</td></tr>
<tr><th>Floor (μ−σ)</th><td class="num">{escape(_fmt_num(wk_row.get("floor") if wk_row else (max(0.0, (val.get("thesisPpg") or 0) - (val.get("weeklySd") or 0)) if val else None)))}</td></tr>
<tr><th>Ceiling (μ+σ)</th><td class="num">{escape(_fmt_num(wk_row.get("ceiling") if wk_row else (((val.get("thesisPpg") or 0) + (val.get("weeklySd") or 0)) if val else None)))}</td></tr>
<tr><th>Empirical Leverage</th><td class="num">{escape(f"{lev.get('score')} ({lev.get('tier')})" if lev else "—")}</td></tr>
<tr><th>Team Scoring Share</th><td class="num">{escape(f"{lev.get('teamSharePct')}%" if lev else "—")}</td></tr>
</tbody></table>
<p class="sheet-note">{escape(lev.get("note") or "")}</p>
"""
    risk = _section("Risk & empirical leverage", risk_body, extra_cls="block-risk", tip_key="leverage_score")

    sched_rows = ""
    eng_up_by_wk = {int(r["week"]): r for r in (det.get("upcoming") or []) if r.get("week") is not None}
    live_sched = ctx.bio.get("__upcoming_sched__") or []
    if live_sched:
        for row in live_sched:
            wk = int(row["week"])
            eu = eng_up_by_wk.get(wk) or {}
            ha = "vs " if row.get("homeSign") == 1 else "@ "
            pr = float(wk_probs.get(str(wk), 1.0))
            pr_txt = "OUT" if pr <= 0.01 else f"{int(round(pr * 100))}%"
            sched_rows += (
                f"<tr><td>W{wk}</td><td>{ha}{escape(row.get('opponent') or '')}</td>"
                f"<td class='num'>{pr_txt}</td>"
                f"<td class='num'>{escape(_fmt_num(eu.get('teamPts'), 1))}</td>"
                f"<td class='num'>{escape(_fmt_num(eu.get('yardsMult'), 3))}</td></tr>"
            )
    schedule = _disclosure(
        f"Schedule & matchup (W{proj_week}–W17)",
        "Remaining games + play prob",
        "<table class='sheet-table'><thead><tr><th>Wk</th><th>Opp</th><th class='num'>Play%</th>"
        "<th class='num'>Team E[pts]</th><th class='num'>Yds mult</th></tr></thead><tbody>"
        + (sched_rows or "<tr><td colspan='5'>No remaining regular-season games.</td></tr>")
        + "</tbody></table>",
        opened=False,
        extra_cls="block-sched",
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
    financials = _disclosure("Career financials (2015–2026)", f"{len(ctx.career_rows)} seasons", fin_head + fin_rows + "</tbody></table>", opened=False, extra_cls="block-fin")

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
    game_log = _disclosure("Game log", f"{ctx.season} W1–13 ledger", log_head + (log_rows or "<tr><td colspan='7'>No weekly rows.</td></tr>") + "</tbody></table>", opened=False, extra_cls="block-gamelog")

    league = ""
    lg_name = ctx.bio.get("__league_name__") or ""
    if ctx.league_owners:
        lg_bit = f" ({escape(lg_name)})" if lg_name else ""
        league = _section("Your league", f"<p>Rostered on: <strong>{escape(', '.join(ctx.league_owners))}</strong>{lg_bit}</p>", extra_cls="block-league")
    elif lg_name:
        league = _section("Your league", f"<p class='sheet-note'>Currently unrostered (Free Agent) in <strong>{escape(lg_name)}</strong>.</p>", extra_cls="block-league")
    elif ctx.kind == "nfl_skill":
        league = _section("Your league", "<p class='sheet-note'>Connect a Sleeper league on <a href='/home'>Home</a> to see roster ownership &amp; trade fits here.</p>", extra_cls="block-league")

    notes_html = "".join(f"<p class='sheet-note'>{escape(n)}</p>" for n in ctx.notes)
    source = f'<p class="source-line">Sources: <a href="{escape(ctx.source_url)}">nflverse W1–13</a> · FantasyCalc live trades · Sleeper, ESPN &amp; NFL News Wire</p>' if ctx.source_url else ""

    mode_script = """
<script>
(function(){
  var root = document.getElementById('razzle-tear-sheet');
  if(!root) return;
  var buttons = root.querySelectorAll('[data-set-view]');
  var urlParams = new URLSearchParams(window.location.search);
  var initial = urlParams.get('view') || localStorage.getItem('razzle_sheet_view') || root.getAttribute('data-sheet-view') || 'sheet';
  function applyView(v){
    if(['sheet','terminal','film'].indexOf(v) === -1) v = 'sheet';
    root.setAttribute('data-sheet-view', v);
    buttons.forEach(function(b){ b.classList.toggle('is-active', b.getAttribute('data-set-view') === v); });
    if(v === 'terminal'){
      root.querySelectorAll('details.sheet-disclosure').forEach(function(d){ d.open = true; });
    }
    try{ localStorage.setItem('razzle_sheet_view', v); }catch(e){}
  }
  buttons.forEach(function(b){
    b.addEventListener('click', function(){
      var v = b.getAttribute('data-set-view');
      applyView(v);
      try{
        var u = new URL(window.location.href);
        u.searchParams.set('view', v);
        window.history.replaceState({}, '', u.toString());
      }catch(e){}
    });
  });
  applyView(initial);
})();
</script>
"""

    return f"""
<div id="razzle-tear-sheet" class="tear-sheet" data-sheet-view="{escape(ctx.view_mode)}">
{mode_switcher}
{header}
<div class="sheet-flow">
  {bridge_section}
  {math_builder_section}
  {ff_section}
  {intel_section}
  {ripples_section}
  {staff_section}
  <div class="film-visual-pair">
    {radar_card}
    {performance}
  </div>
  <div class="tear-grid">
    <div class="tear-main">{dcf_section}{financials}{game_log}</div>
    <div class="tear-side">{comps}{trades_section}{usage}{risk}{valuation_inputs}{schedule}{league}</div>
  </div>
</div>
{notes_html}
{source}
{mode_script}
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
    hs_url = headshot_url_for_player(f"college-{ctx.name}", name=ctx.name, pos=ctx.pos, team=ctx.team)
    header = (
        f'<header class="ticker-strip hero-scouting card stripe-qb">'
        f'<div class="hero-top-row"><div class="hero-identity">'
        f'<div class="hero-avatar-wrap ring-ok"><img src="{escape(hs_url)}" alt="{escape(ctx.name)}" class="hero-avatar"></div>'
        f'<div class="ticker-id"><p class="ticker-name">{escape(ctx.name)}</p>'
        f'<p class="ticker-meta"><span class="badge prospect">PROSPECT</span> '
        f'<span class="pos {escape(ctx.pos)}">{escape(ctx.pos)}</span> '
        f'<span class="ticker-team">{escape(ctx.team)}</span></p></div></div></div></header>'
    )
    return header + _section(f"{ctx.season} College Accounting Ledger", body)


def render_sparse_card(title: str, lines: list[str], escape: Callable) -> str:
    return "<section class='card'>" + f"<p class='ticker-name'>{escape(title)}</p>" + "".join(
        f"<p class='sheet-note'>{escape(line)}</p>" for line in lines
    ) + "</section>"
