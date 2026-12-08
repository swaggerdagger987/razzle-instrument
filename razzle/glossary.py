"""Plain-English Glossary & Open-Math Reference for Razzle (razzle.lol).

Covers every valuation pillar, all 8 gut levers, league/playoff simulation math,
and player usage metrics — readable with zero math background, auditable to the
exact equation for r/DynastyFF obsessives.
"""

from __future__ import annotations

import html
from typing import Any, Callable

GLOSSARY_CATEGORIES: list[dict[str, str]] = [
    {
        "id": "valuation",
        "title": "Valuation & Scale",
        "tagline": "How projected points above replacement become a 0–10,000 trade value.",
    },
    {
        "id": "levers",
        "title": "Your 8 Gut Levers",
        "tagline": "The eight sliders that re-price the entire board around your football thesis.",
    },
    {
        "id": "league",
        "title": "League, Lineup & Playoff Math",
        "tagline": "How your starting lineup, weekly variance, and schedule drive championship odds.",
    },
    {
        "id": "usage",
        "title": "Player Film & Usage",
        "tagline": "Workload share, aging curves, availability, and weekly floor signals.",
    },
]

_RAW_TERMS: list[dict[str, str]] = [
    # ------------------------------------------------------------------
    # Category 1: Valuation & Scale
    # ------------------------------------------------------------------
    {
        "key": "equity_scale",
        "title": "0–10,000 Equity Scale",
        "short": "Razzle's universal fantasy currency — 10,000 is generational cornerstone territory.",
        "category": "valuation",
        "plain": (
            "Every player and draft pick is priced on the same 0 to 10,000 scale so you can compare "
            "a star wide receiver against a rookie pick package at a glance. Rare generational outliers "
            "taper gently above 9,500 instead of blowing up the chart."
        ),
        "why": (
            "Trade calculators fail when raw projected points treat a 25-year-old WR1 and a 30-year-old "
            "RB the same. A shared equity currency lets you stack multi-player trades and future picks apples to apples."
        ),
        "formula": (
            "raw = ((max(0, PV_PAR) / normAnchor)^0.88) × 8600 × posScale × factorTilt + optionVal; "
            "if raw > 9500: Value = 9500 + 2200 × (1 − e^(−(raw − 9500) / 3500))"
        ),
        "changes": (
            "Present Value of PAR (PV_PAR), format & Superflex positional scale (posScale), "
            "your gut-lever factor tilt, and young draft-pedigree option value."
        ),
        "example": (
            "An elite 24-year-old Superflex QB or cornerstone WR lands around 8,800–10,200; "
            "a mid 2027 1st-round pick lands near 4,500; a bye-week flex sits near 1,200–2,000."
        ),
    },
    {
        "key": "dcf",
        "title": "Income DCF (Intrinsic Value)",
        "short": "Discounted cash flow of future Points Above Replacement across your horizon.",
        "category": "valuation",
        "plain": (
            "We project how many points above a waiver replacement a player will score each season, "
            "discount future years because tomorrow is less certain than today, and convert the sum "
            "into a 0–10,000 value."
        ),
        "why": (
            "Consensus rankings follow hype and last week's box score. DCF forces every take through "
            "aging curves, durability, league scoring rules, and time preference so you spot mispriced studs."
        ),
        "formula": (
            "PV_PAR = Σ_{t=0}^{H−1} [ (PAR_pg,t × Games_t) / (1 + r)^t ], "
            "where t = 0 is 2026 ROS (35% season slice in Dynasty, 4.0 games in Redraft) and t ≥ 1 are full seasons."
        ),
        "changes": (
            "Projected PPG, positional replacement PPG, aging curve, expected games, ROS injury availability, "
            "Time Horizon (H), Discount Rate (r), and all 8 gut levers."
        ),
        "example": (
            "Bijan Robinson scoring +9.5 PAR/gm over a 5-year horizon at a 15% discount builds ~550 PV PAR, "
            "mapping directly onto a top-tier ~9,400 Intrinsic Value."
        ),
    },
    {
        "key": "par",
        "title": "Points Above Replacement (PAR)",
        "short": "The weekly scoring margin above a freely available waiver starter.",
        "category": "valuation",
        "plain": (
            "Raw fantasy points lie across positions — a 16 PPG quarterback is barely above the wire in 1QB, "
            "while a 16 PPG tight end is a league-winner. PAR measures only the points a player adds above "
            "what anyone can stream off waivers."
        ),
        "why": (
            "Scarcity wins championships. Superflex drops QB replacement sharply because ~22 QBs start every week, "
            "immediately exploding QB PAR relative to 1QB leagues."
        ),
        "formula": (
            "PAR_pg = ProjPPG − RepPPG (if ProjPPG > RepPPG), else max(0, (ProjPPG − 0.72 × RepPPG) × 0.25); "
            "Annual_PAR = PAR_pg × ExpectedGames"
        ),
        "changes": (
            "League team count, starting lineup depth (QB/RB/WR/TE/FLEX/SF), PPR and TE Premium scoring rules, "
            "and the player's projected PPG."
        ),
        "example": (
            "In 12-team 1QB, empirical QB14 replacement sits near 16.5 PPG so a 19.5 PPG QB adds +3.0 PAR/gm. "
            "In 12-team Superflex, QB21 replacement drops near 11.7 PPG so that same QB adds +7.8 PAR/gm."
        ),
    },
    {
        "key": "weekly_vorp",
        "title": "Relative Dominance (Weekly VORP)",
        "short": "Week-by-week scoring edge above that exact week's positional replacement starter.",
        "category": "valuation",
        "plain": (
            "Instead of comparing every week to a fixed guess, Weekly VORP measures how many points a player "
            "beat that week's real positional cutoff by (for example, WR42 in a 12-team 3-WR league). "
            "A 15-point game in a brutal low-scoring WR week earns far more credit than in a shootout week."
        ),
        "why": (
            "Fantasy matchups are won week by week against the rest of your league. Weekly VORP and positional "
            "Z-score reveal who actually gave you a real positional edge every Sunday — and anchor Razzle's "
            "empirical replacement baseline directly to live 2026 NFL scoring."
        ),
        "formula": (
            "Weekly_VORP_{i,w} = Pts_{i,w} − R_{pos,w} (where R_{pos,w} is the N_starters-th active scorer at pos in week w); "
            "Weekly_Z_{i,w} = (Pts_{i,w} − μ_{pos,w}) / σ_{pos,w}; DCF uses empirical mean R̄_{pos}."
        ),
        "changes": (
            "Real 2026 weekly NFL box scores scored under your league's exact rules (PPR, TEP, PPFD, Pass TD) "
            "and your league's starting slot cutoffs (1QB vs Superflex, 2WR vs 3WR, FLEX count)."
        ),
        "example": (
            "Scoring 16.5 PPG in a 2026 WR environment where WR42 averages 8.95 PPG generates +7.7 VORP/wk "
            "(Top 5% WR), proving steady positional dominance even without 30-point spikes."
        ),
    },
    {
        "key": "comps",
        "title": "Peer Comps (Trading Comparables)",
        "short": "What the market pays for the 4 closest lookalike players at the same position.",
        "category": "valuation",
        "plain": (
            "Just like pricing a house from recent sales on the same block, Peer Comps finds the most "
            "similar market-priced players at the same position across production, age, workload, and draft "
            "pedigree, then averages what they trade for."
        ),
        "why": (
            "Comps catch quiet breakouts and unheralded profiles that have identical underlying stats to "
            "famous stars but trade at a 25% discount because of name recognition."
        ),
        "formula": (
            "dist = √((2.1·Δz_PPG)² + (w_age·Δz_Age)² + (1.15·Δz_Vol)² + (w_dc·Δz_DC)²); "
            "sim = round(100 · e^(−0.28 · dist)); Comps_Mid = Σ(sim_i · Market_i) / Σ sim_i (top 4 peers)"
        ),
        "changes": (
            "Projected PPG, player age, touch/target volume per game, NFL draft capital score, "
            "and live market prices of peer players (plus Dynasty vs Redraft age/capital weights)."
        ),
        "example": (
            "If a 23-year-old WR averages 16.8 PPG on 9.2 targets with Round 1 pedigree, his 90%+ similarity peers "
            "all trade around 6,800–7,400 — anchoring his Comps Mid near 7,100."
        ),
    },
    {
        "key": "market",
        "title": "Market Precedent Value",
        "short": "Live crowd trade price calibrated to your league's exact format.",
        "category": "valuation",
        "plain": (
            "This is the going street price — what managers across fantasy leagues are actually paying "
            "for this player right now in your format (Dynasty vs Redraft, Superflex vs 1QB, PPR)."
        ),
        "why": (
            "You never buy or sell a player against your model alone; you trade against your league mates. "
            "Knowing the live street price shows whether you should buy cheap, hold, or cash out at peak hype."
        ),
        "formula": (
            "Market_Mid = Format-calibrated crowd consensus value (with Low/High trade band and 30-day trend); "
            "falls back to Peer Comps when a player has no active market quote."
        ),
        "changes": (
            "Format toggle (Dynasty vs Redraft), Superflex vs 1QB, league team count, PPR setting, "
            "and live crowd trade pricing updates."
        ),
        "example": (
            "A hyped rookie RB might carry a 6,400 Market Value while your conservative DCF prices him at 5,100 — "
            "telling you the street is paying a +1,300 hype premium."
        ),
    },
    {
        "key": "cost",
        "title": "Draft & Replacement Cost",
        "short": "Blends original NFL draft capital with the cost to replace today's output.",
        "category": "valuation",
        "plain": (
            "Measures what it took to acquire a player's NFL pedigree blended with how expensive it is "
            "to buy their current weekly points above replacement. Young high-draft picks lean on pedigree; "
            "veterans lean on on-field output."
        ),
        "why": (
            "NFL teams stick with Round 1–2 investments far longer than Day 3 flyers. Cost Approach provides "
            "a grounded floor for slow-starting blue-chip rookies without ignoring proven production."
        ),
        "formula": (
            "NFL_Cap = 8200·e^(−0.0175·(Pick−1)) + 450 (SF R1 QB ×1.18, 1QB ×0.72); "
            "Fantasy_Rep = (900 + PAR_pg^1.28 × 520) × sf_qb; "
            "Cost = w_nfl·NFL_Cap + (1 − w_nfl)·Fantasy_Rep"
        ),
        "changes": (
            "NFL draft pick number, years of NFL experience (pedigree weight decays with age/experience), "
            "current PAR/gm, Superflex setting, and your Draft Pedigree Faith lever."
        ),
        "example": (
            "A top-10 NFL draft WR in Year 1 keeps ~55% weight on NFL capital (~7,500), insulating his floor "
            "even if rookie-year targets ramp slowly."
        ),
    },
    {
        "key": "market_edge",
        "title": "Market Edge (Mispricing)",
        "short": "Your Intrinsic DCF value minus the live Market price — positive is a buy.",
        "category": "valuation",
        "plain": (
            "The exact dollar-style gap between what your thesis says a player is worth and what the "
            "market is charging today. Green (+12% or more) flags a bargain; red (−12% or worse) flags "
            "a sell-high premium."
        ),
        "why": (
            "This is the scoreboard of roster building. Accumulating +800 to +1,500 Market Edge across "
            "four or five trades is how mid-tier teams turn into multi-year juggernauts."
        ),
        "formula": (
            "Edge = Intrinsic_DCF − Market_Value; "
            "Edge_% = 100 × Edge / max(400, Market_Value) "
            "(≥ +12% Undervalued · ≤ −12% Overvalued · else Fair Value)"
        ),
        "changes": (
            "Anything that moves your Intrinsic DCF (gut levers, team calls, injury intel, league scoring) "
            "or shifts the live consensus Market price."
        ),
        "example": (
            "If your DCF prices Ja'Marr Chase at 9,900 and Market sits at 8,700, Market Edge is +1,200 (+13.8%) — "
            "an Undervalued cornerstone under your thesis."
        ),
    },
    {
        "key": "football_field",
        "title": "4-Pillar Football Field",
        "short": "Side-by-side valuation bands across DCF, Peer Comps, Market, and Cost.",
        "category": "valuation",
        "plain": (
            "Borrowed from Wall Street deal books, the Football Field lines up all four valuation methods "
            "as horizontal Low–Mid–High bars on one shared axis so you immediately see where methods agree "
            "or clash."
        ),
        "why": (
            "A single number hides uncertainty. Seeing DCF above Market while Peer Comps agree with DCF "
            "gives you far stronger conviction than a lone outlier projection."
        ),
        "formula": (
            "Four parallel [Low, Mid, High] bars plus Composite Blend = "
            "50% Income DCF + 20% Market Precedent + 18% Peer Comps + 12% Draft Cost (renormalized if a pillar is absent)."
        ),
        "changes": (
            "Every input affecting the four pillars: DCF levers, peer pricing, live market consensus, "
            "and NFL draft pedigree."
        ),
        "example": (
            "When a veteran RB shows Income DCF 5,400–6,600, Peer Comps 5,200–6,200, and Market 4,100, "
            "the Football Field visually screams contender buy window."
        ),
    },
    {
        "key": "valuation_bridge",
        "title": "Auditable Valuation Bridge",
        "short": "Exact point-by-point waterfall from healthy baseline to final DCF price.",
        "category": "valuation",
        "plain": (
            "Breaks every player's price into four plain blocks: what they are worth healthy on neutral "
            "assumptions, what your gut levers added or subtracted, what injuries/IR took away, and what "
            "breaking news changed."
        ),
        "why": (
            "No mystery numbers. If a player's price drops 1,400 points, the Bridge shows instantly whether "
            "it came from your Zero-RB slider, a 3-week hamstring absence, or a depth-chart promotion."
        ),
        "formula": (
            "Healthy_Base + Gut_Delta + Availability_Delta + News_Delta = Final_Intrinsic_Value "
            "(exact integer reconciliation on every player)."
        ),
        "changes": (
            "Gut_Delta moves with your 8 sliders, team calls, and player nudges; Availability_Delta moves "
            "with Sleeper/film-room injury timelines; News_Delta moves with verified role/usage intel."
        ),
        "example": (
            "Puka Nacua on Season-Ending IR in Redraft: Healthy Base 7,200 + Gut 0 − Availability 7,200 + News 0 = 0. "
            "In Dynasty: Healthy Base 8,900 − Availability 1,100 = 7,800."
        ),
    },
    # ------------------------------------------------------------------
    # Category 2: Your 8 Gut Levers
    # ------------------------------------------------------------------
    {
        "key": "rb_cliff",
        "title": "RB Shelf-Life (Cliff vs Marathon)",
        "short": "Controls how harshly running backs age after 24 — Zero-RB vs Hero-RB.",
        "category": "levers",
        "plain": (
            "Slide left toward Age 24 Cliff if you believe running backs fall off fast and want to build "
            "around wide receivers. Slide right toward Age 28 Marathon if you trust elite backs to stay "
            "productive deep into their late twenties."
        ),
        "why": (
            "Zero-RB vs Hero-RB is the biggest philosophical split in dynasty football. One slider re-prices "
            "every RB and WR across the entire league to match your build strategy."
        ),
        "formula": (
            "For t = rb_cliff / 100: RB_peak = 24.0 + 2.0t; RB_post_decay = max(0.022, 0.058 × (1 − 0.56t)); "
            "RB_macro = 1 + 0.14t; WR_macro = 1 + 0.08(−t) when t < 0."
        ),
        "changes": (
            "The RB Shelf-Life slider (−100 to +100) in the Model Drawer or Zero-RB / Win-Now Soundbank presets."
        ),
        "example": (
            "Moving from Win-Now (+60) to Zero-RB (−90) trims a prime RB like Jahmyr Gibbs by 1,500+ points "
            "while lifting cornerstone WRs into the top overall tier."
        ),
    },
    {
        "key": "konami_qb",
        "title": "Konami Code (QB Rushing)",
        "short": "Extra value for dual-threat rushing QBs vs pure pocket passers.",
        "category": "levers",
        "plain": (
            "Rushing yards score 2.5× more per yard than passing yards and rushing TDs score 6 vs 4. "
            "Slide right (Konami Maxi) to pay up for dual-threat rushing floors; slide left (Pocket Purist) "
            "if you think rushing QBs wear down or regress."
        ),
        "why": (
            "Dual-threat QBs like Josh Allen, Lamar Jackson, and Jalen Hurts break fantasy scoring math "
            "because 600 rushing yards equals 1,500 passing yards."
        ),
        "formula": (
            "rush_share = (Rush_Yds × rush_yd_pt + Rush_TDs × rush_td_pt) / Total_QB_Pts; "
            "konami_mult = clamp(1 + (konami_qb / 100) × (rush_share − 0.16) × 1.15, 0.76, 1.28)"
        ),
        "changes": (
            "The Konami Code slider (−100 to +100), the QB's multi-season rushing point share, "
            "and league passing TD scoring (4pt vs 6pt)."
        ),
        "example": (
            "At +95 Konami Maxi, a QB generating 36% of points on the ground gets a ~1.22× PPG lift, "
            "catapulting Josh Allen and Lamar Jackson past pure pocket passers."
        ),
    },
    {
        "key": "td_skeptic",
        "title": "TD Luck Skepticism",
        "short": "Fade unsustainable touchdown spikes toward sticky yards & touches, or ride hot TDs.",
        "category": "levers",
        "plain": (
            "Touchdowns swing wildly from year to year while yards, carries, and targets are much stickier. "
            "Slide left to strip out TD luck and trust volume/yardage; slide right if you believe elite "
            "red-zone scorers keep finding the paint."
        ),
        "why": (
            "Buying high-yardage, low-TD players before positive TD regression — and selling 18-TD outliers — "
            "is one of the highest-hit-rate edges in fantasy football."
        ),
        "formula": (
            "Regressed_PPG = (Actual_Pts − Actual_TD_Pts + Expected_TD_Pts(Yards, Touches)) / GP; "
            "t < 0 blends up to 85% toward Regressed_PPG; t > 0 adds +0.45t × (Actual − Regressed)."
        ),
        "changes": (
            "The TD Luck Skepticism slider (−100 to +100) and each player's gap between actual TDs "
            "and yardage/touch-implied expected TDs across 2024–2026."
        ),
        "example": (
            "Under Fade TD Flukes (−95), yardage/touch monster Bijan Robinson climbs while TD-heavy scorers "
            "give back fragile touchdown surplus — creating a 1,000+ point relative swing."
        ),
    },
    {
        "key": "recency_tilt",
        "title": "Recency vs Track Record",
        "short": "Weights live 2026 breakouts against proven 2024–2025 production.",
        "category": "levers",
        "plain": (
            "Slide right (2026 Hot Hand) if you trust what your eyes are seeing this season right now. "
            "Slide left (3-Yr Body of Work) if you refuse to overreact to small in-season samples and trust "
            "multi-year resumes."
        ),
        "why": (
            "Some breakouts are permanent role takeovers (buy early before the market catches up); "
            "others are 5-game mirages. This lever lets you set exactly how fast you update."
        ),
        "formula": (
            "For t = recency_tilt / 100: w_2026 × max(0.25, 1 + 1.35t), "
            "w_2025 × max(0.20, 1 − 0.65t), w_2024 × max(0, 1 − 0.95t), w_prior × (1 − 0.30t)."
        ),
        "changes": (
            "The Recency vs Track Record slider (−100 to +100) and games played in 2026, 2025, and 2024."
        ),
        "example": (
            "A 2026 sophomore breakout jumping from 10.5 PPG in 2025 to 18.2 PPG in 2026 jumps several tiers "
            "under Breakout Truther (+95) while staying cautious under 3-Yr Body of Work (−80)."
        ),
    },
    {
        "key": "ceiling_floor",
        "title": "Ceiling vs Floor (Spike Weeks)",
        "short": "Rewards boom-week ceiling for playoffs or steady weekly floor for survival.",
        "category": "levers",
        "plain": (
            "Slide right (Spike Weeks) to pay up for explosive players who can drop 35 points in Weeks 15–17 "
            "and single-handedly win a playoff round. Slide left (Safe Floor) to favor steady scorers who "
            "rarely post duds."
        ),
        "why": (
            "In Best Ball and top-heavy playoff brackets, spike weeks win trophies. In League Median and "
            "razor-thin regular seasons, avoiding 4-point duds keeps you alive."
        ),
        "formula": (
            "ceiling_floor_adj = (ceiling_floor / 100) × 0.42 × (Player_Weekly_SD − Position_Avg_SD) "
            "added directly to effective PPG."
        ),
        "changes": (
            "The Ceiling vs Floor slider (−100 to +100) and how volatile a player's weekly scores are "
            "compared to the positional average σ."
        ),
        "example": (
            "A boom/bust WR with 9.8 weekly σ (vs 6.8 WR avg) gains +1.1 PPG under Spike Weeks (+90), "
            "while a metronomic 12-catch slot WR gains ground under Safe Floor (−60)."
        ),
    },
    {
        "key": "vol_vs_eff",
        "title": "Volume vs Big-Play Efficiency",
        "short": "Favors target/touch hogs (left) or explosive yards-per-touch breakers (right).",
        "category": "levers",
        "plain": (
            "Two players can both average 16 PPG: one gets 10 targets a game for 85 yards, the other gets "
            "5 targets for 115 yards. Slide left to bet on earned volume; slide right to bet on elite "
            "efficiency and explosive playmakers."
        ),
        "why": (
            "Volume is typically stickier week to week, while elite efficiency identifies rare talents "
            "whose fantasy ceilings explode the moment their snap share rises."
        ),
        "formula": (
            "ve_tilt = 1 + (vol_vs_eff / 100) × ((Efficiency_Percentile − Volume_Percentile) / 100) × 0.24 "
            "multiplied into equity value."
        ),
        "changes": (
            "The Volume vs Big-Play slider (−100 to +100) and the gap between a player's positional "
            "efficiency percentile and touch/target volume percentile."
        ),
        "example": (
            "A 95th-percentile efficiency / 55th-percentile volume big-play WR gets a ~+10% value lift "
            "at +100 Big-Play, and a ~−10% trim at −100 Target Hog."
        ),
    },
    {
        "key": "draft_faith",
        "title": "Draft Pedigree Faith",
        "short": "How much NFL Round 1–2 draft capital protects young players' upside value.",
        "category": "levers",
        "plain": (
            "Slide right (Trust Pedigree) to give high NFL draft picks extra leash and upside option value "
            "through age 25. Slide left (NFL Tape Only) to judge players strictly on actual fantasy points "
            "scored, ignoring where they were drafted."
        ),
        "why": (
            "First-round talent gets multiple chances and priority offensive schemes — but clinging too long "
            "to draft busts is a classic dynasty trap. Set your exact pedigree threshold here."
        ),
        "formula": (
            "OptionVal (Dynasty, age ≤ 25) = dcScore × 10 × max(0, 1 + 1.2 × (draft_faith / 100)); "
            "Cost NFL weight scales by (1 + 0.55 × draft_faith / 100)."
        ),
        "changes": (
            "The Draft Pedigree Faith slider (−100 to +100), the player's NFL draft pick slot, "
            "age (option value applies at age ≤ 25 in Dynasty), and years of experience."
        ),
        "example": (
            "At −100 NFL Tape Only, young draft option value drops near zero so a Day 3 breakout outranks "
            "a struggling top-15 pick purely on earned production."
        ),
    },
    {
        "key": "horizon_tilt",
        "title": "Time Horizon & Discount Rate",
        "short": "Win-Now (2y / 28% discount) vs Forever Dynasty (7y / 8% discount).",
        "category": "levers",
        "plain": (
            "Controls how far ahead your valuation looks and how heavily you discount future seasons. "
            "Contenders care about banners this year and next (Win-Now); rebuilders gladly trade 2026 "
            "points for 2028–2031 youth (Forever)."
        ),
        "why": (
            "A contender and a rebuilder should NEVER share the same trade chart. Tilting Horizon reveals "
            "win-win trades where a contender buys cheap veteran points and a rebuilder buys long-run equity."
        ),
        "formula": (
            "For t = horizon_tilt / 100: Horizon = clamp(round(5 + 2.5t), 2, 8) yrs; "
            "Discount r = 0.15 + 0.13(−t) if t < 0 else 0.15 − 0.07t (8% to 28%)."
        ),
        "changes": (
            "The Time Horizon slider (−100 to +100) and Dynasty vs Redraft format mode "
            "(Redraft automatically locks Horizon to 1 rest-of-season stretch)."
        ),
        "example": (
            "Flipping from Forever (+85) to Win-Now (−95) shrinks the window from 7 years @ 9% to 2 years @ 27%, "
            "surging veteran producers like Derrick Henry or George Kittle for a title push."
        ),
    },
    # ------------------------------------------------------------------
    # Category 3: League, Lineup & Playoff Math
    # ------------------------------------------------------------------
    {
        "key": "optimal_lineup",
        "title": "Optimal Lineup Projection (μ)",
        "short": "Your strongest healthy starting lineup summed across every league slot.",
        "category": "league",
        "plain": (
            "Razzle automatically fills your league's exact starting slots (QB, RB, WR, TE, FLEX, SUPER_FLEX, "
            "plus baseline K/DEF when used) with your highest-projected healthy players and sums their expected PPG."
        ),
        "why": (
            "Bench depth doesn't score points on Sunday. Championship odds depend on your starting lineup's "
            "weekly scoring firepower — and whether an injury forces a 6-PPG backup into your FLEX."
        ),
        "formula": (
            "Lineup_μ = Σ_{s ∈ Starters} (Player_PPG_s × Availability_s); "
            "IR / Out / PUP / Suspended players receive 0.0 availability and sit automatically."
        ),
        "changes": (
            "Adding or trading starters, injury designations (Out/Doubtful/Questionable/IR), "
            "your league's exact starting roster slots, and any gut-lever PPG changes."
        ),
        "example": (
            "Upgrading a 9.5 PPG FLEX to a 15.5 PPG WR immediately raises Optimal Lineup μ by +6.0 PPG "
            "every remaining week and every playoff round."
        ),
    },
    {
        "key": "weekly_sd",
        "title": "Weekly Volatility (σ)",
        "short": "How widely a player or starting lineup swings above or below average each week.",
        "category": "league",
        "plain": (
            "Standard deviation (σ) measures week-to-week rollercoaster risk. Roughly two-thirds of weeks "
            "land within ±1σ of the projection — higher σ means bigger boom/bust swings, lower σ means "
            "dependable steady scores."
        ),
        "why": (
            "Underdogs actually benefit from higher σ (volatility gives you puncher's-chance upsets), "
            "while heavy favorites and League Median contenders prefer tighter σ so they don't lose to a dud week."
        ),
        "formula": (
            "Player_σ = pstdev(weekly_ppr) × scoring_mult (or engine σ); "
            "Lineup_σ = √(max(16, Σ_{s ∈ Starters} Starter_σ_s²))"
        ),
        "changes": (
            "Historical 2025–2026 weekly scoring dispersion, league PPR/pass-TD scoring multipliers, "
            "and which starters occupy your active lineup."
        ),
        "example": (
            "A lineup with μ = 132.0 and σ = 21.0 typically scores between 111 and 153 on a normal Sunday, "
            "with ~16% odds of exploding past 153."
        ),
    },
    {
        "key": "league_median",
        "title": "League Median (Dual-Win Scoring)",
        "short": "Play 2 games every week: 1 vs your opponent + 1 vs the league median score.",
        "category": "league",
        "plain": (
            "In Sleeper League Median leagues, you earn one win for beating your weekly matchup AND a "
            "second win if your score finishes in the top half of the league that week — so a 12-week "
            "season produces 24 total decisions."
        ),
        "why": (
            "Median scoring cuts schedule luck in half and quietly rewards steady, high-floor rosters "
            "that avoid bottom-half clunkers. Every +5 PPG starter upgrade pulls double duty every Sunday."
        ),
        "formula": (
            "Weekly Wins = I(Score > OppScore) + I(Score > median(AllTeams)); "
            "Razzle also applies a consistency floor adjustment: medianFloorAdj = −0.28 × 0.42 × (SD − PosAvgSD)."
        ),
        "changes": (
            "Automatically detected from your Sleeper league's `league_average_match` setting "
            "(1 = enabled, 0 = standard H2H)."
        ),
        "example": (
            "In a 12-team Median league, scoring 138 points and losing to the week's 150-point high scorer "
            "still earns a 1–1 week instead of an unlucky 0–1."
        ),
    },
    {
        "key": "monte_carlo",
        "title": "Monte Carlo Playoff & Title Odds",
        "short": "Thousands of simulated seasons using your exact remaining schedule and live scores.",
        "category": "league",
        "plain": (
            "We simulate the rest of your league's regular season and full playoff bracket 2,000 times. "
            "Each run rolls realistic weekly scores from every team's lineup average and volatility, "
            "tracks ties by Points For, and crowns a champion."
        ),
        "why": (
            "Standings alone miss schedule difficulty, live mid-week points already banked, bye-week "
            "equity, and how much a single trade actually moves your trophy odds."
        ),
        "formula": (
            "Per draw (N = 2,000 deterministic xorshift32 draws): Score_i = max(20, μ_i + σ_i·Z) "
            "(or Banked + max(0, Rem_μ + Rem_σ·Z) in a live week); rank by (Wins, PF) and play out bracket."
        ),
        "changes": (
            "Current record & Points For, remaining weekly matchups, live in-progress banked points, "
            "every team's Optimal Lineup μ and σ, League Median rule, and Playoff Re-Seed rule."
        ),
        "example": (
            "Adding +5 PPG to a bubble contender's lineup can swing Playoff % by +8 to +15 percentage points "
            "and nearly double championship equity if it unlocks a top-2 bye."
        ),
    },
    {
        "key": "trade_pressure",
        "title": "Manager Trade Pressure",
        "short": "0–100 urgency meter combining bubble tension, trade/wire habits, and roster age.",
        "category": "league",
        "plain": (
            "Estimates how itchy a rival manager is to make a deal right now. Teams sitting right on "
            "the playoff bubble with an older win-now core and an active transaction history score highest."
        ),
        "why": (
            "Great trades happen when you pitch the right manager at the right moment — targeting a "
            "Desperate (70+) bubble rival beats spamming offers to a Comfortable (30) runaway #1 seed."
        ),
        "formula": (
            "Pressure = clamp(round(BubblePts + ActivityPts + WindowPts), 12, 98); "
            "Bubble = max(0, 1 − |Win% − 0.50| × 3.2) × 45; "
            "Activity = min(35, Trades × 10 + Waivers × 0.9); Window = 20 (win-now) | 10 (rebuild) | 5 (steady)."
        ),
        "changes": (
            "Current win percentage (peaks right at .500), completed season trades and waiver moves "
            "pulled from Sleeper, and roster average age."
        ),
        "example": (
            "A 7–7 (.500) team with 2 trades, 10 waivers, and a steady window scores "
            "45.0 bubble + 29.0 activity + 5.0 window = 79/100 (Desperate)."
        ),
    },
    {
        "key": "playoff_reseed",
        "title": "Playoff Re-Seeding vs Fixed Bracket",
        "short": "Whether the #1 seed automatically draws the lowest surviving underdog in Round 2.",
        "category": "league",
        "plain": (
            "In a 6-team playoff, seeds #1 and #2 get first-round byes. With Re-Seeding on, the #1 seed "
            "always plays the worst remaining seed in the semifinals (e.g., #6 if they upset #3). In a "
            "Fixed Bracket, #1 always plays the winner of #4 vs #5."
        ),
        "why": (
            "Re-seeding makes fighting for the #1 seed noticeably more valuable than settling for #2, "
            "shifting late-season start/sit and deadline trade calculus."
        ),
        "formula": (
            "If playoff_seed_type == 1: #1 plays max_seed(QF1_winner, QF2_winner) and #2 plays min_seed(...); "
            "if 0: #1 plays winner(4v5) and #2 plays winner(3v6)."
        ),
        "changes": (
            "Automatically compiled from your Sleeper league's `playoff_seed_type` setting."
        ),
        "example": (
            "If #6 upsets #3 and #4 beats #5, a re-seeded league sends #6 to face #1 instead of #2 — "
            "boosting the #1 seed's championship odds by ~1–2 percentage points."
        ),
    },
    {
        "key": "start_sit_audit",
        "title": "Matchup & Start/Sit Audit",
        "short": "Compares your actual Sleeper starters against Razzle's optimal lineup for this week.",
        "category": "league",
        "plain": (
            "Checks who you actually have slotted into your Sleeper starting lineup this week, compares "
            "it against your highest-projected healthy bench options, and calculates your live matchup win "
            "probability and League Median beat probability."
        ),
        "why": (
            "Leaving an injured starter in your lineup or benching a +4 PPG flex upgrade quietly costs "
            "playoff seeds. The Start/Sit Audit catches bench points and medical alerts before kickoff."
        ),
        "formula": (
            "Points_Left_On_Bench = max(0, Optimal_Lineup_μ − Actual_Starters_μ); "
            "Win_Prob = Φ((My_Proj − Opp_Proj) / √(My_σ² + Opp_σ²))"
        ),
        "changes": (
            "Your live Sleeper starting lineup submission, opponent's active lineup, live mid-week banked "
            "points, injury designations, and your active thesis PPG projections."
        ),
        "example": (
            "If starter Blake Corum (8.2 PPG) sits in FLEX while healthy bench RB Travis Etienne projects "
            "11.7 PPG, the audit immediately flags a +3.5 PPG swap and updates your weekly win odds."
        ),
    },
    # ------------------------------------------------------------------
    # Category 4: Player Film & Usage
    # ------------------------------------------------------------------
    {
        "key": "leverage_score",
        "title": "Empirical Leverage Score",
        "short": "12–98 measure of how central a player is to their NFL offense and your lineup.",
        "category": "usage",
        "plain": (
            "Combines how heavily a player is fed touches/targets, what share of their NFL team's total "
            "skill scoring runs through them, and where their fantasy output ranks at their position."
        ),
        "why": (
            "High-Leverage (75+) alpha hubs survive game-script swings and quarterback hiccups far better "
            "than touchdown-dependent secondary pieces."
        ),
        "formula": (
            "Leverage = clamp(round(0.42 × Volume_Pct + 0.28 × min(100, Team_Share × 320) "
            "+ 0.30 × Production_Pct), 12, 98)"
        ),
        "changes": (
            "Positional volume percentile (carries/targets per game), share of team PPR scoring, "
            "and positional PPG production percentile."
        ),
        "example": (
            "A workhorse RB accounting for 28% of his team's skill scoring with P95 volume and P94 production "
            "posts a ~93 High Leverage score."
        ),
    },
    {
        "key": "ros_availability",
        "title": "ROS Availability & Medical Intel",
        "short": "Expected share of remaining 2026 games (Weeks 14–17) a player will suit up for.",
        "category": "usage",
        "plain": (
            "Converts Sleeper injury designations, IR timelines, and verified medical notes into the exact "
            "number of remaining playoff-stretch games (out of 4) a player is expected to play."
        ),
        "why": (
            "A star on Season-Ending IR is worth 0 in Redraft (drop him for a playoff stash) yet remains "
            "a discounted long-term cornerstone in Dynasty. Availability separates those two worlds cleanly."
        ),
        "formula": (
            "ROS_Avail = Expected_ROS_Games / Total_ROS_Games (0.0 to 1.0); "
            "Year0_Games = (4.0 × ROS_Avail) in Redraft, or (Durability_Games × 0.35 × ROS_Avail) in Dynasty."
        ),
        "changes": (
            "Live Sleeper injury status (Out/IR/Doubtful/Questionable), estimated return week, "
            "and any verified beat-writer intel or manual status override."
        ),
        "example": (
            "A player ruled out for Weeks 14–15 and returning Week 16 holds 2.0/4.0 expected games "
            "(50% ROS Availability), halving Year-0 cash flow while keeping 2027+ Dynasty years intact."
        ),
    },
    {
        "key": "age_curve",
        "title": "Positional Aging Curve",
        "short": "Empirical NFL peak age and post-peak decline slope by position.",
        "category": "usage",
        "plain": (
            "Positions age on totally different clocks: running backs peak near 24 and drop off fastest, "
            "wide receivers peak near 26, tight ends near 27, and quarterbacks stay elite past 28."
        ),
        "why": (
            "Dynasty value is driven by remaining prime years. Aging curves automatically tell you when "
            "a 27-year-old RB is priced for his last peak year while a 24-year-old WR still has a 5-year runway."
        ),
        "formula": (
            "Pre-peak (age ≤ peak): gentle rise capped at 1.06; "
            "Post-peak (diff = age − peak > 0): max(0.16, e^(−post_decay × diff^1.65)). "
            "Baseline peaks/decays: QB (28, 0.012), RB (24.5, 0.048), WR (27, 0.020), TE (27, 0.022)."
        ),
        "changes": (
            "Player's current age, position, and (for RBs) your RB Shelf-Life gut lever."
        ),
        "example": (
            "From age 24 to 28, a baseline RB curve drops ~44%, whereas a WR from 24 to 28 stays within ~94% "
            "of peak output."
        ),
    },
    {
        "key": "consistency_floor",
        "title": "Consistency & Weekly Floor",
        "short": "How reliably a player hits near their weekly average without disappearing.",
        "category": "usage",
        "plain": (
            "Compares a player's weekly volatility against their average PPG so you can spot rock-solid "
            "floor contributors versus feast-or-famine gambles. Ranked 1–99 against players at the same position."
        ),
        "why": (
            "In League Median formats and weekly H2H battles where you already hold a projection edge, "
            "high-consistency starters protect your lead and lock in top-half finishes."
        ),
        "formula": (
            "Consistency_Raw = max(0, 1 − Weekly_SD / max(4, Projected_PPG + 2)); "
            "displayed as a 1–99 positional percentile rank."
        ),
        "changes": (
            "Player's projected PPG and weekly scoring standard deviation (σ) across 2025–2026 game logs."
        ),
        "example": (
            "A WR averaging 17.5 PPG with a tight 4.8 weekly σ posts a 0.75 raw consistency score (P90+ floor), "
            "while a 15.0 PPG deep threat with 9.5 σ sits near 0.44 (boom/bust profile)."
        ),
    },
]

GLOSSARY_TERMS: dict[str, dict[str, str]] = {t["key"]: dict(t) for t in _RAW_TERMS}
_CAT_LOOKUP: dict[str, dict[str, str]] = {c["id"]: c for c in GLOSSARY_CATEGORIES}


def get_glossary_term(key: str) -> dict[str, str] | None:
    """Return a copy of the glossary term dict for `key`, or None if unknown."""
    term = GLOSSARY_TERMS.get((key or "").strip().lower())
    return dict(term) if term else None


def glossary_payload() -> dict[str, Any]:
    """JSON-serializable payload for GET /api/glossary.json."""
    return {
        "categories": [dict(c) for c in GLOSSARY_CATEGORIES],
        "terms": {k: dict(v) for k, v in GLOSSARY_TERMS.items()},
        "order": [t["key"] for t in _RAW_TERMS],
    }


def glossary_tip(key: str, label: str = "") -> str:
    """Return a compact inline `?` glossary popover trigger (optionally paired with `label`)."""
    clean_key = (key or "").strip().lower()
    term = GLOSSARY_TERMS.get(clean_key)
    title = term["title"] if term else clean_key.replace("_", " ").title()
    ek = html.escape(clean_key, quote=True)
    et = html.escape(title, quote=True)
    btn = (
        f'<button type="button" class="gl-tip-btn" data-glossary="{ek}" '
        f'aria-label="Explain {et}" title="What is {et}?">?</button>'
    )
    if label:
        el = html.escape(str(label), quote=True)
        return f'<span class="gl-tip-wrap">{el}{btn}</span>'
    return btn


def render_glossary_page(escape: Callable[[Any], str] | None = None) -> str:
    """Render the lean, searchable /glossary page with category filter chips and collapsible formulas."""
    esc = escape or (lambda v: html.escape(str(v), quote=True))

    cat_counts: dict[str, int] = {}
    for term in _RAW_TERMS:
        cid = term["category"]
        cat_counts[cid] = cat_counts.get(cid, 0) + 1

    chips_parts = [
        f'<button type="button" class="gl-cat-chip on" data-gl-cat="all" aria-pressed="true">'
        f'All ({len(_RAW_TERMS)})</button>'
    ]
    for cat in GLOSSARY_CATEGORIES:
        cid = cat["id"]
        chips_parts.append(
            f'<button type="button" class="gl-cat-chip" data-gl-cat="{esc(cid)}" aria-pressed="false">'
            f'{esc(cat["title"])} ({cat_counts.get(cid, 0)})</button>'
        )

    cards_parts: list[str] = []
    for term in _RAW_TERMS:
        cat_meta = _CAT_LOOKUP.get(term["category"], {"title": term["category"].title()})
        search_blob = " ".join(
            [
                term["key"],
                term["title"],
                term["short"],
                term["plain"],
                term["why"],
                term["changes"],
                cat_meta["title"],
            ]
        ).lower()
        cards_parts.append(
            f'<article class="gl-card" id="{esc(term["key"])}" data-gl-card '
            f'data-gl-category="{esc(term["category"])}" data-gl-searchtext="{esc(search_blob)}">'
            f'  <div class="gl-card-top">'
            f'    <span class="gl-card-cat">{esc(cat_meta["title"])}</span>'
            f'    <h2 class="gl-card-title">{esc(term["title"])}</h2>'
            f'    <p class="gl-card-short">{esc(term["short"])}</p>'
            f'  </div>'
            f'  <p class="gl-card-plain">{esc(term["plain"])}</p>'
            f'  <div class="gl-card-meta">'
            f'    <p><strong>Why it matters:</strong> {esc(term["why"])}</p>'
            f'  </div>'
            f'  <details class="math-disclosure">'
            f'    <summary>Show exact formula <span class="math-summary-meta">Formula · Levers · Example</span></summary>'
            f'    <div class="math-body">'
            f'      <div class="math-formula-bar"><code>{esc(term["formula"])}</code></div>'
            f'      <div class="gl-card-meta">'
            f'        <p><strong>What changes this number:</strong> {esc(term["changes"])}</p>'
            f'        <p><strong>Example:</strong> {esc(term["example"])}</p>'
            f'      </div>'
            f'    </div>'
            f'  </details>'
            f'</article>'
        )

    return f"""
<section class="gl-page" data-glossary-page>
  <header class="gl-hero">
    <p class="kicker">Razzle Field Guide · Open Math</p>
    <h1>Every Number, Explained Plainly</h1>
    <p class="gl-sub">Zero black boxes. Plain English up front for quick decisions, exact buildable formulas one click underneath for league obsessives.</p>
  </header>

  <div class="gl-controls">
    <div class="gl-search-bar">
      <input type="search" id="gl-search-input" class="gl-search-input" data-gl-search
             placeholder="Search any metric, lever, or rule (e.g. DCF, Median, Konami, PAR)…"
             aria-label="Search glossary terms" autocomplete="off">
      <span class="gl-count" data-gl-count>{len(_RAW_TERMS)} concepts</span>
    </div>
    <div class="gl-cat-chips" role="group" aria-label="Filter by category">
      {''.join(chips_parts)}
    </div>
  </div>

  <div class="gl-grid" data-gl-grid>
    {''.join(cards_parts)}
  </div>
  <p class="gl-empty" data-gl-empty hidden>No matching terms. Clear the search box or switch back to All categories.</p>
</section>
"""
