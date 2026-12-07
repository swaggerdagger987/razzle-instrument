"""End-to-end tests for the Four-Pillar CBV Engine, Two-Guts Test, Sleeper Leagues, Trade Sandbox, Lab, and 6-Staff War Room."""

from __future__ import annotations

import re
import unittest

from razzle.lab import render_lab_page
from razzle.market import norm_name
from razzle.portfolio import build_league_intelligence, evaluate_trade_sandbox, simulate_league_odds
from razzle.scoring import compile_sleeper_scoring, default_scoring
from razzle.staff import answer_war_room, build_war_room_briefing, player_desk_notes
from razzle.thesis import THESIS_PRESETS, UserThesis, thesis_from_form
from razzle.valuation import compute_valuations


class SynthesisValuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.base = compute_valuations(THESIS_PRESETS["baseline"])

    def _by_name(self, universe: dict, name: str) -> dict:
        row = next((p for p in universe["players"].values() if p["name"] == name), None)
        self.assertIsNotNone(row, f"Missing player {name}")
        return row

    def test_four_pillars_populated_for_core_stars(self) -> None:
        for name in ("Jahmyr Gibbs", "Bijan Robinson", "Ja'Marr Chase", "Jaxon Smith-Njigba", "Brock Purdy", "Joe Burrow"):
            row = self._by_name(self.base, name)
            p = row["pillars"]
            self.assertGreater(p["income"]["mid"], 1000)
            self.assertLess(p["income"]["low"], p["income"]["high"])
            self.assertIsNotNone(p["comps"]["mid"])
            self.assertGreaterEqual(len(p["comps"]["peers"]), 4)
            self.assertGreater(p["cost"]["mid"], 500)
            self.assertEqual(len(row["radar"]), 6)
            self.assertGreater(row["leverage"]["score"], 0)

    def test_two_guts_bengals_moves_dcf_and_mispricing(self) -> None:
        bull = compute_valuations(THESIS_PRESETS["bengals_bull"])
        bear = compute_valuations(THESIS_PRESETS["bengals_bear"])
        for name in ("Ja'Marr Chase", "Joe Burrow"):
            b = self._by_name(bull, name)
            r = self._by_name(bear, name)
            self.assertGreater(b["intrinsicValue"] - r["intrinsicValue"], 1500)
            self.assertGreater(b["thesisPpg"], r["thesisPpg"])

    def test_niche_levers_create_different_music_and_share_token(self) -> None:
        zero_rb = compute_valuations(THESIS_PRESETS["zero_rb"])
        konami = compute_valuations(THESIS_PRESETS["konami_spikes"])
        fade_td = compute_valuations(THESIS_PRESETS["fade_tds"])
        win_now = compute_valuations(THESIS_PRESETS["win_now"])

        # Zero-RB lowers RBs sharply vs Win-Now
        gibbs_z = self._by_name(zero_rb, "Jahmyr Gibbs")
        gibbs_w = self._by_name(win_now, "Jahmyr Gibbs")
        self.assertGreater(gibbs_w["intrinsicValue"], gibbs_z["intrinsicValue"] + 1500)

        # Konami + Spike Weeks lifts Josh Allen to #1 / above baseline
        allen_k = self._by_name(konami, "Josh Allen")
        allen_b = self._by_name(self.base, "Josh Allen")
        self.assertGreater(allen_k["intrinsicValue"], allen_b["intrinsicValue"] + 800)

        # Fade TDs lifts volume-driven Bijan and trims TD-heavy Gibbs (>1000pt relative swing)
        bijan_b = self._by_name(self.base, "Bijan Robinson")
        gibbs_b = self._by_name(self.base, "Jahmyr Gibbs")
        bijan_f = self._by_name(fade_td, "Bijan Robinson")
        gibbs_f = self._by_name(fade_td, "Jahmyr Gibbs")
        self.assertGreater(bijan_f["intrinsicValue"], bijan_b["intrinsicValue"] + 500)
        self.assertLess(gibbs_f["intrinsicValue"], gibbs_b["intrinsicValue"] - 300)
        relative_swing = (bijan_f["intrinsicValue"] - bijan_b["intrinsicValue"]) - (
            gibbs_f["intrinsicValue"] - gibbs_b["intrinsicValue"]
        )
        self.assertGreater(relative_swing, 1000)

        # Share token round-trip preserves exact instrument state
        tok = THESIS_PRESETS["fade_tds"].to_share_token()
        restored = UserThesis.from_share_token(tok)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.td_skeptic, -95)
        self.assertEqual(restored.vol_vs_eff, -65)

    def test_player_aura_nudge_moves_single_player(self) -> None:
        chase = self._by_name(self.base, "Ja'Marr Chase")
        th = thesis_from_form({"nudge_gsis": chase["gsisId"], "nudge_name": chase["name"], "nudge_pct": "20"}, THESIS_PRESETS["baseline"])
        nudged = compute_valuations(th)
        chase_n = self._by_name(nudged, "Ja'Marr Chase")
        self.assertGreater(chase_n["intrinsicValue"], chase["intrinsicValue"] + 800)

    def test_scoring_compiler_distinguishes_dynasty_sf_and_redraft_1qb(self) -> None:
        dyn = compile_sleeper_scoring(
            {
                "name": "TheRealNFL",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "bonus_rec_te": 0.5, "pass_td": 4.0, "pass_int": -2.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "FLEX", "SUPER_FLEX", "BN"],
            }
        )
        red = compile_sleeper_scoring(
            {
                "name": "THE HIREMATH OPEN",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN"],
            }
        )
        self.assertTrue(dyn.is_dynasty and dyn.is_superflex)
        self.assertEqual(dyn.num_qbs, 2)
        self.assertFalse(red.is_dynasty or red.is_superflex)
        self.assertEqual(red.num_qbs, 1)
        self.assertGreater(dyn.scoring_multiplier_vs_ppr("TE"), red.scoring_multiplier_vs_ppr("TE"))

    def test_trade_sandbox_players_and_picks(self) -> None:
        chase = self._by_name(self.base, "Ja'Marr Chase")
        jsn = self._by_name(self.base, "Jaxon Smith-Njigba")
        res = evaluate_trade_sandbox(
            side_a_keys=[chase["gsisId"], "PICK:2027:2:Mid"],
            side_b_keys=[jsn["gsisId"]],
            val_universe=self.base,
        )
        self.assertEqual(len(res["sideA"]), 2)
        self.assertEqual(len(res["sideB"]), 1)
        self.assertGreater(res["totalsA"]["income"], 0)
        self.assertGreater(res["totalsB"]["income"], 0)

    def test_lab_renders_spider_and_scatter_with_watermark(self) -> None:
        import html
        body = render_lab_page(self.base, {}, THESIS_PRESETS["baseline"].active_summary(), lambda x: html.escape(str(x), quote=True))
        self.assertIn("lab-spider-svg", body)
        self.assertIn("lab-scatter-svg", body)
        self.assertIn("razzle.lol", body)
        self.assertIn("Save PNG", body)

    def test_six_staff_voice_law_no_ai_wrapper_copy(self) -> None:
        chase = self._by_name(self.base, "Ja'Marr Chase")
        notes = player_desk_notes(chase, {})
        self.assertGreaterEqual(len(notes), 4)
        replies = answer_war_room(
            "Compare Jahmyr Gibbs vs Bijan Robinson",
            val_universe=self.base,
            league_intel=None,
            thesis_summary=THESIS_PRESETS["baseline"].active_summary(),
        )
        self.assertGreaterEqual(len(replies), 2)
        combined = " ".join(n["body"] for n in notes) + " " + " ".join(r["body"] for r in replies)
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|powered by)\b", combined, re.IGNORECASE))

    def test_puka_redraft_zero_and_valuation_bridge_reconciles(self) -> None:
        from razzle import intel as intel_mod

        intel_mod.sync_sleeper_injuries(force_refresh_file=False)
        red_sc = compile_sleeper_scoring(
            {
                "name": "THE HIREMATH OPEN",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF", "BN"],
            }
        )
        red_u = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc)
        dyn_u = compute_valuations(THESIS_PRESETS["baseline"])

        puka_red = self._by_name(red_u, "Puka Nacua")
        puka_dyn = self._by_name(dyn_u, "Puka Nacua")
        # Strict cash-flow reality: Puka on Season-Ending IR is 0 in Redraft, discounted but prime in Dynasty
        self.assertEqual(puka_red["intrinsicValue"], 0)
        self.assertGreater(puka_dyn["intrinsicValue"], 6000)
        self.assertLess(puka_dyn["valuationBridge"]["availabilityDelta"], -300)

        # Exact CPA reconciliation on every core player
        for row in (puka_red, puka_dyn, self._by_name(red_u, "Ja'Marr Chase"), self._by_name(dyn_u, "Bijan Robinson")):
            b = row["valuationBridge"]
            self.assertEqual(
                b["healthyBase"] + b["gutDelta"] + b["availabilityDelta"] + b["newsDelta"],
                b["finalIntrinsic"],
            )

    def test_intel_tweet_ingest_override_and_headshots(self) -> None:
        from razzle import headshots, intel as intel_mod

        chase = self._by_name(self.base, "Ja'Marr Chase")
        gid = chase["gsisId"]

        # Local MacBook headshot & Sleeper (name, pos) resolution for 2023+ player Puka Nacua
        puka_sl = headshots.resolve_sleeper_player(gsis_id="00-0039075", name="Puka Nacua", pos="WR")
        self.assertIsNotNone(puka_sl)
        self.assertEqual(puka_sl["sleeper_id"], "9493")
        img_bytes, ctype = headshots.get_headshot_bytes("00-0039075", name="Puka Nacua", pos="WR", team="LA")
        self.assertGreater(len(img_bytes), 500)
        self.assertTrue(ctype.startswith("image/"))

        # Dropping a breaking tweet moves valuation; override + cleanup restores baseline cleanly
        ev = intel_mod.ingest_manual_intel(
            gsis_id=gid,
            text="@AdamSchefter: Ja'Marr Chase promoted to featured WR1 focal point, target share surging",
            source_handle="@AdamSchefter",
        )
        try:
            boosted = compute_valuations(THESIS_PRESETS["baseline"])
            chase_b = self._by_name(boosted, "Ja'Marr Chase")
            self.assertGreater(chase_b["valuationBridge"]["newsDelta"], 0)

            intel_mod.set_player_override(gsis_id=gid, status_override="Season-Ending IR", return_week_override=99, note="Unit test check")
            red_sc = compile_sleeper_scoring({"name": "Redraft", "total_rosters": 12, "settings": {"type": 0}, "scoring_settings": {"rec": 1.0}, "roster_positions": ["QB", "RB", "WR", "TE", "FLEX"]})
            ov_u = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc)
            self.assertEqual(self._by_name(ov_u, "Ja'Marr Chase")["intrinsicValue"], 0)
        finally:
            intel_mod.toggle_intel_event(ev["id"], False)
            intel_mod.set_player_override(gsis_id=gid, clear=True)
            with intel_mod._LOCK:
                conn = intel_mod._connect()
                try:
                    conn.execute("DELETE FROM intel_events WHERE id = ?", (ev["id"],))
                    conn.commit()
                finally:
                    conn.close()
            intel_mod.invalidate_intel_cache()

    def test_norm_name_strips_dotted_suffixes(self) -> None:
        self.assertEqual(norm_name("Travis Etienne Jr."), norm_name("Travis Etienne"))
        self.assertEqual(norm_name("Kyle Pitts Sr."), norm_name("Kyle Pitts"))
        self.assertEqual(norm_name("Chris Brazzell II"), norm_name("Chris Brazzell"))
        self.assertEqual(norm_name("Marvin Harrison Jr."), "marvinharrison")

    def test_compile_scoring_median_and_reseed(self) -> None:
        sc = compile_sleeper_scoring(
            {
                "name": "TheRealNFL",
                "total_rosters": 12,
                "settings": {
                    "type": 2,
                    "playoff_teams": 6,
                    "playoff_week_start": 15,
                    "league_average_match": 1,
                    "playoff_seed_type": 1,
                    "last_scored_leg": 12,
                },
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -2.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "FLEX", "SUPER_FLEX", "BN"],
            }
        )
        self.assertTrue(sc.league_average_match)
        self.assertEqual(sc.playoff_seed_type, 1)
        self.assertEqual(sc.last_scored_leg, 12)
        self.assertIn("Median", sc.format_badge)

    def test_standings_from_weeks_league_median_dual_win(self) -> None:
        import app

        # Week 1: scores 140 (vs 120), 120, 110 (vs 90), 90 -> median = 115.0
        # T1: H2H W, Med W (2-0) | T2: H2H L, Med W (1-1) | T3: H2H W, Med L (1-1) | T4: H2H L, Med L (0-2)
        wk1 = [
            {"roster_id": 1, "matchup_id": 1, "points": 140.0},
            {"roster_id": 2, "matchup_id": 1, "points": 120.0},
            {"roster_id": 3, "matchup_id": 2, "points": 110.0},
            {"roster_id": 4, "matchup_id": 2, "points": 90.0},
        ]
        st = app.standings_from_weeks([1, 2, 3, 4], [wk1], league_average_match=True)
        self.assertEqual((st[1]["w"], st[1]["l"], st[1]["h2h_w"], st[1]["med_w"]), (2, 0, 1, 1))
        self.assertEqual((st[2]["w"], st[2]["l"], st[2]["h2h_w"], st[2]["med_w"]), (1, 1, 0, 1))
        self.assertEqual((st[3]["w"], st[3]["l"], st[3]["h2h_w"], st[3]["med_w"]), (1, 1, 1, 0))
        self.assertEqual((st[4]["w"], st[4]["l"], st[4]["h2h_w"], st[4]["med_w"]), (0, 2, 0, 0))

    def test_simulate_league_odds_median_live_and_reseed(self) -> None:
        teams = [
            {"roster_id": i, "wins": 6, "ties": 0, "pf": 1200.0 + i * 10, "weeklyMu": 135.0 if i <= 2 else 110.0, "weeklySd": 18.0}
            for i in range(1, 7)
        ]
        sched = [[(1, 2), (3, 4), (5, 6)], [(1, 3), (2, 4), (5, 6)]]
        live = {0: {1: {"banked": 165.0, "remMu": 20.0, "remSd": 6.0, "remCount": 1, "week": 13}}}
        odds = simulate_league_odds(
            teams,
            remaining_matchups=sched,
            playoff_teams=6,
            league_average_match=True,
            playoff_seed_type=1,
            live_week_overrides=live,
            draws=400,
        )
        # 6 teams * 6 base (36) + 2 weeks * (3 H2H wins + 3 Median wins = 6/wk) = 48.0 conserved
        tot_exp = sum(o["expWins"] for o in odds.values())
        self.assertAlmostEqual(tot_exp, 48.0, delta=0.5)
        self.assertGreater(odds[1]["expWins"], odds[2]["expWins"])
        self.assertGreater(odds[1]["expMedWins"], 1.0)

    def test_median_scoring_values_consistency_and_reconciles(self) -> None:
        base_sc = compile_sleeper_scoring(
            {
                "name": "TheRealNFL",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 6, "playoff_week_start": 15, "league_average_match": 0},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -2.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "FLEX", "SUPER_FLEX"],
            }
        )
        med_sc = compile_sleeper_scoring(
            {
                "name": "TheRealNFL",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 6, "playoff_week_start": 15, "league_average_match": 1},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -2.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "FLEX", "SUPER_FLEX"],
            }
        )
        u_std = compute_valuations(THESIS_PRESETS["baseline"], scoring=base_sc)
        u_med = compute_valuations(THESIS_PRESETS["baseline"], scoring=med_sc)
        self.assertTrue(u_med["leagueAverageMatch"])
        self.assertIn("Median", u_med["scoring"]["formatBadge"])

        # Identify one low-SD and one high-SD WR with comparable PPG/rank
        wrs = [p for p in u_std["players"].values() if p["pos"] == "WR" and p["intrinsicValue"] >= 2000]
        low_sd = min(wrs, key=lambda x: x["weeklySd"])
        high_sd = max(wrs, key=lambda x: x["weeklySd"])
        low_diff = u_med["players"][low_sd["gsisId"]]["intrinsicValue"] - low_sd["intrinsicValue"]
        high_diff = u_med["players"][high_sd["gsisId"]]["intrinsicValue"] - high_sd["intrinsicValue"]
        self.assertGreater(low_diff, high_diff)

        for row in list(u_med["players"].values())[:25]:
            b = row["valuationBridge"]
            self.assertEqual(
                b["healthyBase"] + b["gutDelta"] + b["availabilityDelta"] + b["newsDelta"],
                b["finalIntrinsic"],
            )


if __name__ == "__main__":
    unittest.main()
