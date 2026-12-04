"""Persisted user thesis, custom valuation weights, and plain-language σ knobs."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

from razzle.engine.config import EngineConfig, GutCall, PlayerKnobs, TeamSigmaOverride

PLAIN_SLIDER_LABELS = {
    -2.0: "Very bearish",
    -1.5: "Bearish+",
    -1.0: "Bearish",
    -0.5: "Slight fade",
    0.0: "Consensus",
    0.5: "Slight lean",
    1.0: "Bullish",
    1.5: "Bullish+",
    2.0: "Very bullish",
}

NFL_TEAMS = (
    "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
    "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
    "LV", "LAC", "LAR", "MIA", "MIN", "NE", "NO", "NYG",
    "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
)


def plain_sigma_label(z: float) -> str:
    nearest = min(PLAIN_SLIDER_LABELS, key=lambda k: abs(k - float(z)))
    return PLAIN_SLIDER_LABELS[nearest]


@dataclass
class UserThesis:
    """Complete open-instrument valuation configuration for a user."""

    name: str = "Razzle Baseline"
    mode: str = "dynasty"  # "dynasty" | "redraft"
    superflex: bool = True

    # Income Approach (DCF) controls
    horizon_years: int = 5
    discount_rate: float = 0.15  # 15% annual discount
    age_decay_scale: float = 1.0  # 0.5 = patient on vets, 1.5 = harsher age penalty

    # Open Factor Weights (0..200; 0 = completely remove variable from valuation)
    w_production: int = 100
    w_volume: int = 100
    w_efficiency: int = 100
    w_age: int = 100
    w_draft_capital: int = 100
    w_consistency: int = 50

    # Team-level theses: {"CIN": {"off_z": 2.0, "def_z": 0.0, "pass_z": 0.5}}
    team_theses: dict[str, dict[str, float]] = field(default_factory=dict)

    # Player-level "aura" / thesis nudges: {"00-0036900": {"boost_pct": 12.0, "note": "..."}}
    player_nudges: dict[str, dict[str, Any]] = field(default_factory=dict)

    # Weekly gut calls passed to Bayesian game engine
    gut_calls: list[dict[str, Any]] = field(default_factory=list)

    # Simulation precision
    draws: int = 2000

    def is_default(self) -> bool:
        return (
            self.horizon_years == 5
            and abs(self.discount_rate - 0.15) < 1e-6
            and abs(self.age_decay_scale - 1.0) < 1e-6
            and self.w_production == 100
            and self.w_volume == 100
            and self.w_efficiency == 100
            and self.w_age == 100
            and self.w_draft_capital == 100
            and self.w_consistency == 50
            and not self.team_theses
            and not self.player_nudges
            and not self.gut_calls
        )

    def active_summary(self) -> list[str]:
        bits: list[str] = []
        if self.name and self.name != "Razzle Baseline":
            bits.append(self.name)
        if abs(self.discount_rate - 0.15) >= 0.005 or self.horizon_years != 5:
            bits.append(f"DCF {self.horizon_years}y @ {self.discount_rate * 100:.0f}%")
        weight_labels = [
            ("Prod", self.w_production, 100),
            ("Vol", self.w_volume, 100),
            ("Eff", self.w_efficiency, 100),
            ("Age", self.w_age, 100),
            ("Draft", self.w_draft_capital, 100),
            ("Floor", self.w_consistency, 50),
        ]
        for label, val, default in weight_labels:
            if val != default:
                bits.append(f"{label} {val}%" if val > 0 else f"{label} OFF")
        for team, knobs in sorted(self.team_theses.items()):
            off_z = float(knobs.get("off_z") or 0.0)
            pass_z = float(knobs.get("pass_z") or 0.0)
            def_z = float(knobs.get("def_z") or 0.0)
            sub = []
            if abs(off_z) >= 0.05:
                sub.append(f"Off {plain_sigma_label(off_z)} ({off_z:+.1f}σ)")
            if abs(pass_z) >= 0.05:
                sub.append(f"Pass {pass_z:+.1f}σ")
            if abs(def_z) >= 0.05:
                sub.append(f"Def {def_z:+.1f}σ")
            if sub:
                bits.append(f"{team}: {', '.join(sub)}")
        for gsis, nudge in self.player_nudges.items():
            pct = float(nudge.get("boost_pct") or 0.0)
            if abs(pct) >= 0.5:
                label = nudge.get("name") or gsis
                bits.append(f"{label} {pct:+.0f}%")
        return bits or ["Razzle Baseline (5y DCF · 15% discount · balanced weights)"]

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str | None) -> "UserThesis":
        if not raw:
            return cls()
        try:
            data = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        return cls.from_dict(data)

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
        raw_teams = data.get("team_theses")
        if isinstance(raw_teams, dict):
            for tm, cfg in raw_teams.items():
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
        raw_players = data.get("player_nudges")
        if isinstance(raw_players, dict):
            for gsis, cfg in raw_players.items():
                gid = str(gsis).strip()
                if not gid or not isinstance(cfg, dict):
                    continue
                try:
                    pct = max(-35.0, min(35.0, float(cfg.get("boost_pct") or 0.0)))
                except (TypeError, ValueError):
                    pct = 0.0
                if abs(pct) >= 0.5:
                    player_nudges[gid] = {
                        "boost_pct": round(pct, 1),
                        "name": str(cfg.get("name") or "")[:60],
                    }

        gut_calls = []
        raw_guts = data.get("gut_calls")
        if isinstance(raw_guts, list):
            for item in raw_guts[:8]:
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
            horizon_years=clamp_int("horizon_years", 5, 1, 8),
            discount_rate=clamp_float("discount_rate", 0.15, 0.04, 0.40),
            age_decay_scale=clamp_float("age_decay_scale", 1.0, 0.4, 2.0),
            w_production=clamp_int("w_production", 100, 0, 200),
            w_volume=clamp_int("w_volume", 100, 0, 200),
            w_efficiency=clamp_int("w_efficiency", 100, 0, 200),
            w_age=clamp_int("w_age", 100, 0, 200),
            w_draft_capital=clamp_int("w_draft_capital", 100, 0, 200),
            w_consistency=clamp_int("w_consistency", 50, 0, 200),
            team_theses=team_theses,
            player_nudges=player_nudges,
            gut_calls=gut_calls,
            draws=clamp_int("draws", 2000, 500, 10000),
        )

    def to_engine_config(self, base_config: EngineConfig | None = None) -> EngineConfig:
        """Translate user thesis into the Bayesian workbook engine config."""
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
                GutCall(
                    team=g["team"],
                    week=wk,
                    factor=g["factor"],
                    strength_label=g.get("strength") or "Neutral",
                )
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


THESIS_PRESETS: dict[str, UserThesis] = {
    "baseline": UserThesis(name="Razzle Baseline"),
    "win_now": UserThesis(
        name="Win-Now Contender",
        horizon_years=3,
        discount_rate=0.28,
        age_decay_scale=0.65,
        w_production=150,
        w_volume=130,
        w_age=45,
        w_draft_capital=30,
        w_consistency=100,
    ),
    "productive_struggle": UserThesis(
        name="Youth & Productive Struggle",
        horizon_years=7,
        discount_rate=0.09,
        age_decay_scale=1.35,
        w_production=80,
        w_volume=100,
        w_age=170,
        w_draft_capital=150,
        w_consistency=40,
    ),
    "volume_purist": UserThesis(
        name="Volume Purist (Zero Efficiency)",
        w_production=90,
        w_volume=180,
        w_efficiency=0,
        w_age=100,
        w_draft_capital=90,
        w_consistency=80,
    ),
    "bengals_bull": UserThesis(
        name="Bengals Offense +2σ Bull",
        team_theses={"CIN": {"off_z": 2.0, "pass_z": 1.0}},
    ),
    "bengals_bear": UserThesis(
        name="Bengals Offense −1σ Bear",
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
        fresh = UserThesis(mode=base.mode, superflex=base.superflex)
        return fresh

    if "mode" in form and form["mode"] in ("dynasty", "redraft"):
        base.mode = form["mode"]
    if "name" in form and form["name"].strip():
        base.name = form["name"].strip()[:60]
    elif preset_key == "":
        base.name = "Custom Thesis"

    def set_int(field_name: str, lo: int, hi: int) -> None:
        if field_name in form and str(form[field_name]).strip() != "":
            try:
                setattr(base, field_name, max(lo, min(hi, int(round(float(form[field_name]))))))
            except (TypeError, ValueError):
                pass

    def set_float(field_name: str, lo: float, hi: float, scale: float = 1.0) -> None:
        if field_name in form and str(form[field_name]).strip() != "":
            try:
                setattr(base, field_name, max(lo, min(hi, float(form[field_name]) * scale)))
            except (TypeError, ValueError):
                pass

    set_int("horizon_years", 1, 8)
    if "discount_pct" in form and str(form["discount_pct"]).strip() != "":
        set_float("discount_rate", 0.04, 0.40, scale=0.01)
        try:
            base.discount_rate = max(0.04, min(0.40, float(form["discount_pct"]) / 100.0))
        except (TypeError, ValueError):
            pass
    elif "discount_rate" in form:
        set_float("discount_rate", 0.04, 0.40)

    set_float("age_decay_scale", 0.4, 2.0)
    set_int("w_production", 0, 200)
    set_int("w_volume", 0, 200)
    set_int("w_efficiency", 0, 200)
    set_int("w_age", 0, 200)
    set_int("w_draft_capital", 0, 200)
    set_int("w_consistency", 0, 200)
    set_int("draws", 500, 10000)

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
        elif "team" in form and not rm_team and (form.get("off_z") == "0" or form.get("off_z") == "0.0"):
            base.team_theses.pop(team, None)

    # Player nudge ("quantify aura") add/update/remove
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

    # Optional gut call
    gut_team = (form.get("gut_team") or "").strip().upper()
    gut_factor = (form.get("gut_factor") or "").strip()
    gut_strength = (form.get("gut_strength") or "").strip()
    gut_week = (form.get("gut_week") or "All").strip()
    if gut_team in NFL_TEAMS and gut_factor in ("Offense", "Defense", "Pass lean") and gut_strength and gut_strength != "Neutral":
        base.gut_calls = [
            g for g in base.gut_calls if not (g["team"] == gut_team and g["factor"] == gut_factor and str(g["week"]) == gut_week)
        ]
        base.gut_calls.append({"team": gut_team, "week": gut_week, "factor": gut_factor, "strength": gut_strength})

    if base.is_default():
        base.name = "Razzle Baseline"
    return base
