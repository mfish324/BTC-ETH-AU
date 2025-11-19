# Quick Start Guide

Get your trading system up and running in 5 minutes!

## Step 1: Get Your Polygon.io API Key

1. Go to [https://polygon.io](https://polygon.io)
2. Sign up for a free account
3. Navigate to your dashboard to get your API key
4. Copy your API key (you'll need it in Step 3)

**Free tier limits**: 5 API calls per minute (sufficient for testing)

## Step 2: Install Dependencies

Open your terminal/command prompt in the `trading_system` directory and run:

```bash
pip install -r requirements.txt
```

This will install all required Python packages:
- pandas (data manipulation)
- numpy (numerical computing)
- requests (API calls)
- scipy (technical analysis)
- colorama (colored console output)

## Step 3: Set Your API Key

**Option A: Environment Variable (Recommended)**

Windows:
```cmd
set POLYGON_API_KEY=your_actual_api_key_here
```

Mac/Linux:
```bash
export POLYGON_API_KEY=your_actual_api_key_here
```

**Option B: Edit config.py**

Open `config.py` and replace:
```python
POLYGON_API_KEY = 'YOUR_API_KEY_HERE'
```

with:
```python
POLYGON_API_KEY = 'your_actual_api_key_here'
```

## Step 4: Run Your First Analysis

Run a single analysis cycle to test everything works:

```bash
python main.py --once
```

You should see:
- Market overview with current prices
- Technical indicators (RSI, MACD, trend)
- Generated trading signals
- Signal confidence scores

**Expected output:**
```
================================================================================
  AUTOMATED TRADING SYSTEM - Multi-Asset Strategy Monitor
  Components: Gold | Bitcoin | Ethereum | Altcoin Basket
================================================================================

Fetching latest market data...
Calculating altcoin basket...

MARKET OVERVIEW:
--------------------------------------------------------------------------------
GOLD            | Price: $    180.25 | Trend: uptrend       | RSI:  58.3
BITCOIN         | Price: $ 68,432.10 | Trend: consolidation | RSI:  52.7
...
```

## Step 5: Start Real-Time Monitoring

Start the system in continuous monitoring mode (paper trading):

```bash
python main.py
```

The system will:
- Fetch market data every 5 minutes (configurable)
- Analyze all four components
- Generate trading signals
- Log everything to `logs/` directory
- Track paper trading performance

**To stop**: Press `Ctrl+C`

## Step 6: Run a Backtest

Test the strategy on historical data:

```bash
python backtester.py
```

This will:
- Fetch 3 months of historical data
- Simulate trades based on your strategy
- Calculate performance metrics
- Save results to `backtest_results/`

**Sample output:**
```
==================================================================
BACKTEST RESULTS SUMMARY
==================================================================
Initial Capital:    $100,000.00
Final Equity:       $125,430.00
Total Return:       25.43%
Win Rate:           59.77%
Sharpe Ratio:       1.85
==================================================================
```

## Common Issues & Solutions

### Issue: "API key not set"
**Solution**: Make sure you set your Polygon.io API key (Step 3)

### Issue: "Rate limit exceeded"
**Solution**:
- Wait 1 minute and try again
- Reduce API calls by increasing `UPDATE_INTERVAL` in config.py
- Upgrade to a paid Polygon.io plan

### Issue: "No data returned"
**Solution**:
- Check your internet connection
- Verify your API key is valid
- Ensure the tickers in config.py are correct

### Issue: "ModuleNotFoundError"
**Solution**: Make sure you installed dependencies:
```bash
pip install -r requirements.txt
```

### Issue: "No signals generated"
**Solution**:
- Lower `MIN_SIGNAL_CONFIDENCE` in config.py (try 50 instead of 60)
- Reduce `MIN_TIMEFRAME_ALIGNMENT` (try 2 instead of 3)
- Ensure you have enough historical data

## Next Steps

### 1. Customize Your Configuration

Edit `config.py` to adjust:

```python
# Update interval (check every 15 minutes instead of 5)
UPDATE_INTERVAL = 900

# Primary timeframe
PRIMARY_TIMEFRAME = '1hour'

# Risk management
DEFAULT_POSITION_SIZE = 0.05  # Smaller positions (5%)
DEFAULT_STOP_LOSS = 0.03      # Tighter stop loss (3%)

# Signal threshold
MIN_SIGNAL_CONFIDENCE = 70    # Only high-quality signals
```

### 2. Customize Altcoin Basket

Choose which altcoins to track:

```python
ALTCOIN_TICKERS = [
    'X:ADAUSD',    # Cardano
    'X:SOLUSD',    # Solana
    'X:AVAXUSD',   # Avalanche
    # Add your favorites
]
```

### 3. Review Logs

Check the logs to see all system activity:

```bash
# View all signals
cat logs/signals.log

# View paper trades
cat logs/trades.log

# View errors
cat logs/errors.log
```

Windows users:
```cmd
type logs\signals.log
```

### 4. Analyze Performance

After running for a while, check your paper trading performance:

```python
import json

# Load latest portfolio state
with open('logs/portfolio_state_YYYYMMDD_HHMMSS.json', 'r') as f:
    portfolio = json.load(f)

print(f"Total P&L: ${portfolio['total_pnl']:.2f}")
```

### 5. Advanced Usage

**Test individual components:**
```bash
python data_fetcher.py    # Test API connection
python indicators.py       # Test technical indicators
python strategy.py         # Test signal generation
```

**Run with different settings:**
```bash
python main.py --once      # Single cycle
python main.py            # Continuous (paper trading)
python main.py --live     # Live trading (CAUTION!)
```

## Understanding the Signals

### Signal Types

| Signal | Meaning | Action |
|--------|---------|--------|
| STRONG_BUY | High bullish confidence (>80%) | Consider entering long position |
| BUY | Moderate bullish confidence (60-80%) | Cautious long position |
| HOLD | Neutral (40-60%) | No action |
| SELL | Moderate bearish confidence (60-80%) | Consider exiting longs |
| STRONG_SELL | High bearish confidence (>80%) | Exit longs or consider shorts |

### Key Indicators to Watch

1. **Trend**: Overall direction (uptrend/downtrend/consolidation)
2. **RSI**: Momentum indicator
   - Below 30 = Oversold (potential buy)
   - Above 70 = Overbought (potential sell)
3. **MACD**: Trend strength
   - Positive = Bullish
   - Negative = Bearish
4. **Volume**: Confirmation
   - High volume = Strong signal
   - Low volume = Weak signal

### Cross-Component Signals

Watch for:
- **BTC up, ETH down**: Divergence opportunity in ETH
- **Gold up, Crypto down**: Risk-off sentiment
- **All crypto up**: Risk-on sentiment

## Tips for Success

1. **Start with paper trading** - Don't risk real money until you understand the system
2. **Run backtests** - Test on different time periods
3. **Adjust parameters** - Fine-tune for current market conditions
4. **Monitor regularly** - Check logs and performance daily
5. **Use multiple timeframes** - Don't rely on a single timeframe
6. **Respect risk management** - Never risk more than you can afford to lose

## Getting Help

1. **Check the logs**: `logs/errors.log` for error messages
2. **Read the README**: Full documentation in `README.md`
3. **Test modules individually**: Run each .py file to isolate issues
4. **Verify configuration**: Run `python config.py` to validate settings

## What to Expect

### First Day
- System fetches data and generates signals
- May take a few cycles to stabilize
- Some signals may be false positives

### First Week
- Pattern recognition improves with more data
- Start seeing multi-timeframe alignment
- Paper trading P&L becomes meaningful

### First Month
- Enough data for performance evaluation
- Can compare backtest vs paper trading results
- Ready to consider live trading (if desired)

## Risk Warning

⚠️ **IMPORTANT**:
- This is a **learning tool**, not financial advice
- **Always paper trade first** - Test for at least 1 month
- **Past performance doesn't guarantee future results**
- **Crypto markets are highly volatile** - Use appropriate position sizing
- **Never invest more than you can afford to lose**

## Ready to Go!

You're all set! Your trading system is now:
- ✅ Connected to Polygon.io
- ✅ Analyzing multiple assets
- ✅ Generating signals
- ✅ Tracking performance
- ✅ Logging everything

**Next command:**
```bash
python main.py
```

Happy trading! 🚀📈
