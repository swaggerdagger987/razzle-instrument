# Razzle

**An open valuation instrument for obsessive fantasy managers.**

Tagline: **quantify your gut.**

Razzle treats every player like an equity and every roster like a portfolio—built around a transparent **four-pillar CBV Valuation Football Field** (Income DCF, Comparable Players, Precedent Transactions, and Cost Approach), live Sleeper portfolio modeling, screenshot-ready Comparison Lab charts, and a six-specialist film-room War Room.

## What's Inside

- **Four-Pillar Valuation Engine** (`razzle/valuation.py`, `razzle/market.py`, `razzle/scoring.py`, `razzle/engine/`):
  - **Income Approach (DCF):** Multi-year expected PAR projected along positional aging curves, Bayesian volume/efficiency/game-script adjustments, custom open factor weights (`0%–200%`), plain-language team `σ` sliders, player aura nudges, and user-adjustable discount rate & horizon.
  - **Market Approach — Comparable Players:** Positional trading comps matched on statistical/age/usage/draft profile.
  - **Market Approach — Precedent Transactions:** Live keyless FantasyCalc completed-trade market prices + real completed in-league Sleeper trades.
  - **Cost Approach:** NFL draft capital franchise investment + fantasy replacement acquisition cost.
- **Open Instruments (No Login Required):**
  - `/screener/` — NFL (2015–2026) & College (2015–2026) historical accounting ledger merged live with your active thesis (`/api/valuations.json`).
  - `/player?gsis=...` — Equity-style Player Tear Sheet with 4-bar **Valuation Football Field**, one-click PNG export, player aura slider, DCF cash-flow schedule, weekly actuals + forecast `±1σ` chart, career financials, peer comps, and film-room desk notes.
  - `/lab` — Comparison Lab with 6-axis **Head-to-Head Spider Chart** (e.g., Gibbs vs. Bijan), 4-pillar comparison table, and interactive **Scatter Plot Workbench** (Market vs. DCF mispricing map, QB efficiency vs. volume, etc.) with one-click PNG export.
  - `/trade` — Multi-asset **Trade & Valuation Sandbox** supporting players + future dynasty draft picks across all 4 pillars plus league-wide Monte Carlo championship odds deltas.
- **Sleeper Portfolio Desk & 6-Staff War Room:**
  - `/home` — Compiled Sleeper scoring (Dynasty SF/TEP or Redraft 1QB), real-league Monte Carlo championship & playoff odds, clickable Roster Flags, 12-team Portfolio & Manager Pressure Map, Mispriced Targets, and In-League Precedent Trades.
  - `/war-room` — Six specialists on the floor (**Razzle** 🐯, **Octo** 🐙, **Hawkeye** 🎯, **Dr. Dolphin** 🐬, **Bones** 🦴, **Atlas** 📚) grounded in live league & Football Field data (works out of the box with zero API keys; optionally upgrades prose when `RAZZLE_MODEL_KEY` is set).

## Run Locally

Requires Python 3.10+ (zero third-party Python dependencies):

```bash
python3.12 app.py
```

Then open http://127.0.0.1:8080 (or jump straight to `/screener/`, `/lab`, or `/trade`).

## Tests

```bash
python3.12 -m unittest discover -s tests -v
```
