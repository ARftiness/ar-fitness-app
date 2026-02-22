#!/usr/bin/env python3
"""
Polymarket 5-Minute BTC Up/Down Market Backtester
==================================================
Phase 1: Validate signal edge before deploying live maker bot.

Usage:
    python run_backtest.py

Outputs:
    - backtest_trades.csv   : per-trade log
    - equity_curve.png      : equity curve, drawdown, rolling hit rate
    - Console summary stats

All config variables are in config.py - nothing is hardcoded here.
"""

# === BACKTEST CONFIG ===
# (see config.py for all tunable parameters)
# MAKER_PRICE = 0.92          # price we post maker order at
# WIN_PROFIT = 1.00 - MAKER_PRICE   # $0.08/share
# LOSS_AMOUNT = MAKER_PRICE         # $0.92/share
# REBATE_PER_SHARE = 0.002          # estimated daily rebate, conservative
# SHARES_PER_TRADE = 100            # position size in shares
# BACKTEST_DAYS = 90
# SIGNAL_LOOKBACK_SECONDS = 50      # how far back from T-10 we look
# WINDOW_MINUTES = 5

import sys
import os

# Ensure we can import sibling modules when run directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import BACKTEST_DAYS
from data_fetcher import fetch_klines
from synthetic_data import generate_synthetic_candles
from signal_gen import build_windows
from pnl import simulate_pnl, compute_stats
from output import save_trades_csv, print_summary, plot_equity_curve


def main():
    use_synthetic = "--synthetic" in sys.argv

    print("=" * 60)
    print("  POLYMARKET 5-MIN BTC BACKTESTER — Phase 1")
    print("=" * 60)
    print()

    # Step 1: Fetch historical data
    if use_synthetic:
        print("  [Using synthetic data for testing]")
        candles = generate_synthetic_candles(days=BACKTEST_DAYS)
    else:
        try:
            candles = fetch_klines(days=BACKTEST_DAYS)
        except RuntimeError as e:
            print(f"  WARNING: Binance API unreachable ({e})")
            print("  Falling back to synthetic data. Use --synthetic to skip retries.\n")
            candles = generate_synthetic_candles(days=BACKTEST_DAYS)
    print(f"  Date range: {candles['open_time'].iloc[0]} to {candles['open_time'].iloc[-1]}")
    print()

    # Step 2: Reconstruct 5-minute windows and generate signals
    windows = build_windows(candles)
    if windows.empty:
        print("ERROR: No complete windows found. Check data.")
        sys.exit(1)

    # Step 3: Simulate PnL
    trades = simulate_pnl(windows)

    # Step 4: Compute stats
    stats = compute_stats(trades)

    # Step 5: Output
    save_trades_csv(trades)
    print_summary(stats)
    plot_equity_curve(trades, stats)

    print("Backtest complete.\n")

    # PHASE 2 HOOK: Live trading pipeline would plug in here:
    # -------------------------------------------------------
    # 1. Replace fetch_klines() with live Binance WebSocket feed
    #    - wss://stream.binance.com:9443/ws/btcusdt@kline_1m
    #    - For tick-level: btcusdt@trade stream
    #
    # 2. Replace build_windows() with real-time window tracker
    #    - Track current 5-min window state
    #    - Fire signal at T-10 seconds before close
    #
    # 3. Add order placement via py-clob-client:
    #    from py_clob_client.client import ClobClient
    #    client = ClobClient(host, key=api_key, chain_id=137)
    #    order = client.create_and_post_order(OrderArgs(
    #        token_id=<condition_token>,
    #        price=MAKER_PRICE,
    #        size=SHARES_PER_TRADE,
    #        side=BUY,
    #        fee_rate_bps=<from API>,
    #    ))
    #
    # 4. Add cancel/replace loop:
    #    - If order not filled within 2s, cancel and re-evaluate
    #    - Target <100ms order-to-ack latency
    #    - Track queue position for fill probability model
    #
    # 5. Include feeRateBps in order signing:
    #    - Fetch from Polymarket API: GET /fee-rate?maker=true
    #    - Pass to create_and_post_order for correct signature


if __name__ == "__main__":
    main()
