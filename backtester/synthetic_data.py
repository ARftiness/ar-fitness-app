"""
Synthetic BTC/USDT 1-minute candle generator for testing in environments
where Binance API is not reachable. Generates realistic-looking random walk
data with configurable volatility.

Usage: import generate_synthetic_candles and use as drop-in replacement for fetch_klines.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone

from config import BACKTEST_DAYS


def generate_synthetic_candles(
    days: int = BACKTEST_DAYS,
    start_price: float = 95000.0,
    volatility: float = 0.0002,  # per-minute volatility (~0.02%)
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic 1-minute BTC/USDT candles using geometric Brownian motion.
    Returns DataFrame with same schema as fetch_klines output.
    """
    rng = np.random.default_rng(seed)

    total_minutes = days * 24 * 60
    start_time = datetime.now(timezone.utc) - timedelta(days=days)
    # Floor to nearest minute
    start_time = start_time.replace(second=0, microsecond=0)

    # Generate log returns
    returns = rng.normal(0, volatility, total_minutes)
    # Add slight mean-reversion to keep price realistic
    prices = [start_price]
    for r in returns:
        new_price = prices[-1] * np.exp(r)
        prices.append(new_price)
    prices = np.array(prices[:-1])  # trim to match total_minutes

    # Build OHLC from price series
    records = []
    for i in range(total_minutes):
        open_time = start_time + timedelta(minutes=i)
        close_time = open_time + timedelta(minutes=1) - timedelta(milliseconds=1)

        base = prices[i]
        # Generate intra-candle movement
        intra_vol = volatility * 0.5
        high_offset = abs(rng.normal(0, intra_vol))
        low_offset = abs(rng.normal(0, intra_vol))
        close_offset = rng.normal(0, intra_vol)

        open_p = base
        high_p = base + base * high_offset
        low_p = base - base * low_offset
        close_p = base + base * close_offset

        # Ensure OHLC consistency
        high_p = max(high_p, open_p, close_p)
        low_p = min(low_p, open_p, close_p)

        records.append({
            "open_time": open_time,
            "open": round(open_p, 2),
            "high": round(high_p, 2),
            "low": round(low_p, 2),
            "close": round(close_p, 2),
            "volume": round(rng.exponential(50), 2),
            "close_time": close_time,
        })

    df = pd.DataFrame(records)
    df["open_time"] = pd.to_datetime(df["open_time"], utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], utc=True)

    print(f"Generated {len(df):,} synthetic 1-minute candles ({days} days)")
    print(f"  Price range: ${df['low'].min():,.0f} - ${df['high'].max():,.0f}")

    return df


if __name__ == "__main__":
    df = generate_synthetic_candles(days=2)
    print(df.head(10))
    print(f"\nShape: {df.shape}")
