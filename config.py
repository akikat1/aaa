"""
Configuration for Binance Futures Trading Bot
Copy this file to config.py and fill in your API keys
"""

# ============== API KEYS ==============
# Get these from: https://www.binance.com/en/futures
# For testnet: https://testnet.binancefuture.com

# YOUR API KEY (replace with your actual key)
API_KEY = 'YOUR_API_KEY_HERE'

# YOUR SECRET KEY (replace with your actual key)
SECRET_KEY = 'YOUR_SECRET_KEY_HERE'

# ============== TRADING PARAMETERS ==============
SYMBOL = 'TRX/USDT:USDT'  # Trading pair (TRX futures)
LEVERAGE = 3  # Leverage (3-5x recommended for start)
POSITION_SIZE = 10  # Position size in USDT

# ============== MODE ==============
TEST_MODE = True  # True = testnet, False = live trading

# ============== RISK MANAGEMENT ==============
STOP_LOSS_PERCENT = 2.0  # Stop loss % from entry price
TAKE_PROFIT_PERCENT = 4.0  # Take profit % from entry price
TRAILING_STOP_PERCENT = 1.5  # Trailing stop %

# Maximum slippage tolerance (in %)
MAX_SLIPPAGE = 0.5

# ============== TIMEFRAMES ==============
TIMEFRAME = '15m'  # Main timeframe for analysis
CHECK_INTERVAL = 60  # Seconds between checks

# ============== INDICATORS PARAMETERS ==============
RSI_PERIOD = 14
RSI_OVERSOLD = 35
RSI_OVERBOUGHT = 65

MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

BB_PERIOD = 20
BB_STD = 2

EMA_FAST = 9
EMA_MID = 21
EMA_SLOW = 50

STOCH_PERIOD = 14
STOCH_K = 3
STOCH_D = 3
STOCH_OVERSOLD = 20
STOCH_OVERBOUGHT = 80

ATR_PERIOD = 14

# ============== LOGGING ==============
LOG_FILE = 'trading_bot.log'
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR
