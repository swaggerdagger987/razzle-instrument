"""MacBook-hosted player headshot cache & unified Sleeper identity matcher.

Resolves NFL skill players by GSIS ID or normalized (name, pos) fallback so 2023+
players with blank Sleeper gsis_id (like Puka Nacua) always get their official
headshot, jersey number, and live status, cached locally in `data/headshots/`.
"""

from __future__ import annotations

import html
import json
import os
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from razzle.market import norm_name

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("RAZZLE_DATA_DIR") or (ROOT / "data"))
HEADSHOT_DIR = DATA_DIR / "headshots"
SLEEPER_RAW_PATH = DATA_DIR / "sleeper_players_nfl.json"

_LOCK = threading.RLock()
_SLEEPER_MAPS: dict[str, Any] | None = None
_MISS_CACHE: set[str] = set()

TEAM_PALETTE = {
    "ARI": ("#97233f", "#ffffff"),
    "ATL": ("#a71930", "#ffffff"),
    "BAL": ("#241773", "#ffffff"),
    "BUF": ("#00338d", "#ffffff"),
    "CAR": ("#0085ca", "#ffffff"),
    "CHI": ("#0b162a", "#ffffff"),
    "CIN": ("#fb4f14", "#1d140f"),
    "CLE": ("#311d00", "#ff3c00"),
    "DAL": ("#041e42", "#ffffff"),
    "DEN": ("#fb4f14", "#ffffff"),
    "DET": ("#0076b6", "#ffffff"),
    "GB": ("#203731", "#ffb612"),
    "HOU": ("#03202f", "#ffffff"),
    "IND": ("#002c5f", "#ffffff"),
    "JAX": ("#006778", "#ffffff"),
    "KC": ("#e31837", "#ffffff"),
    "LA": ("#003594", "#ffd100"),
    "LAR": ("#003594", "#ffd100"),
    "LAC": ("#0080c6", "#ffc20e"),
    "LV": ("#101820", "#a5acaf"),
    "MIA": ("#008e97", "#ffffff"),
    "MIN": ("#4f2683", "#ffc62f"),
    "NE": ("#002244", "#ffffff"),
    "NO": ("#101820", "#d3bc8d"),
    "NYG": ("#0b2265", "#ffffff"),
    "NYJ": ("#125740", "#ffffff"),
    "PHI": ("#004c54", "#ffffff"),
    "PIT": ("#101820", "#ffb612"),
    "SEA": ("#002244", "#69be28"),
    "SF": ("#aa0000", "#b3995d"),
    "TB": ("#d50a0a", "#ffffff"),
    "TEN": ("#0c2340", "#4b92db"),
    "WAS": ("#5a1414", "#ffb612"),
}


def _load_sleeper_maps() -> dict[str, Any]:
    global _SLEEPER_MAPS
    with _LOCK:
        if _SLEEPER_MAPS is not None:
            return _SLEEPER_MAPS

    by_gsis: dict[str, dict[str, Any]] = {}
    by_name_pos: dict[tuple[str, str], dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    by_id: dict[str, dict[str, Any]] = {}

    if SLEEPER_RAW_PATH.is_file():
        try:
            raw = json.loads(SLEEPER_RAW_PATH.read_text(encoding="utf-8"))
        except Exception:
            raw = {}
        if isinstance(raw, dict):
            for pid, rec in raw.items():
                if not isinstance(rec, dict):
                    continue
                pos = str(rec.get("position") or "").upper()
                name = str(rec.get("full_name") or f"{rec.get('first_name') or ''} {rec.get('last_name') or ''}").strip()
                if not name:
                    continue
                gsis = str(rec.get("gsis_id") or "").strip()
                entry = {
                    "sleeper_id": str(pid),
                    "name": name,
                    "pos": pos,
                    "team": str(rec.get("team") or "").upper(),
                    "gsis_id": gsis,
                    "espn_id": str(rec.get("espn_id") or ""),
                    "number": rec.get("number"),
                    "status": str(rec.get("status") or ""),
                    "injury_status": str(rec.get("injury_status") or ""),
                    "injury_body_part": str(rec.get("injury_body_part") or ""),
                    "injury_notes": str(rec.get("injury_notes") or ""),
                    "search_rank": int(rec.get("search_rank") or 999999),
                }
                by_id[str(pid)] = entry
                if gsis:
                    by_gsis[gsis] = entry
                nk = norm_name(name)
                if nk and pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
                    prev = by_name_pos.get((nk, pos))
                    if prev is None or entry["search_rank"] < prev["search_rank"]:
                        by_name_pos[(nk, pos)] = entry
                    prev_n = by_name.get(nk)
                    if prev_n is None or entry["search_rank"] < prev_n["search_rank"]:
                        by_name[nk] = entry

    bundle = {"byGsis": by_gsis, "byNamePos": by_name_pos, "byName": by_name, "byId": by_id}
    with _LOCK:
        _SLEEPER_MAPS = bundle
    return bundle


def resolve_sleeper_player(
    gsis_id: str = "",
    name: str = "",
    pos: str = "",
    sleeper_id: str = "",
) -> dict[str, Any] | None:
    """Resolve full Sleeper record using sleeper_id, gsis_id, or normalized (name, pos) fallback."""
    maps = _load_sleeper_maps()
    if sleeper_id and str(sleeper_id) in maps["byId"]:
        return maps["byId"][str(sleeper_id)]
    g = (gsis_id or "").strip()
    if g and g in maps["byGsis"]:
        return maps["byGsis"][g]
    nk = norm_name(name)
    p = (pos or "").strip().upper()
    if nk and p and (nk, p) in maps["byNamePos"]:
        return maps["byNamePos"][(nk, p)]
    if nk and nk in maps["byName"]:
        return maps["byName"][nk]
    return None


def _safe_key(gsis_id: str, sleeper_id: str = "") -> str:
    raw = (gsis_id or sleeper_id or "unknown").strip()
    return "".join(ch for ch in raw if ch.isalnum() or ch in ("-", "_")) or "unknown"


def fallback_monogram_svg(name: str, team: str = "", pos: str = "") -> bytes:
    """Crisp team-colored monogram portrait SVG when no official photo exists."""
    parts = [p for p in (name or "RZ").strip().split() if p]
    initials = ((parts[0][0] + parts[-1][0]) if len(parts) >= 2 else (parts[0][:2] if parts else "RZ")).upper()
    bg, fg = TEAM_PALETTE.get((team or "").upper(), ("#2e6b62", "#f6ede0"))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120">'
        f'<rect width="120" height="120" rx="18" fill="{bg}"/>'
        f'<circle cx="60" cy="48" r="24" fill="rgba(255,255,255,0.12)"/>'
        f'<text x="60" y="68" text-anchor="middle" font-family="ui-sans-serif,system-ui,sans-serif" '
        f'font-size="40" font-weight="800" fill="{fg}">{html.escape(initials)}</text>'
        f'<text x="60" y="102" text-anchor="middle" font-family="ui-monospace,monospace" '
        f'font-size="13" font-weight="700" fill="{fg}" opacity="0.82">{html.escape((pos or team or "NFL")[:5])}</text>'
        f"</svg>"
    )
    return svg.encode("utf-8")


def _download_bytes(url: str, timeout: float = 6.0) -> tuple[bytes, str] | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "razzle-instrument/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = str(resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()
            body = resp.read()
            if len(body) >= 800 and ctype.startswith("image/"):
                return body, ctype
    except Exception:
        return None
    return None


def get_headshot_bytes(
    gsis_id: str = "",
    *,
    sleeper_id: str = "",
    name: str = "",
    pos: str = "",
    team: str = "",
    allow_fetch: bool = True,
) -> tuple[bytes, str]:
    """Return (image_bytes, content_type) from MacBook local cache, fetching once if needed."""
    rec = resolve_sleeper_player(gsis_id=gsis_id, name=name, pos=pos, sleeper_id=sleeper_id)
    sid = sleeper_id or (rec.get("sleeper_id") if rec else "")
    espn_id = (rec.get("espn_id") if rec else "") or ""
    eff_name = name or (rec.get("name") if rec else "")
    eff_team = team or (rec.get("team") if rec else "")
    eff_pos = pos or (rec.get("pos") if rec else "")

    cache_key = _safe_key(gsis_id, sid)
    HEADSHOT_DIR.mkdir(parents=True, exist_ok=True)
    jpg_path = HEADSHOT_DIR / f"{cache_key}.jpg"
    png_path = HEADSHOT_DIR / f"{cache_key}.png"

    if jpg_path.is_file():
        return jpg_path.read_bytes(), "image/jpeg"
    if png_path.is_file():
        return png_path.read_bytes(), "image/png"

    if allow_fetch and cache_key not in _MISS_CACHE:
        urls: list[str] = []
        if sid:
            urls.append(f"https://sleepercdn.com/content/nfl/players/thumb/{sid}.jpg")
        if espn_id:
            urls.append(f"https://a.espncdn.com/i/headshots/nfl/players/full/{espn_id}.png")
        for url in urls:
            got = _download_bytes(url)
            if got:
                body, ctype = got
                dest = png_path if "png" in ctype else jpg_path
                tmp = dest.with_suffix(dest.suffix + ".tmp")
                try:
                    tmp.write_bytes(body)
                    tmp.replace(dest)
                except OSError:
                    pass
                return body, ctype
        _MISS_CACHE.add(cache_key)

    return fallback_monogram_svg(eff_name, eff_team, eff_pos), "image/svg+xml"


def headshot_url_for_player(
    gsis_id: str = "",
    *,
    sleeper_id: str = "",
    name: str = "",
    pos: str = "",
    team: str = "",
) -> str:
    """Return local MacBook `/media/headshot/...` URL for instant serving over Tailscale."""
    import urllib.parse

    key = _safe_key(gsis_id, sleeper_id)
    qs = urllib.parse.urlencode(
        {k: v for k, v in (("sid", sleeper_id), ("name", name), ("pos", pos), ("team", team)) if v}
    )
    return f"/media/headshot/{urllib.parse.quote(key)}" + (f"?{qs}" if qs else "")


def prefetch_headshots_for_players(players: list[dict[str, Any]], max_workers: int = 8) -> int:
    """Warm local `data/headshots/` cache on MacBook in parallel for instant phone browsing."""
    HEADSHOT_DIR.mkdir(parents=True, exist_ok=True)
    todo = []
    for p in players:
        gid = str(p.get("gsisId") or "")
        sid = str(p.get("sleeperId") or "")
        key = _safe_key(gid, sid)
        if not (HEADSHOT_DIR / f"{key}.jpg").is_file() and not (HEADSHOT_DIR / f"{key}.png").is_file():
            todo.append(p)
    if not todo:
        return 0

    fetched = 0

    def _one(pl: dict[str, Any]) -> bool:
        body, ctype = get_headshot_bytes(
            str(pl.get("gsisId") or ""),
            sleeper_id=str(pl.get("sleeperId") or ""),
            name=str(pl.get("name") or ""),
            pos=str(pl.get("pos") or ""),
            team=str(pl.get("team") or ""),
            allow_fetch=True,
        )
        return ctype != "image/svg+xml" and len(body) > 800

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for ok in pool.map(_one, todo):
            if ok:
                fetched += 1
    return fetched
