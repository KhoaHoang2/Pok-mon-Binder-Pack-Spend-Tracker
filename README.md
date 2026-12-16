# Pokémon Card Portfolio Tracker

Live Web App: <https://khoahoang2.github.io/Pokemon-Card-Portfolio-Tracker/>

A 100% real-data US Pokemon TCG collection valuation, lifetime profit-and-loss tracker, and exit optimizer powered by **TCGplayer pricing via TCGCSV** (updated once daily). Compare what you actually keep from **TCGplayer**, **eBay**, and **Instant Vendor Cashout** after real 2026 fees and shipping—while protecting yourself from buyout **Supply Squeezes** and tracking **Packs & Boxes Bought**.

## Project Structure

```text
.
├── data/
│   ├── .last_tcgcsv_sync          # Stores TCGCSV's last-updated.txt timestamp
│   ├── price_history.csv          # Local daily price history for multi-day trends
│   └── us_card_catalog.csv        # Live US/English single card catalog & market-gap signals
├── scripts/
│   ├── 1_fetch_data.py            # Fetches TCGCSV bulk US pricing & low-vs-market signals
│   └── 2_build_dashboard.py       # Generates the interactive HTML dashboard
├── output/
│   └── collection_dashboard.html  # Self-contained offline-ready visual dashboard
├── requirements.txt               # requests, pandas
└── README.md                      # Plain-English setup & usage guide
```

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Fetch live US card prices from TCGCSV:**
   ```bash
   # Respects TCGCSV's daily sync (skips re-download if last-updated.txt is unchanged)
   python scripts/1_fetch_data.py

   # Force a fresh download & rebuild right now
   python scripts/1_fetch_data.py --force
   ```
   - Pulls all US/English Pokemon sets (`categoryId = 3`) from `https://tcgcsv.com/tcgplayer/3/groups` with clean set names (series prefixes like `SV08:`, `SWSH07:`, `SM -` removed).
   - Fetches `products` and `prices` JSON per set (2 requests per set), excludes sealed items (`Booster Box`, `ETB`, `Tin`, etc.), and classifies `low_vs_market_pct` and `market_status` (`Supply Squeeze`, `Under-Market Lead`, `Fairly Priced`) alongside `demand_level` and daily price history.

3. **Build & open the visual dashboard:**
   ```bash
   python scripts/2_build_dashboard.py
   ```
   - Generates `output/collection_dashboard.html` and opens it in your default web browser.
   - Your binder, packs & boxes bought log, and sold history stay saved locally in your browser (`localStorage`), with **Sample**, **Save & Export**, **Import**, **Undo**, and **Reset** built into the toolbar.

## Key Features & 2026 US Exit Rules

- **Honest Lifetime P&L (Zero Double-Counting):** Log both single-card purchases and **Packs & Boxes Bought**. Pack pulls are locked at `$0` direct card cost so pack spend is counted only once. Marking cards as **Sold** banks realized cash into your Lifetime P&L.
- **Supply Squeeze Protection (`Smart Market`):** Flags cards whose cheapest Buy Now listing (`tcg_low_usd`) sits `15%+` above lagging Market Price (`tcg_market_usd`), models realistic online sale pricing near Buy Now, and warns against cashing out with vendors at stale Market Price.
- **2026 Exit Channels:**
  - **Domestic Shipping Estimate:** `$1.25` (plain white envelope) under `$20`, or `$4.50` (tracked bubble mailer) for `$20+`
  - **TCGplayer (US Standard Level 1–4):** `10.75%` commission (capped at `$75` per card) + `2.5%` + `$0.30` transaction fee + domestic shipping
  - **eBay (US Trading Cards):** `13.25%` up to `$7,500` (`2.35%` above `$7,500`) + `$0.30` (`<= $10`) / `$0.40` (`> $10`) per-order fee + domestic shipping
  - **Instant Vendor Cashout:** `70%` / `75%` / `80%` (default) / `85%` presets or custom `%` input on condition-adjusted Market Price, `$0` fees, `$0` shipping
