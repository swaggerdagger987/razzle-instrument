"""End-to-end tests for the Four-Pillar CBV Engine, Two-Guts Test, Sleeper Leagues, Trade Sandbox, Lab, and 6-Staff War Room."""

from __future__ import annotations

import re
import unittest

from razzle.lab import render_lab_page
from razzle.league_lab import render_league_lab_page
from razzle.market import norm_name
from razzle.portfolio import build_league_intelligence, evaluate_trade_sandbox, optimal_lineup_stats, simulate_league_moves, simulate_league_odds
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

    def test_optimal_lineup_stats_slot_sum_and_synthetic_redraft(self) -> None:
        sc = compile_sleeper_scoring(
            {
                "name": "Redraft",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN"],
            }
        )
        red_u = compute_valuations(THESIS_PRESETS["baseline"], scoring=sc)
        names = ["Josh Allen", "Bijan Robinson", "Jahmyr Gibbs", "Ja'Marr Chase", "Jaxon Smith-Njigba", "Trey McBride", "Nico Collins"]
        pids = [f"GSIS:{self._by_name(red_u, n)['gsisId']}" for n in names]
        mu, sd, starters = optimal_lineup_stats(pids, sc, None, red_u)
        self.assertAlmostEqual(sum(s["ppg"] for s in starters), mu, places=2)
        self.assertAlmostEqual((sum(s["sd"] ** 2 for s in starters)) ** 0.5, sd, places=2)
        self.assertTrue(any(s["slot"] == "K" and s["synthetic"] for s in starters))
        self.assertTrue(any(s["slot"] == "DEF" and s["synthetic"] for s in starters))

    def test_simulate_league_moves_trade_waiver_fa_and_voice_law(self) -> None:
        import html
        from razzle.portfolio import _score_team_roster

        sc = compile_sleeper_scoring(
            {
                "name": "TheRealNFL",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 6, "playoff_week_start": 15, "league_average_match": 1, "playoff_seed_type": 1},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -2.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "FLEX", "SUPER_FLEX"],
            }
        )
        u = compute_valuations(THESIS_PRESETS["baseline"], scoring=sc)
        star_names = [
            ["Josh Allen", "Bijan Robinson", "Breece Hall", "Ja'Marr Chase", "Nico Collins", "Drake London", "Trey McBride", "Tony Pollard"],
            ["Joe Burrow", "Jared Goff", "Tyreek Hill", "Chris Olave", "Tyler Warren", "Blake Corum", "Rachaad White", "Evan Engram"],
            ["Lamar Jackson", "Jahmyr Gibbs", "Jonathan Taylor", "Jaxon Smith-Njigba", "CeeDee Lamb", "George Kittle", "Zay Flowers", "DeVonta Smith"],
            ["Jalen Hurts", "Kyren Williams", "Saquon Barkley", "Justin Jefferson", "Amon-Ra St. Brown", "Brock Bowers", "Rashee Rice", "Puka Nacua"],
        ]
        teams = []
        for idx, nm_list in enumerate(star_names, start=1):
            pids = [f"GSIS:{self._by_name(u, n)['gsisId']}" for n in nm_list]
            picks = [{"season": "2027", "round": 1, "label": "2027 Rd 1", "value": 4500}]
            scored = _score_team_roster(pids, scoring=sc, sleeper_index=None, val_universe=u, reserve_ids=set(), taxi_ids=set(), picks=picks)
            teams.append(
                {
                    "roster_id": idx,
                    "label": f"Team {idx}",
                    "isMine": idx == 1,
                    "record": "12-12",
                    "h2hRecord": "6-6",
                    "medianRecord": "6-6",
                    "pf": 1500.0,
                    "wins": 12,
                    "losses": 12,
                    "ties": 0,
                    "weeklyMu": scored["mu"],
                    "weeklySd": scored["sd"],
                    "optStarters": scored["optStarters"],
                    "playerIds": pids,
                    "reserveIds": [],
                    "taxiIds": [],
                    "assets": scored["assets"],
                    "picks": picks,
                    "picksValue": scored["picksValue"],
                    "playerIntrinsic": scored["playerIntrinsic"],
                    "playerMarket": scored["playerMarket"],
                    "posIntrinsic": scored["posIntrinsic"],
                    "intrinsicValue": scored["intrinsicValue"],
                    "marketValue": scored["marketValue"],
                    "netEdge": scored["intrinsicValue"] - scored["marketValue"],
                    "titlePct": 25.0,
                    "playoffPct": 75.0,
                    "byePct": 30.0,
                    "expWins": 14.0,
                    "archetype": "STEADY",
                    "pressure": 50,
                    "pressureTier": "Motivated",
                }
            )
        intel = {
            "leagueId": "test-med",
            "leagueName": "Test Median",
            "scoring": sc,
            "teams": teams,
            "mine": teams[0],
            "remainingSchedule": [[(1, 2), (3, 4)], [(1, 3), (2, 4)]],
            "liveWeekOverrides": {},
            "draws": 300,
        }
        bijan = self._by_name(u, "Bijan Robinson")
        henry = self._by_name(u, "Derrick Henry")
        # Move 1: Trade Bijan 1 -> 2, Move 2: Send 2027 Rd 1 pick 2 -> 1, Move 3: Add FA Derrick Henry -> 2, Move 4: Drop Tony Pollard 1 -> 0
        pollard = self._by_name(u, "Tony Pollard")
        moves = [
            {"kind": "player", "gsisId": bijan["gsisId"], "name": bijan["name"], "fromRid": 1, "toRid": 2},
            {"kind": "pick", "label": "2027 Rd 1", "season": "2027", "round": 1, "fromRid": 2, "toRid": 1},
            {"kind": "player", "gsisId": henry["gsisId"], "name": henry["name"], "fromRid": 0, "toRid": 2},
            {"kind": "player", "gsisId": pollard["gsisId"], "name": pollard["name"], "fromRid": 1, "toRid": 0},
        ]
        sim = simulate_league_moves(intel, moves, u, None, draws=300)
        self.assertEqual(sim["movesApplied"], 4)
        t_by_rid = {t["roster_id"]: t for t in sim["teams"]}
        # Team 2 got Bijan + Derrick Henry minus 2027 Rd 1 (+2,444 net Intrinsic!)
        self.assertGreater(t_by_rid[2]["deltaMu"], 10.0)
        self.assertGreater(t_by_rid[2]["deltaIntrinsic"], 1500)
        self.assertTrue(t_by_rid[2]["addedStarters"])
        # Team 1 lost Bijan & Pollard + gained pick (lower Mu)
        self.assertLess(t_by_rid[1]["deltaMu"], -5.0)
        self.assertEqual(len(t_by_rid[1]["picks"]), 2)
        self.assertEqual(len(t_by_rid[2]["picks"]), 0)

        # Render League Lab HTML and assert zero AI-wrapper copy
        page_html = render_league_lab_page(intel, u, THESIS_PRESETS["baseline"].active_summary(), lambda x: html.escape(str(x), quote=True))
        self.assertIn("rz-league-lab-state", page_html)
        verdict_txt = " ".join(v["body"] for v in sim["verdict"])
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|powered by)\b", page_html + " " + verdict_txt, re.IGNORECASE))

    def test_glossary_terms_payload_page_and_voice_law(self) -> None:
        import html
        from razzle.glossary import GLOSSARY_TERMS, glossary_payload, glossary_tip, render_glossary_page

        required_keys = (
            "equity_scale", "dcf", "par", "comps", "market", "cost", "market_edge",
            "football_field", "valuation_bridge", "rb_cliff", "konami_qb", "td_skeptic",
            "recency_tilt", "ceiling_floor", "vol_vs_eff", "draft_faith", "horizon_tilt",
            "optimal_lineup", "weekly_sd", "league_median", "monte_carlo", "trade_pressure",
            "playoff_reseed", "leverage_score", "ros_availability", "age_curve", "consistency_floor",
        )
        payload = glossary_payload()
        self.assertIn("categories", payload)
        self.assertIn("terms", payload)
        for k in required_keys:
            self.assertIn(k, GLOSSARY_TERMS, f"Missing glossary key: {k}")
            t = GLOSSARY_TERMS[k]
            for field in ("key", "title", "short", "category", "plain", "why", "formula", "changes", "example"):
                self.assertTrue(t.get(field), f"Glossary term {k} missing field {field}")

        tip_html = glossary_tip("dcf", "Intrinsic DCF")
        self.assertIn('data-glossary="dcf"', tip_html)
        self.assertIn("gl-tip-btn", tip_html)

        page_html = render_glossary_page(lambda x: html.escape(str(x), quote=True))
        self.assertIn("gl-page", page_html)
        self.assertIn("gl-search-input", page_html)
        self.assertIn("math-disclosure", page_html)
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", page_html, re.IGNORECASE))

    def test_player_math_breakdown_parity_and_builder_render(self) -> None:
        import math
        import app

        red_sc = compile_sleeper_scoring(
            {
                "name": "Redraft 1QB",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN"],
            }
        )
        red_u = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc)

        for universe, nm in (
            (self.base, "Bijan Robinson"),
            (self.base, "Ja'Marr Chase"),
            (self.base, "Puka Nacua"),
            (red_u, "Bijan Robinson"),
            (red_u, "Puka Nacua"),
        ):
            row = self._by_name(universe, nm)
            mb = row.get("mathBreakdown")
            self.assertIsInstance(mb, dict)
            for k in ("ppgSteps", "dcfModel", "cashFlows", "pillarNotes"):
                self.assertIn(k, mb)
            dm = mb["dcfModel"]
            cfs = mb["cashFlows"]
            self.assertTrue(cfs)
            pv_sum = sum(float(c["pvPar"]) for c in cfs)
            self.assertAlmostEqual(pv_sum, float(dm["pvTotal"]), delta=1.2)

            # Closed-form formula parity check (within ±1 equity point)
            if dm.get("allowZero") and float(dm["pvTotal"]) <= 1e-6:
                rebuilt = 0
            else:
                raw = ((max(0.0, float(dm["pvTotal"])) / max(15.0, float(dm["normAnchor"]))) ** 0.88) * 8600.0 * float(dm["posScale"]) * float(dm["factorTilt"]) + float(dm["optionVal"])
                if raw > 9500.0:
                    raw = 9500.0 + 2200.0 * (1.0 - math.exp(-(raw - 9500.0) / 3500.0))
                rebuilt = int(round(max(0.0 if dm.get("allowZero") else 100.0, raw)))
            self.assertLessEqual(abs(rebuilt - int(dm["finalIntrinsic"])), 1)
            self.assertEqual(int(dm["finalIntrinsic"]), int(row["intrinsicValue"]))

        # Render full /player page for Bijan Robinson and verify Show-the-Math builder + glossary tips + Voice Law
        sheet_html = app.page_player({"name": "Bijan Robinson"}, thesis=THESIS_PRESETS["baseline"], val_universe=self.base)
        self.assertIn("rz-player-math-data", sheet_html)
        self.assertIn("rz-dcf-builder", sheet_html)
        self.assertIn("Show the Math", sheet_html)
        self.assertIn('data-glossary="dcf"', sheet_html)
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", sheet_html, re.IGNORECASE))

    def test_passwordless_connect_home_math_and_pressure_breakdown(self) -> None:
        import html
        import app
        from razzle.views import render_portfolio_desk

        # Passwordless connect screens for /home, /war-room, and /league-lab have zero password inputs
        conn_home = app.page_connect(next_path="/home", active="home", title="My League", thesis=THESIS_PRESETS["baseline"])
        conn_war = app.page_connect(next_path="/war-room", active="war", title="War Room", war=True, thesis=THESIS_PRESETS["baseline"])
        conn_ll = render_league_lab_page(None, self.base, THESIS_PRESETS["baseline"].active_summary(), lambda x: html.escape(str(x), quote=True))
        for doc in (conn_home, conn_war, conn_ll):
            self.assertIn("connect-hero-card", doc)
            self.assertIn("/guest/connect", doc)
            self.assertIn("leshk12", doc)
            self.assertIn("gwyontanamobay", doc)
            self.assertNotIn('type="password"', doc)
            self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", doc, re.IGNORECASE))

        # Home portfolio desk renders verdict, collapsible Show-the-Math with sensitivity strip, clean 7-col ledger, and pressure formula
        sc = default_scoring()
        pb = {"winPct": 0.542, "gamesPlayed": 24, "bubblePts": 38.9, "activityPts": 18.0, "windowPts": 5.0, "total": 62, "formula": "clamp(38.9 bubble + 18.0 activity + 5.0 window, 12..98) = 62/100"}
        team = {
            "roster_id": 1, "label": "QB1", "isMine": True, "record": "14-10", "h2hRecord": "7-5", "medianRecord": "7-5",
            "pf": 1720.5, "titlePct": 16.4, "playoffPct": 83.7, "expWins": 15.8, "weeklyMu": 144.2, "weeklySd": 21.4,
            "playerIntrinsic": 62000, "playerMarket": 59500, "picksValue": 7400, "intrinsicValue": 69400, "marketValue": 66900,
            "netEdge": 2500, "posIntrinsic": {"QB": 18000, "RB": 15000, "WR": 22000, "TE": 7000, "PICK": 7400},
            "avgAge": 25.1, "archetype": "CONTENDER", "pressure": 62, "pressureTier": "Motivated", "pressureBreakdown": pb,
            "optStarters": [{"slot": "QB", "pos": "QB", "name": "Josh Allen", "ppg": 24.5, "rawPpg": 24.5, "avail": 1.0, "sd": 7.8, "intrinsic": 9500, "gsisId": "00-0034857"}],
            "assets": [], "picks": [{"label": "2027 Rd 1", "value": 4500}],
            "sensitivity": [
                {"deltaPpg": -5, "label": "-5 PPG", "playoffPct": 72.5, "titlePct": 11.2, "isCurrent": False},
                {"deltaPpg": 0, "label": "Current", "playoffPct": 83.7, "titlePct": 16.4, "isCurrent": True},
                {"deltaPpg": 5, "label": "+5 PPG", "playoffPct": 91.2, "titlePct": 22.8, "isCurrent": False},
                {"deltaPpg": 10, "label": "+10 PPG", "playoffPct": 96.4, "titlePct": 30.1, "isCurrent": False},
            ],
        }
        intel = {
            "leagueId": "test-1", "leagueName": "TheRealNFL", "scoring": sc, "teams": [team], "mine": team,
            "flags": [], "tradeTargets": [], "precedentTrades": [], "draws": 2000,
            "oddsMath": {"draws": 2000, "remainingWeeks": 2, "gamesPerWeek": 2, "leagueAverageMatch": False, "playoffTeams": 6, "reseed": True, "liveWeek": 13, "medianExplainer": "Standard H2H."},
        }
        desk_html = render_portfolio_desk(intel, THESIS_PRESETS["baseline"], lambda x: html.escape(str(x), quote=True))
        self.assertIn("hero-verdict", desk_html)
        self.assertIn("math-disclosure", desk_html)
        self.assertIn("math-sensitivity-strip", desk_html)
        self.assertIn("ledger-clean", desk_html)
        self.assertIn("62/100", desk_html)
        self.assertIn('data-glossary="equity_scale"', desk_html)
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", desk_html, re.IGNORECASE))

    def test_empirical_weekly_vorp_and_redraft_clean_summary(self) -> None:
        from razzle.glossary import GLOSSARY_TERMS

        self.assertIn("weekly_vorp", GLOSSARY_TERMS)
        self.assertIn("start_sit_audit", GLOSSARY_TERMS)
        self.assertGreaterEqual(len(GLOSSARY_TERMS), 29)

        bijan = self._by_name(self.base, "Bijan Robinson")
        jj = self._by_name(self.base, "Justin Jefferson")
        etn = self._by_name(self.base, "Travis Etienne")
        for row in (bijan, jj, etn):
            rd = row.get("relativeDominance") or {}
            self.assertIn("weeklyVorpAvg", rd)
            self.assertIn("empiricalRepPpg", rd)
            self.assertTrue(rd.get("badgeText"))
            self.assertEqual(row["mathBreakdown"]["dcfModel"]["replacementPpg"], rd["empiricalRepPpg"])
        # Sanity calibration verified (Loop 1 audit fixes)
        self.assertGreater(jj["intrinsicValue"], 4000)
        self.assertGreater(etn["intrinsicValue"], 500)

        # Redraft mode has zero Dynasty leakage and optionVal == 0
        red_sc = compile_sleeper_scoring(
            {
                "name": "THE HIREMATH OPEN",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0, "pass_td": 4.0, "pass_int": -1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN"],
            }
        )
        red_u = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc)
        red_sum = " ".join(red_u.get("thesis") or [])
        self.assertIn("Redraft", red_sum)
        self.assertNotIn("5y DCF", red_sum)
        bijan_r = self._by_name(red_u, "Bijan Robinson")
        self.assertEqual(bijan_r["mathBreakdown"]["dcfModel"]["optionVal"], 0.0)

    def test_per_session_intel_isolation_a_vs_b(self) -> None:
        from razzle import intel as intel_mod

        red_sc = compile_sleeper_scoring(
            {
                "name": "Redraft Isolation Test",
                "total_rosters": 12,
                "settings": {"type": 0, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX"],
            }
        )
        bijan = self._by_name(self.base, "Bijan Robinson")
        gid = bijan["gsisId"]
        sid_a = "test_session_alpha_999"
        sid_b = "test_session_beta_999"
        try:
            intel_mod.set_session_override(
                sid_a, gsis_id=gid, status_override="Season-Ending IR", return_week_override=99, note="Private test"
            )
            intel_mod.ingest_session_intel(sid_a, gsis_id=gid, text="Private desk note: shut down for season")
            ov_a = intel_mod.get_session_intel_overlay(sid_a)
            ov_b = intel_mod.get_session_intel_overlay(sid_b)
            self.assertIn(gid, ov_a)
            self.assertNotIn(gid, ov_b)

            val_a = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc, session_intel=ov_a)
            val_b = compute_valuations(THESIS_PRESETS["baseline"], scoring=red_sc, session_intel=ov_b)
            self.assertEqual(self._by_name(val_a, "Bijan Robinson")["intrinsicValue"], 0)
            self.assertGreater(self._by_name(val_b, "Bijan Robinson")["intrinsicValue"], 5000)
        finally:
            intel_mod.clear_session_intel(sid_a)
            intel_mod.clear_session_intel(sid_b)

    def test_playoff_brackets_best_ball_first_downs_and_start_sit_audit(self) -> None:
        from razzle.portfolio import build_weekly_matchup_audit

        sc = compile_sleeper_scoring(
            {
                "name": "BestBall FD",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 8, "playoff_week_start": 15, "best_ball": 1},
                "scoring_settings": {"rec": 1.0, "bonus_fd_rec": 0.5, "bonus_fd_rush": 0.5, "pass_fd": 0.25},
                "roster_positions": ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "SUPER_FLEX", "BN"],
            }
        )
        self.assertTrue(sc.best_ball)
        self.assertAlmostEqual(sc.bonus_fd_rec, 0.5)
        self.assertAlmostEqual(sc.bonus_fd_rush, 0.5)
        cutoffs = sc.positional_starter_cutoffs()
        self.assertGreater(cutoffs["WR"], cutoffs["TE"])

        # Live W15 playoff bracket simulation: eliminated team (roster 5) gets exact 0.0%
        teams = [
            {"roster_id": i, "wins": 10 - i, "ties": 0, "pf": 1600.0 - i * 40, "weeklyMu": 130.0, "weeklySd": 18.0}
            for i in range(1, 9)
        ]
        bracket = [
            {"r": 1, "m": 1, "t1": 1, "t2": 4, "w": 1},
            {"r": 1, "m": 2, "t1": 2, "t2": 3, "w": None},
            {"r": 2, "m": 3, "t1": 1, "t2": None, "t2_from": {"w": 2}, "w": None},
        ]
        odds = simulate_league_odds(
            teams, remaining_matchups=[], playoff_teams=4, playoff_bracket=bracket, draws=300
        )
        self.assertEqual(odds[4]["titlePct"], 0.0)
        self.assertEqual(odds[5]["titlePct"], 0.0)
        self.assertGreater(odds[1]["titlePct"], 20.0)

        # Start/Sit audit detects strong bench player sitting behind weaker starter
        bijan = self._by_name(self.base, "Bijan Robinson")
        pollard = self._by_name(self.base, "Tony Pollard")
        sc_std = compile_sleeper_scoring(
            {
                "name": "Audit League",
                "total_rosters": 12,
                "settings": {"type": 2, "playoff_teams": 6, "playoff_week_start": 15},
                "scoring_settings": {"rec": 1.0},
                "roster_positions": ["RB", "BN"],
            }
        )
        my_team = {
            "roster_id": 1, "label": "My Team", "weeklyMu": bijan["thesisPpg"], "weeklySd": 12.0,
            "playerIds": ["s_pollard", "s_bijan"],
            "reserveIds": [],
            "optStarters": [{"slot": "RB", "pos": "RB", "name": bijan["name"], "ppg": bijan["thesisPpg"], "sd": 8.0, "gsisId": bijan["gsisId"], "sleeperId": "s_bijan"}],
            "assets": [
                {"gsisId": bijan["gsisId"], "sleeperId": "s_bijan", "name": bijan["name"], "pos": "RB", "effPpg": bijan["thesisPpg"], "ppg": bijan["thesisPpg"], "sd": 8.0, "injury": "", "slotTag": "STARTER"},
                {"gsisId": pollard["gsisId"], "sleeperId": "s_pollard", "name": pollard["name"], "pos": "RB", "effPpg": pollard["thesisPpg"], "ppg": pollard["thesisPpg"], "sd": 7.0, "injury": "", "slotTag": "BENCH"},
            ],
        }
        opp_team = {"roster_id": 2, "label": "Rival", "weeklyMu": 18.0, "weeklySd": 12.0, "playerIds": [], "reserveIds": [], "optStarters": [], "assets": []}
        s_idx = {
            "s_bijan": {"name": bijan["name"], "position": "RB", "team": bijan["team"], "gsis_id": bijan["gsisId"]},
            "s_pollard": {"name": pollard["name"], "position": "RB", "team": pollard["team"], "gsis_id": pollard["gsisId"]},
        }
        audit = build_weekly_matchup_audit(
            my_team=my_team,
            teams_enriched=[my_team, opp_team],
            snapshot={"teams": []},
            scoring=sc_std,
            sleeper_index=s_idx,
            val_universe=self.base,
            league_id="unit_audit",
            audit_week=14,
            remaining_schedule=[[(1, 2)]],
            matchups_override=[
                {"roster_id": 1, "matchup_id": 1, "starters": ["s_pollard"], "points": 0.0},
                {"roster_id": 2, "matchup_id": 1, "starters": [], "points": 0.0},
            ],
        )
        self.assertGreater(audit["pointsLeftOnBench"], 3.0)
        self.assertTrue(audit["swaps"])
        self.assertEqual(audit["swaps"][0]["benchName"], "Bijan Robinson")

    def test_live_math_war_room_trade_startsit_why_and_voice_law(self) -> None:
        for q in (
            "Trade Ja'Marr Chase + 2027 1st for Bijan Robinson",
            "Start Bijan Robinson or Jahmyr Gibbs?",
            "Why is Bijan Robinson valued where he is?",
        ):
            replies = answer_war_room(
                q,
                val_universe=self.base,
                league_intel=None,
                thesis_summary=THESIS_PRESETS["baseline"].active_summary(),
            )
            self.assertTrue(replies, f"Empty War Room reply for: {q}")
            txt = " ".join(r["body"] for r in replies)
            self.assertTrue(any(ch.isdigit() for ch in txt), f"Expected live numbers in reply for: {q}")
            self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", txt, re.IGNORECASE))

    def test_screener_player_vorp_exports_and_health_freshness(self) -> None:
        import app
        from razzle.stats_sync import get_stats_freshness

        fresh = get_stats_freshness()
        self.assertGreaterEqual(int(fresh["maxWeek"]), 13)
        scr = app.screener_html(None, thesis=THESIS_PRESETS["baseline"])
        self.assertIn("freshness-bar", scr)
        self.assertIn("Compare →", scr)
        self.assertNotIn("MacBook", scr)

        bar = app.render_multi_league_bar(
            [{"league_id": "111", "name": "League One"}, {"league_id": "222", "name": "League Two"}],
            {"league_id": "111"},
            return_to="/home",
        )
        self.assertIn("multi-league-bar", bar)
        self.assertIn("League Two", bar)

        sheet = app.page_player({"name": "Bijan Robinson"}, thesis=THESIS_PRESETS["baseline"], val_universe=self.base)
        self.assertIn("vorp-badge", sheet)
        self.assertIn("vorp-week-table", sheet)
        self.assertIn("share-action-bar", sheet)
        self.assertIn("Private to your session", sheet)
        self.assertNotIn("MacBook", sheet)
        self.assertIsNone(re.search(r"\b(AI|LLM|chatbot|artificial intelligence|powered by)\b", sheet, re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
