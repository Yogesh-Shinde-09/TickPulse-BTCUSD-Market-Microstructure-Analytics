"""
BTC Tick Data -> Power BI pipeline
Reads all monthly BTCUSD_YYYY-MM.csv files from data/, aggregates with DuckDB,
and writes clean summary tables to output/ for Power BI to load.

Run from the project root:
    python scripts/build_ohlc.py
"""

import duckdb
import os

DATA_GLOB = "data/BTCUSD_*.csv"
OUTPUT_DIR = "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)
con = duckdb.connect()

# Base view over all monthly files at once (reads lazily, doesn't load into RAM)
con.execute(f"""
    CREATE OR REPLACE VIEW trades AS
    SELECT
        price::DOUBLE AS price,
        size::DOUBLE AS size,
        timestamp::TIMESTAMP AS ts,
        buyer_role
    FROM read_csv('{DATA_GLOB}', AUTO_DETECT=TRUE, union_by_name=TRUE)
""")

row_count = con.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
print(f"Total trades loaded across all files: {row_count:,}")

# ---------- 1. OHLCV at multiple granularities ----------
for label, interval in [("1min", "1 minute"), ("5min", "5 minute"),
                         ("1hour", "1 hour"), ("1day", "1 day")]:
    df = con.execute(f"""
        SELECT
            time_bucket(INTERVAL '{interval}', ts) AS bucket,
            FIRST(price ORDER BY ts) AS open,
            MAX(price) AS high,
            MIN(price) AS low,
            LAST(price ORDER BY ts) AS close,
            SUM(size) AS volume,
            COUNT(*) AS trade_count,
            SUM(price * size) / SUM(size) AS vwap
        FROM trades
        GROUP BY bucket
        ORDER BY bucket
    """).df()
    df.to_csv(f"{OUTPUT_DIR}/ohlc_{label}.csv", index=False)
    print(f"ohlc_{label}.csv -> {len(df):,} rows")

# ---------- 2. Maker vs Taker split (hourly) ----------
maker_taker = con.execute("""
    SELECT
        time_bucket(INTERVAL '1 hour', ts) AS bucket,
        buyer_role,
        SUM(size) AS volume,
        COUNT(*) AS trade_count
    FROM trades
    GROUP BY bucket, buyer_role
    ORDER BY bucket
""").df()
maker_taker.to_csv(f"{OUTPUT_DIR}/maker_taker_hourly.csv", index=False)
print(f"maker_taker_hourly.csv -> {len(maker_taker):,} rows")

# ---------- 3. Volume profile (price level histogram) ----------
volume_profile = con.execute("""
    SELECT
        ROUND(price, 0) AS price_level,
        SUM(size) AS total_volume,
        COUNT(*) AS trade_count
    FROM trades
    GROUP BY price_level
    ORDER BY total_volume DESC
""").df()
volume_profile.to_csv(f"{OUTPUT_DIR}/volume_profile.csv", index=False)
print(f"volume_profile.csv -> {len(volume_profile):,} rows")

# ---------- 4. Large / block trades (top 1% by size) ----------
threshold = con.execute("""
    SELECT PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY size) FROM trades
""").fetchone()[0]
print(f"99th percentile trade size (block trade threshold): {threshold:.2f}")

large_trades = con.execute(f"""
    SELECT ts, price, size, buyer_role
    FROM trades
    WHERE size >= {threshold}
    ORDER BY ts
""").df()
large_trades.to_csv(f"{OUTPUT_DIR}/large_trades.csv", index=False)
print(f"large_trades.csv -> {len(large_trades):,} rows")

# ---------- 5. Time-of-day / day-of-week patterns ----------
time_patterns = con.execute("""
    SELECT
        EXTRACT(hour FROM ts) AS hour_of_day,
        DAYNAME(ts) AS day_of_week,
        SUM(size) AS volume,
        COUNT(*) AS trade_count,
        STDDEV(price) AS price_volatility
    FROM trades
    GROUP BY hour_of_day, day_of_week
    ORDER BY hour_of_day
""").df()
time_patterns.to_csv(f"{OUTPUT_DIR}/time_patterns.csv", index=False)
print(f"time_patterns.csv -> {len(time_patterns):,} rows")

print("\nAll output files written to:", OUTPUT_DIR)
print("Load these into Power BI (Get Data -> Text/CSV) instead of the raw files.")
