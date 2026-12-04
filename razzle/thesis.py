"""Persisted user thesis, 8 niche football valuation levers, Soundbank presets, and shareable URLs."""

from __future__ import annotations

import base64
import json
from dataclasses import asdict, dataclass, field
from typing import Any

from razzle.engine.config import EngineConfig, GutCall, PlayerKnobs, TeamSigmaOverride

PLAIN_SLIDER_LABELS = {
    -2.0: "Bottom-5 Slump",
    -1.5: "Bearish+",
    -1.0: "Bearish",
    -0.5: "Slight Fade",
    0.0: "Consensus",
    0.5: "Slight Lean",
    1.0: "Bullish",
    1.5: "Bullish+",
    2.0: "Top-3 Juggernaut",
}

NFL_TEAMS = (
    "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
    "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
    "LV", "LAC", "LAR", "MIA", "MIN", "NE", "NO", "NYG",
    "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
)

# Metadata for the 8 niche bipolar football levers (-100 .. +100, default 0)
NICHE_LEVERS = (
    ("rb_cliff", "RB Shelf-Life", "Age 24 Cliff", "Age 28 Marathon", "Zero-RB cliff vs Hero-RB veteran runway"),
    ("konami_qb", "Konami Code (QB Rush)", "Pocket Purist", "Konami Maxi", "Value boost for rushing QBs vs pocket passers"),
    ("td_skeptic", "TD Luck Skepticism", "Fade TD Spikes", "Ride Hot TDs", "Price sticky yards & targets vs volatile TDs"),
    ("recency_tilt", "Recency vs Track Record", "3-Yr Body of Work", "2026 Hot Hand", "Proven 2024–25 ledger vs live 2026 breakouts"),
    ("ceiling_floor", "Ceiling vs Floor", "Safe Floor", "Spike Weeks", "Steady weekly floor vs Weeks 15–17 boom upside"),
    ("vol_vs_eff", "Volume vs Big-Play", "Target / Touch Hog", "Big-Play Eff", "Raw touch volume vs explosive yards per touch"),
    ("draft_faith", "Draft Pedigree Faith", "NFL Tape Only", "Trust Pedigree", "Ignore draft slot vs weight R1–R2 NFL capital"),
    ("horizon_tilt", "Time Horizon", "Win-Now (2y)", "Forever (7y)", "High 28% ring-chaser discount vs 8% rebuild"),
)


def plain_sigma_label(z: float) -> str:
    nearest = min(PLAIN_SLIDER_LABELS, key=lambda k: abs(k - float(z)))
    return PLAIN_SLIDER_LABELS[nearest]


@dataclass
class UserThesis:
    """Complete open-instrument valuation configuration for a manager."""

    name: str = "Razzle Baseline"
    mode: str = "dynasty"  # "dynasty" | "redraft"
    superflex: bool = True

    # 8 Niche Bipolar Football Levers (-100 .. +100, 0 = balanced baseline)
    rb_cliff: int = 0          # -100 Age 24 Cliff .. +100 Age 28 Marathon
    konami_qb: int = 0         # -100 Pocket Purist .. +100 Konami Maxi
    td_skeptic: int = 0        # -100 Fade TD Luck .. +100 Ride Hot TDs
    recency_tilt: int = 0      # -100 3-Yr Track Record .. +100 2026 Hot Hand
    ceiling_floor: int = 0     # -100 Safe Floor .. +100 Playoff Spike Weeks
    vol_vs_eff: int = 0        # -100 Target/Touch Hog .. +100 Big-Play Efficiency
    draft_faith: int = 0       # -100 NFL Tape Only .. +100 Trust Draft Pedigree
    horizon_tilt: int = 0      # -100 Win-Now (2y/28%) .. +100 Forever Dynasty (7y/8%)

    # Derived or explicitly overridden DCF controls
    horizon_years: int = 5
    discount_rate: float = 0.15

    # Team-level theses: {"CIN": {"off_z": 2.0, "def_z": 0.0, "pass_z": 1.0}}
    team_theses: dict[str, dict[str, float]] = field(default_factory=dict)

    # Player-level aura / breakout nudges: {"00-0036900": {"boost_pct": 12.0, "name": "Ja'Marr Chase"}}
    player_nudges: dict[str, dict[str, Any]] = field(default_factory=dict)

    # Weekly gut calls passed to Bayesian game engine
    gut_calls: list[dict[str, Any]] = field(default_factory=list)

    draws: int = 2000

    def __post_init__(self) -> None:
        # Keep horizon_years and discount_rate coherent with horizon_tilt when not explicitly custom
        pass

    @property
    def effective_horizon(self) -> int:
        if self.mode == "redraft":
            return 1
        if self.horizon_tilt != 0:
            # -100 -> 2y, 0 -> 5y, +100 -> 7y
            return max(2, min(8, int(round(5.0 + (self.horizon_tilt / 100.0) * 2.5))))
        return self.horizon_years

    @property
    def effective_discount(self) -> float:
        if self.horizon_tilt != 0:
            # -100 -> 28%, 0 -> 15%, +100 -> 8%
            if self.horizon_tilt < 0:
                return round(0.15 + (-self.horizon_tilt / 100.0) * 0.13, 3)
            return round(0.15 - (self.horizon_tilt / 100.0) * 0.07, 3)
        return self.discount_rate

    def is_default(self) -> bool:
        return (
            self.rb_cliff == 0
            and self.konami_qb == 0
            and self.td_skeptic == 0
            and self.recency_tilt == 0
            and self.ceiling_floor == 0
            and self.vol_vs_eff == 0
            and self.draft_faith == 0
            and self.horizon_tilt == 0
            and self.horizon_years == 5
            and abs(self.discount_rate - 0.15) < 1e-6
            and not self.team_theses
            and not self.player_nudges
            and not self.gut_calls
        )

    def active_summary(self) -> list[str]:
        bits: list[str] = []
        if self.name and self.name != "Razzle Baseline":
            bits.append(self.name)
        for key, _title, left_lbl, right_lbl, _desc in NICHE_LEVERS:
            val = int(getattr(self, key, 0))
            if abs(val) >= 15:
                side = right_lbl if val > 0 else left_lbl
                bits.append(f"{side} ({abs(val)}%)")
        for team, knobs in sorted(self.team_theses.items()):
            off_z = float(knobs.get("off_z") or 0.0)
            pass_z = float(knobs.get("pass_z") or 0.0)
            sub = []
            if abs(off_z) >= 0.05:
                sub.append(f"Off {plain_sigma_label(off_z)}")
            if abs(pass_z) >= 0.05:
                sub.append(f"Pass {pass_z:+.1f}σ")
            if sub:
                bits.append(f"{team}: {', '.join(sub)}")
        for gsis, nudge in self.player_nudges.items():
            pct = float(nudge.get("boost_pct") or 0.0)
            if abs(pct) >= 0.5:
                bits.append(f"{nudge.get('name') or gsis} {pct:+.0f}%")
        return bits or ["Razzle Baseline (5y DCF · 15% discount)"]

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))

    def to_share_token(self) -> str:
        """Compact URL-safe token representing non-default instrument settings for Reddit sharing."""
        compact: dict[str, Any] = {}
        if self.name and self.name != "Razzle Baseline":
            compact["n"] = self.name
        if self.mode != "dynasty":
            compact["m"] = self.mode
        for short, attr in (
            ("rb", "rb_cliff"),
            ("kq", "konami_qb"),
            ("td", "td_skeptic"),
            ("rc", "recency_tilt"),
            ("cf", "ceiling_floor"),
            ("ve", "vol_vs_eff"),
            ("df", "draft_faith"),
            ("hz", "horizon_tilt"),
        ):
            v = int(getattr(self, attr, 0))
            if v:
                compact[short] = v
        if self.team_theses:
            compact["tm"] = self.team_theses
        if self.player_nudges:
            compact["pn"] = self.player_nudges
        if not compact:
            return ""
        raw = json.dumps(compact, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    @classmethod
    def from_share_token(cls, token: str | None) -> "UserThesis | None":
        if not token:
            return None
        try:
            padded = token + "=" * (-len(token) % 4)
            data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        mapped: dict[str, Any] = {
            "name": data.get("n") or "Shared Thesis",
            "mode": data.get("m") or "dynasty",
            "rb_cliff": data.get("rb", 0),
            "konami_qb": data.get("kq", 0),
            "td_skeptic": data.get("td", 0),
            "recency_tilt": data.get("rc", 0),
            "ceiling_floor": data.get("cf", 0),
            "vol_vs_eff": data.get("ve", 0),
            "draft_faith": data.get("df", 0),
            "horizon_tilt": data.get("hz", 0),
            "team_theses": data.get("tm") or {},
            "player_nudges": data.get("pn") or {},
        }
        return cls.from_dict(mapped)

    @classmethod
    def from_json(cls, raw: str | None) -> "UserThesis":
        if not raw:
            return cls()
        try:
            data = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            return cls()
        return cls.from_dict(data) if isinstance(data, dict) else cls()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UserThesis":
        def clamp_int(k: str, default: int, lo: int, hi: int) -> int:
            try:
                return max(lo, min(hi, int(round(float(data.get(k, default))))))
            except (TypeError, ValueError):
                return default

        def clamp_float(k: str, default: float, lo: float, hi: float) -> float:
            try:
                return max(lo, min(hi, float(data.get(k, default))))
            except (TypeError, ValueError):
                return default

        mode = str(data.get("mode") or "dynasty").lower()
        if mode not in ("dynasty", "redraft"):
            mode = "dynasty"

        team_theses: dict[str, dict[str, float]] = {}
        if isinstance(data.get("team_theses"), dict):
            for tm, cfg in data["team_theses"].items():
                code = str(tm).strip().upper()
                if code not in NFL_TEAMS or not isinstance(cfg, dict):
                    continue
                cleaned = {}
                for k in ("off_z", "def_z", "pass_z"):
                    val = cfg.get(k)
                    if val is not None and val != "":
                        try:
                            fv = max(-2.5, min(2.5, float(val)))
                            if abs(fv) >= 0.05:
                                cleaned[k] = round(fv, 2)
                        except (TypeError, ValueError):
                            pass
                if cleaned:
                    team_theses[code] = cleaned

        player_nudges: dict[str, dict[str, Any]] = {}
        if isinstance(data.get("player_nudges"), dict):
            for gsis, cfg in data["player_nudges"].items():
                gid = str(gsis).strip()
                if not gid or not isinstance(cfg, dict):
                    continue
                try:
                    pct = max(-35.0, min(35.0, float(cfg.get("boost_pct") or 0.0)))
                except (TypeError, ValueError):
                    pct = 0.0
                if abs(pct) >= 0.5:
                    player_nudges[gid] = {"boost_pct": round(pct, 1), "name": str(cfg.get("name") or "")[:60]}

        gut_calls = []
        if isinstance(data.get("gut_calls"), list):
            for item in data["gut_calls"][:8]:
                if not isinstance(item, dict):
                    continue
                tm = str(item.get("team") or "").strip().upper()
                factor = str(item.get("factor") or "Offense").strip()
                strength = str(item.get("strength") or "Neutral").strip()
                wk = str(item.get("week") or "All").strip()
                if tm in NFL_TEAMS and factor in ("Offense", "Defense", "Pass lean"):
                    gut_calls.append({"team": tm, "week": wk, "factor": factor, "strength": strength})

        return cls(
            name=str(data.get("name") or "Custom Thesis")[:60],
            mode=mode,
            superflex=bool(data.get("superflex", True)),
            rb_cliff=clamp_int("rb_cliff", 0, -100, 100),
            konami_qb=clamp_int("konami_qb", 0, -100, 100),
            td_skeptic=clamp_int("td_skeptic", 0, -100, 100),
            recency_tilt=clamp_int("recency_tilt", 0, -100, 100),
            ceiling_floor=clamp_int("ceiling_floor", 0, -100, 100),
            vol_vs_eff=clamp_int("vol_vs_eff", 0, -100, 100),
            draft_faith=clamp_int("draft_faith", 0, -100, 100),
            horizon_tilt=clamp_int("horizon_tilt", 0, -100, 100),
            horizon_years=clamp_int("horizon_years", 5, 1, 8),
            discount_rate=clamp_float("discount_rate", 0.15, 0.04, 0.40),
            team_theses=team_theses,
            player_nudges=player_nudges,
            gut_calls=gut_calls,
            draws=clamp_int("draws", 2000, 500, 10000),
        )

    def to_engine_config(self, base_config: EngineConfig | None = None) -> EngineConfig:
        team_overrides = [
            TeamSigmaOverride(
                team=tm,
                offense_z=knobs.get("off_z"),
                defense_z=knobs.get("def_z"),
                pass_lean_z=knobs.get("pass_z"),
            )
            for tm, knobs in self.team_theses.items()
        ]
        gut_objs = []
        for g in self.gut_calls:
            wk: int | str = "All" if str(g.get("week") or "All").lower() == "all" else int(g["week"])
            gut_objs.append(
                GutCall(team=g["team"], week=wk, factor=g["factor"], strength_label=g.get("strength") or "Neutral")
            )
        player_knobs = []
        for gsis, nudge in self.player_nudges.items():
            pct = float(nudge.get("boost_pct") or 0.0)
            z = max(-2.5, min(2.5, pct / 12.0))
            player_knobs.append(PlayerKnobs(gsis_id=gsis, target_shift_z=z, rush_shift_z=z, pass_eff_z=z))

        return EngineConfig(
            projection_week=base_config.projection_week if base_config else 4,
            semifinal_week=base_config.semifinal_week if base_config else 16,
            final_week=base_config.final_week if base_config else 17,
            thesis_active=True,
            simulation_draws=min(self.draws, 5000),
            simulation_seed=base_config.simulation_seed if base_config else 20261003,
            selected_player_gsis=base_config.selected_player_gsis if base_config else None,
            team_overrides=team_overrides,
            player_knobs=player_knobs,
            gut_calls=gut_objs,
            clamp_default_rates=True,
            honor_draw_count=True,
        )


# Iconic Dynasty "Soundbank" Presets — unmistakably different music in 1 click
THESIS_PRESETS: dict[str, UserThesis] = {
    "baseline": UserThesis(name="Razzle Baseline"),
    "zero_rb": UserThesis(
        name="Zero-RB / WR-Forever",
        rb_cliff=-90,
        vol_vs_eff=-60,
        horizon_tilt=85,
        draft_faith=40,
    ),
    "konami_spikes": UserThesis(
        name="Konami + Spike Weeks",
        konami_qb=95,
        ceiling_floor=90,
        recency_tilt=40,
    ),
    "fade_tds": UserThesis(
        name="Fade the TD Flukes",
        td_skeptic=-95,
        recency_tilt=-50,
        vol_vs_eff=-65,
    ),
    "breakout_2026": UserThesis(
        name="2026 Breakout Truther",
        recency_tilt=95,
        draft_faith=70,
        horizon_tilt=60,
    ),
    "win_now": UserThesis(
        name="Win-Now Ring Chaser",
        horizon_tilt=-95,
        rb_cliff=60,
        ceiling_floor=-60,
        draft_faith=-80,
    ),
    "bengals_bull": UserThesis(
        name="Bengals +2σ Bull",
        recency_tilt=-40,
        team_theses={"CIN": {"off_z": 2.0, "pass_z": 1.0}},
    ),
    "bengals_bear": UserThesis(
        name="Bengals −1σ Bear",
        team_theses={"CIN": {"off_z": -1.0, "pass_z": -0.5}},
    ),
}


def thesis_from_form(form: dict[str, Any], current: UserThesis | None = None) -> UserThesis:
    """Parse an HTML POST form submission into an updated UserThesis."""
    preset_key = (form.get("preset") or "").strip().lower()
    if preset_key in THESIS_PRESETS:
        base = UserThesis.from_json(THESIS_PRESETS[preset_key].to_json())
        if current:
            base.mode = current.mode
            base.superflex = current.superflex
        return base

    base = UserThesis.from_json(current.to_json()) if current else UserThesis()
    if form.get("reset") == "1":
        return UserThesis(mode=base.mode, superflex=base.superflex)

    if "mode" in form and form["mode"] in ("dynasty", "redraft"):
        base.mode = form["mode"]
    if "name" in form and form["name"].strip():
        base.name = form["name"].strip()[:60]
    else:
        base.name = "Custom Score"

    for key, *_ in NICHE_LEVERS:
        if key in form and str(form[key]).strip() != "":
            try:
                setattr(base, key, max(-100, min(100, int(round(float(form[key]))))))
            except (TypeError, ValueError):
                pass

    # Team thesis add/update/remove
    rm_team = (form.get("remove_team") or "").strip().upper()
    if rm_team:
        base.team_theses.pop(rm_team, None)

    team = (form.get("team") or "").strip().upper()
    if team in NFL_TEAMS:
        knobs: dict[str, float] = {}
        for k in ("off_z", "def_z", "pass_z"):
            raw = (form.get(k) or "").strip()
            if raw != "":
                try:
                    fv = max(-2.5, min(2.5, float(raw)))
                    if abs(fv) >= 0.05:
                        knobs[k] = round(fv, 2)
                except (TypeError, ValueError):
                    pass
        if knobs:
            base.team_theses[team] = knobs
        elif "team" in form and not rm_team and form.get("off_z") in ("0", "0.0"):
            base.team_theses.pop(team, None)

    # Player aura nudge add/update/remove
    rm_player = (form.get("remove_player") or "").strip()
    if rm_player:
        base.player_nudges.pop(rm_player, None)

    nudge_gsis = (form.get("nudge_gsis") or "").strip()
    if nudge_gsis:
        try:
            pct = max(-35.0, min(35.0, float(form.get("nudge_pct") or 0)))
        except (TypeError, ValueError):
            pct = 0.0
        if abs(pct) >= 0.5:
            base.player_nudges[nudge_gsis] = {
                "boost_pct": round(pct, 1),
                "name": (form.get("nudge_name") or "").strip()[:60],
            }
        else:
            base.player_nudges.pop(nudge_gsis, None)

    if base.is_default():
        base.name = "Razzle Baseline"
    return base
