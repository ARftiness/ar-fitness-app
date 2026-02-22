"""
Fetch historical BTC/USDT 1-minute OHLC data from Binance REST API.
Handles pagination to pull full backtest period (default 90 days).
No API key needed for public klines endpoint.
"""

import time
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone

from config import (
    BINANCE_KLINES_URL,
    BINANCE_MAX_LIMIT,
    SYMBOL,
    KLINE_INTERVAL,
    BACKTEST_DAYS,
)


def fetch_klines(
    symbol: str = SYMBOL,
    interval: str = KLINE_INTERVAL,
    days: int = BACKTEST_DAYS,
) -> pd.DataFrame:
    """
    Pull `days` worth of 1-minute candles from Binance, paginating as needed.
    Returns DataFrame with columns:
        open_time, open, high, low, close, volume, close_time
    All timestamps are UTC.
    """
    end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    start_ms = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)

    all_candles = []
    cursor_ms = start_ms
    total_expected = days * 24 * 60  # approx 1-min candles

    print(f"Fetching {days} days of {interval} {symbol} candles from Binance...")
    print(f"  Start: {datetime.fromtimestamp(start_ms / 1000, tz=timezone.utc)}")
    print(f"  End:   {datetime.fromtimestamp(end_ms / 1000, tz=timezone.utc)}")

    request_count = 0
    while cursor_ms < end_ms:
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": cursor_ms,
            "endTime": end_ms,
            "limit": BINANCE_MAX_LIMIT,
        }

        # Retry with backoff on network errors
        for attempt in range(5):
            try:
                resp = requests.get(BINANCE_KLINES_URL, params=params, timeout=30)
                resp.raise_for_status()
                break
            except requests.RequestException as e:
                if attempt == 4:
                    raise RuntimeError(f"Binance API failed after 5 attempts: {e}")
                wait = 2 ** (attempt + 1)
                print(f"  Request failed ({e}), retrying in {wait}s...")
                time.sleep(wait)

        data = resp.json()
        if not data:
            break

        all_candles.extend(data)
        request_count += 1

        # Move cursor past last candle's close time
        last_close_time = data[-1][6]
        cursor_ms = last_close_time + 1

        if request_count % 10 == 0:
            pct = len(all_candles) / total_expected * 100
            print(f"  Fetched {len(all_candles):,} candles ({pct:.0f}%)...")

        # Be polite to the API - avoid rate limits
        time.sleep(0.2)

    print(f"  Done. Total candles fetched: {len(all_candles):,} ({request_count} requests)")

    # Parse into DataFrame
    df = pd.DataFrame(all_candles, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "num_trades",
        "taker_buy_base", "taker_buy_quote", "ignore",
    ])

    # Keep only what we need, cast types
    df = df[["open_time", "open", "high", "low", "close", "volume", "close_time"]].copy()
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)

    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)

    # Drop duplicates (pagination overlap)
    df = df.drop_duplicates(subset="open_time").sort_values("open_time").reset_index(drop=True)

    return df


# PHASE 2 HOOK: Replace this module with live Binance WebSocket feed.
# - Subscribe to btcusdt@kline_1m via wss://stream.binance.com:9443/ws
# - Feed each closed candle into the same DataFrame / signal pipeline
# - For sub-minute resolution: subscribe to btcusdt@trade for tick-level data

if __name__ == "__main__":
    df = fetch_klines(days=1)
    print(df.head(10))
    print(f"\nShape: {df.shape}")
