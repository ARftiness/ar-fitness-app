"""
PnL simulation for Polymarket maker strategy.

Trade mechanics:
  - Post maker order at MAKER_PRICE (e.g. $0.92) on the predicted side
  - Win: receive $1.00 per share, profit = (1.00 - MAKER_PRICE) per share
  - Loss: receive $0.00 per share, loss = MAKER_PRICE per share
  - Plus flat rebate estimate per share
  - Minus fee: C × 0.25 × (p × (1-p))² per share

Assumes 100% fill rate (optimistic - Phase 2 will model partial fills).
"""

import pandas as pd
import numpy as np

from config import (
    MAKER_PRICE,
    WIN_PROFIT,
    LOSS_AMOUNT,
    REBATE_PER_SHARE,
    SHARES_PER_TRADE,
    FEE_PER_SHARE,
)


def simulate_pnl(windows: pd.DataFrame) -> pd.DataFrame:
    """
    Given a DataFrame of windows with 'correct' column, compute per-trade PnL.

    Adds columns: pnl_per_share, fee, rebate, net_pnl_per_share, trade_pnl, cumulative_pnl
    """
    df = windows.copy()

    # Per-share PnL before fees/rebates
    df["pnl_per_share"] = np.where(df["correct"], WIN_PROFIT, -LOSS_AMOUNT)

    # Fee and rebate per share
    df["fee_per_share"] = FEE_PER_SHARE
    df["rebate_per_share"] = REBATE_PER_SHARE

    # Net per-share PnL = raw pnl - fee + rebate
    df["net_pnl_per_share"] = df["pnl_per_share"] - df["fee_per_share"] + df["rebate_per_share"]

    # Trade-level PnL
    df["trade_pnl"] = df["net_pnl_per_share"] * SHARES_PER_TRADE

    # Cumulative PnL
    df["cumulative_pnl"] = df["trade_pnl"].cumsum()

    return df


def compute_stats(df: pd.DataFrame) -> dict:
    """
    Compute summary statistics for the backtest.
    Returns dict with hit_rate, ev_per_trade, total_pnl, sharpe, max_drawdown.
    """
    total_trades = len(df)
    wins = df["correct"].sum()
    hit_rate = wins / total_trades if total_trades > 0 else 0

    ev_per_trade = df["trade_pnl"].mean()
    total_pnl = df["trade_pnl"].sum()

    # Sharpe ratio (annualized)
    # 288 trades per day × 365 days
    trades_per_year = 288 * 365
    if df["trade_pnl"].std() > 0:
        sharpe = (df["trade_pnl"].mean() / df["trade_pnl"].std()) * np.sqrt(trades_per_year)
    else:
        sharpe = 0.0

    # Max drawdown from cumulative PnL
    cumulative = df["cumulative_pnl"]
    running_max = cumulative.cummax()
    drawdown = cumulative - running_max
    max_drawdown = drawdown.min()

    # Additional useful stats
    avg_win = df.loc[df["correct"], "trade_pnl"].mean() if wins > 0 else 0
    avg_loss = df.loc[~df["correct"], "trade_pnl"].mean() if (total_trades - wins) > 0 else 0

    # Breakeven hit rate: loss / (win + loss) per share
    breakeven_rate = LOSS_AMOUNT / (WIN_PROFIT + LOSS_AMOUNT)

    return {
        "total_trades": total_trades,
        "wins": int(wins),
        "losses": total_trades - int(wins),
        "hit_rate": hit_rate,
        "breakeven_rate": breakeven_rate,
        "edge_over_breakeven": hit_rate - breakeven_rate,
        "ev_per_trade": ev_per_trade,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "total_pnl": total_pnl,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
        "maker_price": MAKER_PRICE,
        "shares_per_trade": SHARES_PER_TRADE,
        "fee_per_share": FEE_PER_SHARE,
        "rebate_per_share": REBATE_PER_SHARE,
    }


# PHASE 2 HOOK: PnL enhancements:
# - Model partial fills based on order queue position and time-to-fill
# - Include actual feeRateBps from Polymarket API instead of estimate
# - Track realized vs unrealized PnL for multi-leg positions
# - Add slippage model for taker exits on wrong-side positions
