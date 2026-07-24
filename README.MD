# TickPulse — BTCUSD Market Microstructure Analytics

A Power BI analytics project that transforms raw, tick-level BTCUSD trade data from Delta Exchange into a multi-page dashboard covering price trends, order flow, volume profile, time-based volatility patterns, and block trade activity.

Unlike most portfolio dashboards built on pre-cleaned Kaggle datasets, this project starts from **~52 million raw exchange trade records** and builds the entire aggregation pipeline from scratch using Python and DuckDB before any visualization happens in Power BI.

---

## Dataset

- **Source:** Delta Exchange public trade tape (BTCUSD)
- **Period:** January 2026 – June 2026 (6 monthly CSV files)
- **Volume:** ~52,049,845 individual trade records
- **Raw columns:** `product_symbol`, `price`, `size`, `timestamp`, `buyer_role` (maker/taker)

This is raw market data — not a personal trading history — so the project focuses on **market microstructure analysis** (price action, order flow, liquidity, volatility patterns) rather than trade performance or P&L.

---

## Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| Data processing | Python + DuckDB | Ingest and aggregate ~52M rows without loading them fully into memory |
| Data handling | pandas | Lightweight post-processing and CSV export |
| Visualization | Power BI Desktop | Multi-page interactive report with native visuals and DAX measures |

**Why DuckDB over plain pandas:** the raw monthly files range from ~350–570MB each. Loading them directly with pandas would require several GB of RAM and slow group-by operations. DuckDB queries the CSVs directly off disk using SQL and only materializes the small, aggregated result — making the pipeline fast and memory-efficient even at 52M+ rows.

---

## Pipeline Overview

`scripts/build_ohlc.py` reads all monthly files via a DuckDB glob pattern and produces eight clean, pre-aggregated output tables:

| Output file | Contents |
|---|---|
| `ohlc_1min.csv` / `5min` / `1hour` / `1day` | Open, High, Low, Close, Volume, Trade Count, VWAP per time bucket |
| `maker_taker_hourly.csv` | Trade volume split by maker/taker role, per hour |
| `volume_profile.csv` | Total volume and trade count traded at each price level |
| `large_trades.csv` | Trades in the top 1% by size (block trades), threshold auto-computed via 99th percentile |
| `time_patterns.csv` | Volume and price volatility broken down by hour-of-day and day-of-week |

Raw and generated CSVs are excluded from this repo (see `.gitignore`) due to file size — run the script locally to regenerate them from your own data.

### Running the pipeline
```bash
pip install -r requirements.txt
python scripts/build_ohlc.py
```

---

## Dashboard Pages

**Page 1 — Price & Trend**
Daily/hourly OHLC trend lines, volume bars, and KPI cards for price change %, VWAP, and total volume.

![Price & Trend](screenshots/page1_price_trend.png)

**Page 2 — Order Flow (Maker vs Taker)**
Stacked volume by maker/taker role over time, share breakdown, and taker aggression trend — a proxy for buy/sell pressure.

![Order Flow](screenshots/page2_order_flow.png)

**Page 3 — Volume Profile**
Volume-by-price-level histogram with an auto-calculated **Point of Control (POC)** — the price level with the highest traded volume, a real market-microstructure concept used to identify key support/resistance zones.

![Volume Profile](screenshots/page3_volume_profile.png)

**Page 4 — Time-Based Patterns**
Volatility and trade activity by hour-of-day and day-of-week, visualized as a heatmap-style matrix — useful given BTC trades 24/7 across Asian, London, and NY sessions.

![Time-Based Patterns](screenshots/page4_time_patterns.png)

**Page 5 — Large / Block Trades**
Table and scatter view of the largest trades (top 1% by size), broken down by maker/taker role and frequency over time.

![Large Trades](screenshots/page5_large_trades.png)

---

## Key DAX Measures

```dax
Price Change % = 
VAR FirstClose = CALCULATE(FIRSTNONBLANK(ohlc_1day[close], 1), FIRSTDATE(ohlc_1day[bucket]))
VAR LastClose = CALCULATE(LASTNONBLANK(ohlc_1day[close], 1), LASTDATE(ohlc_1day[bucket]))
RETURN DIVIDE(LastClose - FirstClose, FirstClose)

True VWAP = 
DIVIDE(
    SUMX(ohlc_1day, ohlc_1day[close] * ohlc_1day[volume]),
    SUM(ohlc_1day[volume])
)

Taker Volume % = 
DIVIDE(
    CALCULATE(SUM(maker_taker_hourly[volume]), maker_taker_hourly[buyer_role] = "taker"),
    SUM(maker_taker_hourly[volume])
)

POC Price = 
CALCULATE(
    MAX(volume_profile[price_level]),
    TOPN(1, volume_profile, volume_profile[total_volume], DESC)
)
```

---

## Project Structure

```
tickpulse-btc-microstructure/
├── data/                  # Raw monthly CSVs (gitignored — see Dataset section)
├── output/                # Pipeline output CSVs (gitignored, regenerate via script)
├── scripts/
│   └── build_ohlc.py      # DuckDB aggregation pipeline
├── report/
│   └── TickPulse.pbix     # Power BI report
├── screenshots/           # Dashboard page exports
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Skills Demonstrated

- Processing large-scale (52M+ row) raw data without full in-memory loading, using DuckDB
- Designing an ETL pipeline that separates heavy aggregation (Python/SQL) from visualization (Power BI)
- Applying real market microstructure concepts — VWAP, volume profile, Point of Control, maker/taker order flow — grounded in hands-on trading domain knowledge
- Writing DAX measures for calculations that can't be expressed through simple aggregation (period-over-period % change, weighted averages, TOPN lookups)
- Structuring a reproducible project (requirements.txt, .gitignore, documented pipeline) rather than a one-off notebook

---

## Author

Built by Yogesh as part of a Data Analytics portfolio, applying prior algorithmic/discretionary trading experience (SMC/ICT methodology) to raw exchange data analysis.
