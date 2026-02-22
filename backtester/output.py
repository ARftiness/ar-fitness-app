"""
Output module: CSV export, summary stats printer, equity curve chart.
"""

import pandas as pd
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for headless environments
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from config import TRADES_CSV_PATH, EQUITY_CURVE_PATH


def save_trades_csv(df: pd.DataFrame, path: str = TRADES_CSV_PATH) -> None:
    """Save per-trade results to CSV."""
    export_cols = [
        "window_start",
        "predicted_direction",
        "actual_direction",
        "correct",
        "window_open",
        "window_close",
        "signal_price",
        "pnl_per_share",
        "fee_per_share",
        "rebate_per_share",
        "net_pnl_per_share",
        "trade_pnl",
        "cumulative_pnl",
    ]
    df[export_cols].to_csv(path, index=False)
    print(f"Trades CSV saved to: {path}")


def print_summary(stats: dict) -> None:
    """Print formatted summary stats to console."""
    print("\n" + "=" * 60)
    print("  POLYMARKET 5-MIN BTC BACKTESTER — RESULTS")
    print("=" * 60)

    print(f"\n  Config:")
    print(f"    Maker price:        ${stats['maker_price']:.2f}")
    print(f"    Shares per trade:   {stats['shares_per_trade']}")
    print(f"    Fee per share:      ${stats['fee_per_share']:.6f}")
    print(f"    Rebate per share:   ${stats['rebate_per_share']:.4f}")

    print(f"\n  Trade Counts:")
    print(f"    Total trades:       {stats['total_trades']:,}")
    print(f"    Wins:               {stats['wins']:,}")
    print(f"    Losses:             {stats['losses']:,}")

    print(f"\n  Hit Rate:")
    print(f"    Hit rate:           {stats['hit_rate']:.2%}")
    print(f"    Breakeven rate:     {stats['breakeven_rate']:.2%}")
    print(f"    Edge over BE:       {stats['edge_over_breakeven']:+.2%}")

    print(f"\n  PnL:")
    print(f"    EV per trade:       ${stats['ev_per_trade']:.4f}")
    print(f"    Avg win:            ${stats['avg_win']:.2f}")
    print(f"    Avg loss:           ${stats['avg_loss']:.2f}")
    print(f"    Total PnL:          ${stats['total_pnl']:,.2f}")

    print(f"\n  Risk:")
    print(f"    Sharpe (ann.):      {stats['sharpe']:.2f}")
    print(f"    Max drawdown:       ${stats['max_drawdown']:,.2f}")

    print("\n" + "=" * 60)

    # Quick verdict
    if stats["edge_over_breakeven"] > 0:
        print("  VERDICT: Positive edge detected. Proceed to signal refinement.")
    elif stats["edge_over_breakeven"] > -0.02:
        print("  VERDICT: Near breakeven. Signal improvement needed before live.")
    else:
        print("  VERDICT: Negative edge. Do NOT go live with naive signal.")
    print("=" * 60 + "\n")


def plot_equity_curve(df: pd.DataFrame, stats: dict, path: str = EQUITY_CURVE_PATH) -> None:
    """Generate and save equity curve chart."""
    fig, axes = plt.subplots(3, 1, figsize=(14, 10), gridspec_kw={"height_ratios": [3, 1, 1]})
    fig.suptitle(
        f"Polymarket 5-Min BTC Backtester | "
        f"Hit Rate: {stats['hit_rate']:.1%} | "
        f"Sharpe: {stats['sharpe']:.2f} | "
        f"Total PnL: ${stats['total_pnl']:,.0f}",
        fontsize=13,
        fontweight="bold",
    )

    timestamps = pd.to_datetime(df["window_start"])

    # --- Equity curve ---
    ax1 = axes[0]
    ax1.plot(timestamps, df["cumulative_pnl"], linewidth=0.8, color="#2196F3")
    ax1.fill_between(
        timestamps,
        df["cumulative_pnl"],
        alpha=0.15,
        color="#2196F3",
    )
    ax1.axhline(y=0, color="gray", linestyle="--", linewidth=0.5)
    ax1.set_ylabel("Cumulative PnL ($)")
    ax1.set_title("Equity Curve")
    ax1.grid(True, alpha=0.3)

    # --- Drawdown ---
    ax2 = axes[1]
    running_max = df["cumulative_pnl"].cummax()
    drawdown = df["cumulative_pnl"] - running_max
    ax2.fill_between(timestamps, drawdown, alpha=0.4, color="#F44336")
    ax2.set_ylabel("Drawdown ($)")
    ax2.set_title("Drawdown")
    ax2.grid(True, alpha=0.3)

    # --- Rolling hit rate (last 288 trades = ~1 day) ---
    ax3 = axes[2]
    rolling_window = min(288, len(df) // 4)
    if rolling_window > 0:
        rolling_hr = df["correct"].rolling(rolling_window).mean()
        ax3.plot(timestamps, rolling_hr, linewidth=0.8, color="#4CAF50")
        ax3.axhline(
            y=stats["breakeven_rate"],
            color="red",
            linestyle="--",
            linewidth=1,
            label=f"Breakeven ({stats['breakeven_rate']:.0%})",
        )
        ax3.legend(fontsize=8)
    ax3.set_ylabel("Hit Rate")
    ax3.set_title(f"Rolling Hit Rate ({rolling_window}-trade window)")
    ax3.set_ylim(0.5, 1.0)
    ax3.grid(True, alpha=0.3)

    for ax in axes:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
        ax.tick_params(axis="x", rotation=30)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Equity curve saved to: {path}")
