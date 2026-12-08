"""Sleeper league scoring rules compiler and format detector."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LeagueScoring:
    """Compiled fantasy scoring & roster structure from Sleeper or defaults."""

    name: str = "Standard Dynasty SF PPR"
    is_dynasty: bool = True
    is_superflex: bool = True
    num_teams: int = 12
    playoff_teams: int = 6
    playoff_week_start: int = 15
    league_average_match: bool = False
    playoff_seed_type: int = 0
    last_scored_leg: int = 0
    best_ball: bool = False
    rec: float = 1.0
    bonus_rec_te: float = 0.0
    bonus_fd_pass: float = 0.0
    bonus_fd_rush: float = 0.0
    bonus_fd_rec: float = 0.0
    pass_yd: float = 0.04
    pass_td: float = 4.0
    pass_int: float = -2.0
    rush_yd: float = 0.1
    rush_td: float = 6.0
    rec_yd: float = 0.1
    rec_td: float = 6.0
    fum_lost: float = -2.0
    roster_positions: tuple[str, ...] = (
        "QB",
        "RB",
        "RB",
        "WR",
        "WR",
        "WR",
        "TE",
        "FLEX",
        "FLEX",
        "SUPER_FLEX",
    )
    starting_slots: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.starting_slots:
            counts: dict[str, int] = {}
            for slot in self.roster_positions:
                if slot in ("BN", "IR", "TAXI"):
                    continue
                counts[slot] = counts.get(slot, 0) + 1
            object.__setattr__(self, "starting_slots", counts)

    @property
    def num_qbs(self) -> int:
        qb_slots = self.starting_slots.get("QB", 0) + self.starting_slots.get("SUPER_FLEX", 0)
        return 2 if (self.is_superflex or qb_slots >= 2) else 1

    @property
    def format_badge(self) -> str:
        kind = "Dynasty" if self.is_dynasty else "Redraft"
        qb = "SF" if self.num_qbs >= 2 else "1QB"
        ppr = (
            "PPR"
            if abs(self.rec - 1.0) < 1e-6
            else ("Half PPR" if abs(self.rec - 0.5) < 1e-6 else ("Std" if self.rec == 0 else f"{self.rec:g}PPR"))
        )
        tep = f" · +{self.bonus_rec_te:g} TEP" if self.bonus_rec_te > 0 else ""
        fd = " · PPFD" if (self.bonus_fd_pass > 0 or self.bonus_fd_rush > 0 or self.bonus_fd_rec > 0) else ""
        bb = " · Best Ball" if self.best_ball else ""
        med = " · Median" if self.league_average_match else ""
        return f"{self.num_teams}T {kind} · {qb} · {ppr}{tep}{fd}{bb}{med}"

    def score_stat_row(self, row: dict[str, Any]) -> float:
        """Compute exact fantasy points for a player stat row under compiled rules."""
        pos = str(row.get("pos") or "").upper()
        pts = 0.0
        pts += float(row.get("py") or 0) * self.pass_yd
        pts += float(row.get("ptd") or 0) * self.pass_td
        pts += float(row.get("int") or 0) * self.pass_int
        pts += float(row.get("ry") or 0) * self.rush_yd
        pts += float(row.get("rtd") or 0) * self.rush_td
        rec = float(row.get("rec") or 0)
        pts += rec * self.rec
        if pos == "TE" and self.bonus_rec_te:
            pts += rec * self.bonus_rec_te
        pts += float(row.get("rey") or 0) * self.rec_yd
        pts += float(row.get("retd") or 0) * self.rec_td
        pts += float(row.get("fum_lost") or 0) * self.fum_lost
        if self.bonus_fd_pass:
            pfd = float(row["pfd"]) if row.get("pfd") is not None else (float(row.get("py") or 0) / 22.0)
            pts += pfd * self.bonus_fd_pass
        if self.bonus_fd_rush:
            rfd = float(row["rfd"]) if row.get("rfd") is not None else (float(row.get("ry") or 0) / 20.0)
            pts += rfd * self.bonus_fd_rush
        if self.bonus_fd_rec:
            refd = float(row["refd"]) if row.get("refd") is not None else (float(row.get("rey") or 0) / 20.0)
            pts += refd * self.bonus_fd_rec
        return pts

    def scoring_multiplier_vs_ppr(self, pos: str) -> float:
        """Scale factor converting standard 4pt-pass/1-PPR projections to this league."""
        p = pos.upper()
        if p == "QB":
            td_adj = 1.0 + (self.pass_td - 4.0) * 0.055
            int_adj = 1.0 + (self.pass_int - (-2.0)) * 0.015
            fd_adj = 1.0 + self.bonus_fd_pass * 0.25 + self.bonus_fd_rush * 0.06
            return max(0.7, min(1.50, td_adj * int_adj * fd_adj))
        if p == "TE":
            rec_adj = 1.0 + (self.rec + self.bonus_rec_te - 1.0) * 0.28
            fd_adj = 1.0 + self.bonus_fd_rec * 0.24
            return max(0.65, min(1.65, rec_adj * fd_adj))
        if p == "WR":
            rec_adj = 1.0 + (self.rec - 1.0) * 0.26
            fd_adj = 1.0 + self.bonus_fd_rec * 0.24
            return max(0.65, min(1.45, rec_adj * fd_adj))
        if p == "RB":
            rec_adj = 1.0 + (self.rec - 1.0) * 0.17
            fd_adj = 1.0 + self.bonus_fd_rush * 0.22 + self.bonus_fd_rec * 0.08
            return max(0.75, min(1.45, rec_adj * fd_adj))
        return 1.0

    def positional_starter_cutoffs(self) -> dict[str, int]:
        """Exact weekly starter-depth rank N_starters per position for empirical replacement R_{pos,w}."""
        teams = max(8, self.num_teams)
        flex = self.starting_slots.get("FLEX", 0) + self.starting_slots.get("REC_FLEX", 0)
        sf = self.starting_slots.get("SUPER_FLEX", 0)
        qb_s = self.starting_slots.get("QB", 1)
        rb_s = self.starting_slots.get("RB", 2)
        wr_s = self.starting_slots.get("WR", 2)
        te_s = self.starting_slots.get("TE", 1)

        if sf > 0 or qb_s >= 2:
            qb_n = int(round(teams * (qb_s + 0.75 * sf)))
        else:
            # 1QB streamer cutoff (~QB14 in 12T)
            qb_n = int(round(teams * qb_s)) + 2
        rb_n = int(round(teams * (rb_s + 0.28 * flex)))
        wr_n = int(round(teams * (wr_s + 0.35 * flex) * (0.94 if wr_s >= 3 else 1.0)))
        te_n = int(round(teams * (te_s + 0.14 * flex)))
        return {
            "QB": max(8, min(28, qb_n)),
            "RB": max(16, min(42, rb_n)),
            "WR": max(20, min(50, wr_n)),
            "TE": max(8, min(22, te_n)),
        }

    def positional_replacement_ppg(self) -> dict[str, float]:
        """Estimated replacement-level PPG by position for this league's starter depth."""
        teams = max(8, self.num_teams)
        flex = self.starting_slots.get("FLEX", 0) + self.starting_slots.get("REC_FLEX", 0)
        sf = self.starting_slots.get("SUPER_FLEX", 0)
        qb_starters = teams * (self.starting_slots.get("QB", 1) + 0.85 * sf)
        rb_starters = teams * (self.starting_slots.get("RB", 2) + 0.35 * flex)
        wr_starters = teams * (self.starting_slots.get("WR", 2) + 0.50 * flex)
        te_starters = teams * (self.starting_slots.get("TE", 1) + 0.15 * flex)

        # Calibrated replacement PPG baselines scaled by starter scarcity (SF QB24+ drops sharply)
        qb_rep = max(10.8, 16.4 - 0.24 * max(0.0, qb_starters - 12)) * self.scoring_multiplier_vs_ppr("QB")
        rb_rep = max(7.0, 11.2 - 0.11 * max(0.0, rb_starters - 24)) * self.scoring_multiplier_vs_ppr("RB")
        wr_rep = max(7.2, 11.6 - 0.09 * max(0.0, wr_starters - 30)) * self.scoring_multiplier_vs_ppr("WR")
        te_rep = max(5.0, 8.4 - 0.14 * max(0.0, te_starters - 12)) * self.scoring_multiplier_vs_ppr("TE")
        return {"QB": round(qb_rep, 2), "RB": round(rb_rep, 2), "WR": round(wr_rep, 2), "TE": round(te_rep, 2)}

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "isDynasty": self.is_dynasty,
            "isSuperflex": self.is_superflex,
            "numTeams": self.num_teams,
            "numQbs": self.num_qbs,
            "playoffTeams": self.playoff_teams,
            "playoffWeekStart": self.playoff_week_start,
            "leagueAverageMatch": self.league_average_match,
            "playoffSeedType": self.playoff_seed_type,
            "lastScoredLeg": self.last_scored_leg,
            "bestBall": self.best_ball,
            "rec": self.rec,
            "bonusRecTe": self.bonus_rec_te,
            "bonusFdPass": self.bonus_fd_pass,
            "bonusFdRush": self.bonus_fd_rush,
            "bonusFdRec": self.bonus_fd_rec,
            "passTd": self.pass_td,
            "passInt": self.pass_int,
            "formatBadge": self.format_badge,
            "startingSlots": dict(self.starting_slots),
            "starterCutoffs": self.positional_starter_cutoffs(),
        }


def default_scoring(is_dynasty: bool = True, is_superflex: bool = True) -> LeagueScoring:
    if is_dynasty:
        return LeagueScoring(
            name="Razzle Default Dynasty SF" if is_superflex else "Razzle Default Dynasty 1QB",
            is_dynasty=True,
            is_superflex=is_superflex,
        )
    return LeagueScoring(
        name="Razzle Default Redraft PPR",
        is_dynasty=False,
        is_superflex=is_superflex,
        roster_positions=("QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"),
    )


def compile_sleeper_scoring(league: dict[str, Any] | None) -> LeagueScoring:
    """Compile a Sleeper /league/{id} payload into LeagueScoring."""
    if not isinstance(league, dict):
        return default_scoring()
    sc = league.get("scoring_settings") or {}
    st = league.get("settings") or {}
    positions = tuple(str(p).upper() for p in (league.get("roster_positions") or []) if p)
    starters = tuple(p for p in positions if p not in ("BN", "IR", "TAXI"))

    # Sleeper settings.type: 0=redraft, 1=keeper, 2=dynasty
    lg_type = int(st.get("type") or 0)
    is_dynasty = lg_type == 2
    is_superflex = ("SUPER_FLEX" in starters) or (starters.count("QB") >= 2)

    def f(key: str, default: float) -> float:
        raw = sc.get(key)
        if raw is None:
            return default
        try:
            return float(raw)
        except (TypeError, ValueError):
            return default

    return LeagueScoring(
        name=str(league.get("name") or "Sleeper League"),
        is_dynasty=is_dynasty,
        is_superflex=is_superflex,
        num_teams=int(league.get("total_rosters") or st.get("num_teams") or 12),
        playoff_teams=int(st.get("playoff_teams") or 6),
        playoff_week_start=int(st.get("playoff_week_start") or 15),
        league_average_match=bool(int(st.get("league_average_match") or 0)),
        playoff_seed_type=int(st.get("playoff_seed_type") or 0),
        last_scored_leg=int(st.get("last_scored_leg") or 0),
        best_ball=bool(int(st.get("best_ball") or 0)),
        rec=f("rec", 1.0),
        bonus_rec_te=f("bonus_rec_te", 0.0),
        bonus_fd_pass=f("pass_fd", f("bonus_fd_qb", f("bonus_fd_pass", 0.0))),
        bonus_fd_rush=f("rush_fd", f("bonus_fd_rb", f("bonus_fd_rush", 0.0))),
        bonus_fd_rec=f("rec_fd", f("bonus_fd_wr", f("bonus_fd_rec", 0.0))),
        pass_yd=f("pass_yd", 0.04),
        pass_td=f("pass_td", 4.0),
        pass_int=f("pass_int", -2.0),
        rush_yd=f("rush_yd", 0.1),
        rush_td=f("rush_td", 6.0),
        rec_yd=f("rec_yd", 0.1),
        rec_td=f("rec_td", 6.0),
        fum_lost=f("fum_lost", -2.0),
        roster_positions=starters or default_scoring(is_dynasty, is_superflex).roster_positions,
    )
