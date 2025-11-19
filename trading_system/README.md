# Automated Multi-Asset Trading Strategy System

A sophisticated Python-based automated trading system that monitors and analyzes trends across four asset components: **Gold (GLD ETF)**, **Bitcoin**, **Ethereum**, and a **basket of altcoins**. The system uses advanced technical analysis, multi-timeframe correlation detection, and divergence opportunities to generate high-confidence trading signals.

## 🎯 Features

### Multi-Component Analysis
- **Gold (GLD ETF)**: Safe-haven asset tracking
- **Bitcoin (BTC)**: Leading crypto indicator
- **Ethereum (ETH)**: Smart contract platform leader
- **Altcoin Basket**: Weighted index of top 10 altcoins

### Advanced Technical Analysis
- **Trend Detection**: Uptrends, downtrends, and consolidation patterns
- **Moving Averages**: 20/50/200 SMA and EMA with crossover detection
- **Momentum Indicators**: RSI, MACD with divergence detection
- **Volatility Analysis**: Bollinger Bands and ATR
- **Support/Resistance**: Dynamic level identification
- **Volume Analysis**: Volume profile and surge detection

### Strategy Features
- **Multi-timeframe Alignment**: 1-min, 5-min, 15-min, 1-hour, and daily analysis
- **Cross-component Correlation**: Detect relationships between assets
- **Divergence Opportunities**: Identify when assets move in opposite directions
- **Risk-on/Risk-off Detection**: Monitor Gold vs Crypto correlation shifts
- **Confidence Scoring**: Signals include 0-100% confidence scores

### Automation & Backtesting
- **Real-time Monitoring**: Configurable update intervals (default: 5 minutes)
- **Historical Backtesting**: Test strategies on past data
- **Performance Metrics**: Win rate, Sharpe ratio, max drawdown, profit factor
- **Paper Trading**: Test strategies without risking real capital
- **Position Management**: Automated stop-loss and take-profit levels

### Alerting & Logging
- **Color-coded Console Output**: Visual signal identification
- **Comprehensive Logging**: All signals, trades, and errors logged
- **Email/SMS Alerts**: Optional high-confidence signal notifications
- **Portfolio Tracking**: Real-time P&L and position monitoring

## 📋 Requirements

- Python 3.8+
- Polygon.io API key ([Get one here](https://polygon.io))
- Required packages (see [requirements.txt](requirements.txt))

## 🚀 Quick Start

### 1. Installation

```bash
# Clone or download the repository
cd trading_system

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Set your Polygon.io API key:

**Option A: Environment Variable (Recommended)**
```bash
# Windows
set POLYGON_API_KEY=your_api_key_here

# Linux/Mac
export POLYGON_API_KEY=your_api_key_here
```

**Option B: Direct in config.py**
Edit [config.py](config.py) and replace `YOUR_API_KEY_HERE` with your actual API key:
```python
POLYGON_API_KEY = 'your_api_key_here'
```

### 3. Run the System

**Real-time Monitoring (Paper Trading)**
```bash
python main.py
```

**Single Analysis Cycle**
```bash
python main.py --once
```

**Backtesting**
```bash
python backtester.py
```

## 📁 Project Structure

```
trading_system/
├── config.py           # Configuration and parameters
├── data_fetcher.py     # Polygon.io API integration
├── indicators.py       # Technical analysis calculations
├── strategy.py         # Trading logic and signal generation
├── backtester.py       # Historical testing framework
├── main.py            # Main execution loop
├── requirements.txt    # Python dependencies
├── README.md          # This file
├── data/              # SQLite database storage
│   └── trading_data.db
├── logs/              # Log files
│   ├── signals.log
│   ├── trades.log
│   └── errors.log
└── backtest_results/  # Backtest output files
```

## ⚙️ Configuration Guide

Edit [config.py](config.py) to customize the system behavior:

### Asset Configuration
```python
# Gold configuration
GOLD_TICKER = 'GLD'  # or 'GC' for futures

# Altcoin basket
ALTCOIN_TICKERS = [
    'X:ADAUSD', 'X:SOLUSD', 'X:DOGEUSD',
    'X:MATICUSD', 'X:DOTUSD', 'X:AVAXUSD',
    # Add or remove altcoins as needed
]
```

### Timeframes
```python
TIMEFRAMES = {
    '1min': 1,
    '5min': 5,
    '15min': 15,
    '1hour': 60,
    'daily': 'D'
}

PRIMARY_TIMEFRAME = '15min'  # Primary timeframe for signals
```

### Technical Indicators
```python
# Moving averages
MA_FAST = 20
MA_MEDIUM = 50
MA_SLOW = 200

# RSI
RSI_PERIOD = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30

# MACD
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
```

### Risk Management
```python
# Position sizing
MAX_POSITION_SIZE = 0.2   # Max 20% per position
DEFAULT_POSITION_SIZE = 0.1  # Default 10%

# Stop loss and take profit
DEFAULT_STOP_LOSS = 0.05      # 5% stop loss
DEFAULT_TAKE_PROFIT = 0.15    # 15% take profit
```

### Automation
```python
UPDATE_INTERVAL = 300  # Check every 5 minutes
DATA_LOOKBACK_DAYS = 90  # Historical data to analyze
```

## 📊 Strategy Logic

### Signal Generation

The system generates signals based on a **weighted scoring system** (0-100 points):

1. **Trend Analysis (20 points)**: Uptrend/downtrend detection
2. **MA Crossovers (25 points)**: Fast/slow EMA crossovers
3. **RSI (15 points)**: Overbought/oversold conditions
4. **MACD (15 points)**: Bullish/bearish MACD signals
5. **Volume (10 points)**: Volume surge confirmation
6. **Bollinger Bands (10 points)**: Price position relative to bands
7. **Divergence (15 points)**: Price/indicator divergences
8. **Support/Resistance (10 points)**: Proximity to key levels

### Signal Types

- **STRONG_BUY**: Net score > 50 (High bullish confidence)
- **BUY**: Net score 20-50 (Moderate bullish confidence)
- **HOLD**: Net score -20 to 20 (Neutral)
- **SELL**: Net score -50 to -20 (Moderate bearish confidence)
- **STRONG_SELL**: Net score < -50 (High bearish confidence)

### Multi-Timeframe Alignment

Signals require confirmation from at least **3 timeframes** (configurable) to ensure reliability.

### Cross-Component Analysis

- **BTC vs ETH Divergence**: Identifies when one outperforms the other by >5%
- **Gold vs Crypto Correlation**: Detects risk-on (crypto up, gold down) or risk-off (crypto down, gold up) scenarios
- **Altcoin Basket Performance**: Tracks broader market sentiment

## 📈 Backtesting

Run historical performance analysis:

```bash
python backtester.py
```

### Backtest Configuration

Edit [config.py](config.py):

```python
BACKTEST_START_DATE = '2024-01-01'
BACKTEST_END_DATE = '2024-12-31'
INITIAL_CAPITAL = 100000

# Transaction costs
COMMISSION_RATE = 0.001  # 0.1% per trade
SLIPPAGE = 0.0005  # 0.05% slippage
```

### Performance Metrics

The backtester calculates:

- **Total Return**: Overall portfolio performance
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profit / Gross loss
- **Sharpe Ratio**: Risk-adjusted returns
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Average Win/Loss**: Mean profit and loss per trade

### Sample Output

```
==================================================================
BACKTEST RESULTS SUMMARY
==================================================================
Initial Capital:    $100,000.00
Final Equity:       $125,430.00
Total P&L:          $25,430.00
Total Return:       25.43%

Total Trades:       87
Winning Trades:     52
Losing Trades:      35
Win Rate:           59.77%

Average Win:        $1,234.50
Average Loss:       -$567.80
Profit Factor:      2.17

Max Drawdown:       -12.34%
Sharpe Ratio:       1.85
Total Commission:   $432.10
==================================================================
```

## 🎨 Console Output

The system provides color-coded console output for easy signal identification:

- 🟢 **Green**: BUY signals
- 🔴 **Red**: SELL signals
- 🟡 **Yellow**: HOLD signals
- 🔵 **Cyan**: System information
- 🟣 **Magenta**: Market overview

### Sample Output

```
================================================================================
  AUTOMATED TRADING SYSTEM - Multi-Asset Strategy Monitor
  Components: Gold | Bitcoin | Ethereum | Altcoin Basket
================================================================================

MARKET OVERVIEW:
--------------------------------------------------------------------------------
GOLD            | Price: $    180.25 | Trend: uptrend       | RSI:  58.3
BITCOIN         | Price: $ 68,432.10 | Trend: consolidation | RSI:  52.7
ETHEREUM        | Price: $  3,845.67 | Trend: uptrend       | RSI:  61.2
ALTCOIN_BASKET  | Price: $      2.45 | Trend: uptrend       | RSI:  65.8
--------------------------------------------------------------------------------

--------------------------------------------------------------------------------
SIGNALS GENERATED: 3
--------------------------------------------------------------------------------
▲▲ [14:23:15] BITCOIN         | STRONG_BUY   | Confidence:  85.3% | Price: $ 68,432.10
▲  [14:23:15] ETHEREUM        | BUY          | Confidence:  72.1% | Price: $  3,845.67
◆  [14:23:15] GOLD            | HOLD         | Confidence:  55.0% | Price: $    180.25

Key Reasons:

BITCOIN (STRONG_BUY):
  • Bullish MA crossover
  • RSI oversold (32.4)
  • Volume surge confirms bullish move (2.34x)

PORTFOLIO STATUS:
----------------------------------------
Equity:        $105,234.50
Cash:          $45,123.20
Total P&L:     $5,234.50 (+5.23%)
Open Positions: 2
Closed Trades:  15
Win Rate:       60.0%
----------------------------------------
```

## 🔧 Advanced Usage

### Testing Individual Components

Each module can be tested independently:

```bash
# Test data fetcher
python data_fetcher.py

# Test technical indicators
python indicators.py

# Test strategy
python strategy.py
```

### Custom Indicators

Add custom indicators in [indicators.py](indicators.py):

```python
@staticmethod
def calculate_custom_indicator(data: pd.Series) -> pd.Series:
    """Your custom indicator logic here."""
    return result
```

### Database Access

Access historical data directly:

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('data/trading_data.db')
df = pd.read_sql_query("SELECT * FROM price_data WHERE ticker = 'X:BTCUSD'", conn)
```

## 🚨 Risk Disclaimer

**IMPORTANT**: This software is provided for educational and research purposes only.

- **Not Financial Advice**: This system does not provide financial, investment, or trading advice
- **Use at Your Own Risk**: Trading cryptocurrencies and other assets involves substantial risk of loss
- **Past Performance**: Historical backtest results do not guarantee future performance
- **Paper Trading First**: Always test strategies in paper trading mode before risking real capital
- **No Warranty**: The software is provided "as is" without warranty of any kind

## 📝 Logging

All system activities are logged:

- **signals.log**: All trading signals with timestamps
- **trades.log**: Trade entries and exits
- **errors.log**: System errors and exceptions

## 🔍 Troubleshooting

### API Rate Limits

If you hit Polygon.io rate limits:

1. Adjust `POLYGON_RATE_LIMIT` in [config.py](config.py)
2. Increase `UPDATE_INTERVAL` for less frequent checks
3. Upgrade your Polygon.io subscription for higher limits

### Database Issues

Reset the database:

```bash
# Delete existing database
rm data/trading_data.db

# System will create a new one on next run
python main.py --once
```

### No Signals Generated

- Ensure you have sufficient historical data (check `DATA_LOOKBACK_DAYS`)
- Lower `MIN_SIGNAL_CONFIDENCE` threshold
- Reduce `MIN_TIMEFRAME_ALIGNMENT` requirement

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- Additional technical indicators
- Machine learning integration
- Web dashboard interface
- Mobile app alerts
- Advanced order types
- More asset classes

## 📄 License

MIT License - See LICENSE file for details

## 📧 Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review configuration in [config.py](config.py)
3. Test individual modules for specific issues

## 🎓 Strategy Explanation

### Why These Four Components?

1. **Gold (GLD)**: Traditional safe-haven asset, moves inversely to risk assets during market stress
2. **Bitcoin**: Leading cryptocurrency, highest liquidity, market sentiment indicator
3. **Ethereum**: Second-largest crypto, represents smart contract/DeFi sector
4. **Altcoin Basket**: Broader crypto market sentiment, often lags or leads BTC/ETH

### Key Strategy Insights

- **Divergence Trading**: When BTC rallies but ETH/alts lag, it may signal buying opportunity in laggards
- **Risk Rotation**: Gold strengthening + crypto weakening = flight to safety (risk-off)
- **Correlation Shifts**: Normal positive correlation breaks can signal market regime changes
- **Multi-timeframe Confirmation**: Reduces false signals, ensures trends are established

### Best Practices

1. **Start with Paper Trading**: Test the system for at least 1 month
2. **Monitor Performance**: Review backtests regularly
3. **Adjust Parameters**: Fine-tune based on market conditions
4. **Diversify**: Don't rely on a single strategy
5. **Risk Management**: Never risk more than you can afford to lose

## 📚 Resources

- [Polygon.io API Documentation](https://polygon.io/docs)
- [Technical Analysis Tutorial](https://www.investopedia.com/technical-analysis-4689657)
- [Python for Finance](https://www.oreilly.com/library/view/python-for-finance/9781492024323/)

---

**Version**: 1.0.0
**Last Updated**: November 2024
**Python**: 3.8+
