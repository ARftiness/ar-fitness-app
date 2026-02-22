"""
Signal generation for Polymarket 5-minute BTC up/down markets.

Window reconstruction:
  - 288 windows per day, aligned to UTC: 00:00, 00:05, 00:10, ...
  - Each window: open price = first 1m candle open, close price = last 1m candle close

Signal logic (naive v1):
  - At T-10 seconds before window close, determine BTC direction
  - Approximation with 1m data: use the close of the 4th candle (T=4:00) as the
    "T-10 second" proxy. The 5th candle close IS the window close, so the 4th
    candle close represents the latest observable price ~50-60s before resolution.
  - Signal = UP if price_at_signal > window_open, else DOWN

Resolution:
  - Window resolves UP if close > open, DOWN if close < open
  - Flat (close == open) treated as LOSS for the signal side (conservative)
"""

import pandas as pd
import numpy as np

from config import WINDOW_MINUTES


def build_windows(candles_1m: pd.DataFrame) -> pd.DataFrame:
    """
    Given 1-minute OHLC candles, reconstruct 5-minute Polymarket windows.

    Returns DataFrame with columns:
        window_start, window_open, window_close, signal_price,
        actual_direction, predicted_direction, correct
    """
    df = candles_1m.copy()

    # Floor open_time to nearest WINDOW_MINUTES boundary to assign window groups
    df["window_start"] = df["open_time"].dt.floor(f"{WINDOW_MINUTES}min")

    # Group by window
    windows = []
    for window_start, group in df.groupby("window_start"):
        group = group.sort_values("open_time")

        # Need exactly WINDOW_MINUTES candles for a complete window
        if len(group) < WINDOW_MINUTES:
            continue

        window_open = group.iloc[0]["open"]
        window_close = group.iloc[WINDOW_MINUTES - 1]["close"]

        # Signal price: close of the (WINDOW_MINUTES - 1)th candle (0-indexed: index 3)
        # This is the 4th candle close ≈ T-60s before window close
        # Best proxy for "T-10 seconds" with 1-minute granularity
        signal_price = group.iloc[WINDOW_MINUTES - 2]["close"]

        # Actual resolution
        if window_close > window_open:
            actual_direction = "UP"
        elif window_close < window_open:
            actual_direction = "DOWN"
        else:
            actual_direction = "FLAT"

        # Naive signal: price at signal time vs window open
        if signal_price > window_open:
            predicted_direction = "UP"
        elif signal_price < window_open:
            predicted_direction = "DOWN"
        else:
            predicted_direction = "UP"  # tie-break: default UP (arbitrary)

        # Correct if predicted matches actual (FLAT always loses)
        correct = (predicted_direction == actual_direction) and (actual_direction != "FLAT")

        windows.append({
            "window_start": window_start,
            "window_open": window_open,
            "window_close": window_close,
            "signal_price": signal_price,
            "actual_direction": actual_direction,
            "predicted_direction": predicted_direction,
            "correct": correct,
        })

    result = pd.DataFrame(windows)
    print(f"Built {len(result):,} complete 5-minute windows")
    return result


# PHASE 2 HOOK: Signal enhancements to iterate on:
# - Use tick-level data from Binance WebSocket for true T-10s signal
# - Add momentum signal: slope of last N ticks
# - Add volume signal: buy vs sell volume imbalance in last 10 seconds
# - Add orderbook signal: bid/ask imbalance from depth snapshots
# - Ensemble multiple signals with weighted vote
