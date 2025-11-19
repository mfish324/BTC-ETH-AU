"""
EXAMPLE CONFIGURATION FILE
Copy this file to config.py and customize for your needs.
"""

import os
from typing import List, Dict

# ============================================================================
# API CONFIGURATION
# ============================================================================

# Polygon.io API Key
# Get your free API key at https://polygon.io
POLYGON_API_KEY = 'YOUR_POLYGON_API_KEY_HERE'

# API rate limits (requests per minute)
# Free tier: 5 requests/minute
# Starter tier: 100 requests/minute
# Developer tier: 500 requests/minute
POLYGON_RATE_LIMIT = 5

# ============================================================================
# ASSET CONFIGURATION
# ============================================================================

# Gold: Use GLD (ETF) or GC (futures)
GOLD_TICKER = 'GLD'
GOLD_TYPE = 'stock'

# Crypto tickers (Polygon.io format)
BTC_TICKER = 'X:BTCUSD'
ETH_TICKER = 'X:ETHUSD'

# Altcoin basket - Customize this list!
# Popular altcoins to track:
ALTCOIN_TICKERS = [
    'X:ADAUSD',    # Cardano
    'X:SOLUSD',    # Solana
    'X:DOGEUSD',   # Dogecoin
    'X:MATICUSD',  # Polygon
    'X:DOTUSD',    # Polkadot
    'X:AVAXUSD',   # Avalanche
    'X:LINKUSD',   # Chainlink
    'X:UNIUSD',    # Uniswap
    'X:LTCUSD',    # Litecoin
    'X:TRXUSD',    # Tron
]

# Equal weighting by default
ALTCOIN_WEIGHTS = None

# Custom weighting example (must sum to 1.0):
# ALTCOIN_WEIGHTS = [0.15, 0.15, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.05, 0.05]

# ============================================================================
# TIMEFRAME CONFIGURATION
# ============================================================================

# Timeframes to monitor (in minutes, or 'D' for daily)
TIMEFRAMES = {
    '1min': 1,      # High frequency (requires more API calls)
    '5min': 5,      # Good for day trading
    '15min': 15,    # Swing trading (RECOMMENDED)
    '1hour': 60,    # Position trading
    'daily': 'D'    # Long-term trends
}

# Primary timeframe for signal generation
PRIMARY_TIMEFRAME = '15min'

# Minimum number of timeframes that must align for a signal
MIN_TIMEFRAME_ALIGNMENT = 3

# ============================================================================
# TECHNICAL INDICATOR PARAMETERS
# ============================================================================

# Moving Averages
MA_FAST = 20     # Fast MA period
MA_MEDIUM = 50   # Medium MA period
MA_SLOW = 200    # Slow MA period

# RSI Parameters
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70  # Signal overbought above this
RSI_OVERSOLD = 30    # Signal oversold below this

# MACD Parameters
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9

# Bollinger Bands
BB_PERIOD = 20
BB_STD = 2

# Volume Analysis
VOLUME_MA_PERIOD = 20
VOLUME_SURGE_THRESHOLD = 1.5  # 1.5x average volume

# Support/Resistance
SR_LOOKBACK_PERIODS = 50
SR_TOLERANCE = 0.02  # 2% tolerance

# ============================================================================
# STRATEGY PARAMETERS
# ============================================================================

# Correlation analysis
CORRELATION_PERIOD = 30
CORRELATION_THRESHOLD = 0.7

# Divergence detection
DIVERGENCE_MIN_PERCENTAGE = 5  # Minimum 5% divergence to signal

# Trend detection
TREND_MIN_PERIODS = 5

# ============================================================================
# SIGNAL GENERATION
# ============================================================================

# Signal confidence thresholds (0-100)
MIN_SIGNAL_CONFIDENCE = 60       # Don't generate signals below this
HIGH_CONFIDENCE_THRESHOLD = 80   # Alert on signals above this

SIGNAL_TYPES = ['BUY', 'SELL', 'HOLD', 'STRONG_BUY', 'STRONG_SELL']

# ============================================================================
# RISK MANAGEMENT
# ============================================================================

# Position sizing (as fraction of portfolio)
MAX_POSITION_SIZE = 0.2      # Never more than 20% in one position
DEFAULT_POSITION_SIZE = 0.1  # Default to 10% positions

# Stop loss and take profit (as fraction of entry price)
DEFAULT_STOP_LOSS = 0.05     # 5% stop loss
DEFAULT_TAKE_PROFIT = 0.15   # 15% take profit

# Portfolio risk limits
MAX_PORTFOLIO_RISK = 0.3  # Max 30% of portfolio at risk

# ============================================================================
# AUTOMATION & MONITORING
# ============================================================================

# Update frequency (seconds)
# 60 = 1 minute, 300 = 5 minutes, 900 = 15 minutes
UPDATE_INTERVAL = 300

# Historical data lookback (days)
DATA_LOOKBACK_DAYS = 90

# ============================================================================
# BACKTESTING PARAMETERS
# ============================================================================

# Backtest date range
BACKTEST_START_DATE = '2024-01-01'
BACKTEST_END_DATE = '2024-12-31'

# Initial capital for backtesting
INITIAL_CAPITAL = 100000

# Transaction costs
COMMISSION_RATE = 0.001  # 0.1% per trade
SLIPPAGE = 0.0005       # 0.05% slippage

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================

DATABASE_PATH = 'data/trading_data.db'

# ============================================================================
# LOGGING & ALERTING
# ============================================================================

# Log directories and files
LOG_DIR = 'logs'
SIGNAL_LOG_FILE = f'{LOG_DIR}/signals.log'
TRADE_LOG_FILE = f'{LOG_DIR}/trades.log'
ERROR_LOG_FILE = f'{LOG_DIR}/errors.log'

# Console output settings
ENABLE_COLOR_OUTPUT = True
VERBOSE_LOGGING = True

# Email alerts (optional)
ENABLE_EMAIL_ALERTS = False
EMAIL_ADDRESS = 'your_email@gmail.com'
EMAIL_PASSWORD = 'your_app_password'
SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587

# Only alert on high confidence signals
ALERT_ON_HIGH_CONFIDENCE_ONLY = True

# ============================================================================
# PAPER TRADING
# ============================================================================

# Set to False to enable live trading (USE WITH CAUTION!)
PAPER_TRADING_ENABLED = True

# Initial balance for paper trading
PAPER_TRADING_INITIAL_BALANCE = 100000

# ============================================================================
# HELPER FUNCTIONS (DO NOT MODIFY)
# ============================================================================

def get_altcoin_weights() -> Dict[str, float]:
    """Get normalized altcoin weights."""
    if ALTCOIN_WEIGHTS is None:
        weight = 1.0 / len(ALTCOIN_TICKERS)
        return {ticker: weight for ticker in ALTCOIN_TICKERS}
    else:
        return {ticker: weight for ticker, weight in zip(ALTCOIN_TICKERS, ALTCOIN_WEIGHTS)}

def validate_config():
    """Validate configuration parameters."""
    errors = []

    if POLYGON_API_KEY == 'YOUR_POLYGON_API_KEY_HERE':
        errors.append("POLYGON_API_KEY not set")

    if ALTCOIN_WEIGHTS is not None:
        if len(ALTCOIN_WEIGHTS) != len(ALTCOIN_TICKERS):
            errors.append("ALTCOIN_WEIGHTS length must match ALTCOIN_TICKERS length")
        if abs(sum(ALTCOIN_WEIGHTS) - 1.0) > 0.01:
            errors.append("ALTCOIN_WEIGHTS must sum to 1.0")

    if MIN_SIGNAL_CONFIDENCE < 0 or MIN_SIGNAL_CONFIDENCE > 100:
        errors.append("MIN_SIGNAL_CONFIDENCE must be between 0 and 100")

    if errors:
        raise ValueError(f"Configuration errors: {', '.join(errors)}")

    return True

if __name__ == '__main__':
    try:
        validate_config()
        print("✓ Configuration validated successfully!")
    except ValueError as e:
        print(f"✗ Configuration validation failed: {e}")
