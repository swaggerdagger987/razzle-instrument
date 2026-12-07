#!/usr/bin/env python3
"""Fast incremental refresh of the current 2026 NFL & College season packs onto local disk."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "screener"))

import build as sb


def refresh_year(year: int = 2026) -> dict:
    sb.NFL_DIR.mkdir(parents=True, exist_ok=True)
    sb.COLLEGE_DIR.mkdir(parents=True, exist_ok=True)

    nfl_res = sb.build_nfl_year(year)
    print(f"NFL {year}: {nfl_res.get('players')} players, weeks {nfl_res.get('weeks')}", flush=True)

    cfb_res = sb.build_college_year(year)
    print(f"College {year}: {cfb_res.get('players')} players (skipped={cfb_res.get('skipped')})", flush=True)

    # Update catalog.json cleanly without touching historical 2015-2025 entries
    cat_path = sb.DATA / "catalog.json"
    catalog = json.loads(cat_path.read_text(encoding="utf-8"))
    if not nfl_res.get("skipped"):
        seasons = [s for s in catalog["nfl"]["seasons"] if int(s["year"]) != year]
        seasons.append(
            {
                "year": year,
                "weeks": nfl_res["weeks"],
                "disabledWeeks": nfl_res["disabledWeeks"],
            }
        )
        seasons.sort(key=lambda s: int(s["year"]))
        catalog["nfl"]["seasons"] = seasons
        catalog["nfl"]["defaultSeason"] = max(int(s["year"]) for s in seasons)
    if not cfb_res.get("skipped") and cfb_res.get("players"):
        c_years = sorted(set(int(y) for y in catalog["college"]["seasons"]) | {year})
        catalog["college"]["seasons"] = c_years
        catalog["college"]["defaultSeason"] = max(c_years)
    sb.write_json(cat_path, catalog)

    try:
        meta = sb.build_player_meta(year)
        print(f"Player meta {year}: {meta}", flush=True)
    except BaseException as exc:
        print(f"Player meta note: {exc}", flush=True)

    try:
        eng = sb.build_engine_support(year)
        print(f"Engine support {year}: {eng}", flush=True)
    except BaseException as exc:
        print(f"Engine support note: {exc}", flush=True)

    return {"nfl": nfl_res, "college": cfb_res}


if __name__ == "__main__":
    yr = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    refresh_year(yr)
