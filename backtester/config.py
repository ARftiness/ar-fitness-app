# === BACKTEST CONFIG ===
MAKER_PRICE = 0.92          # price we post maker order at
WIN_PROFIT = 1.00 - MAKER_PRICE   # $0.08/share
LOSS_AMOUNT = MAKER_PRICE         # $0.92/share
REBATE_PER_SHARE = 0.002          # estimated daily rebate, conservative
SHARES_PER_TRADE = 100            # position size in shares
BACKTEST_DAYS = 90
SIGNAL_LOOKBACK_SECONDS = 50      # how far back from T-10 we look
WINDOW_MINUTES = 5

# Binance data config
SYMBOL = "BTCUSDT"
KLINE_INTERVAL = "1m"
BINANCE_KLINES_URL = "https://api.binance.com/api/v3/klines"
BINANCE_MAX_LIMIT = 1000          # max candles per request

# Fee formula: C × 0.25 × (p × (1-p))² where p = maker price
# At p=0.92: fee ≈ 0.25 × (0.92 × 0.08)² ≈ 0.0013 per share
FEE_CONSTANT = 0.25
FEE_PER_SHARE = FEE_CONSTANT * (MAKER_PRICE * (1 - MAKER_PRICE)) ** 2

# Output paths
TRADES_CSV_PATH = "backtest_trades.csv"
EQUITY_CURVE_PATH = "equity_curve.png"
