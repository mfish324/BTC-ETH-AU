# Parameter Optimization Guide

## 📊 Your Current Results

From the backtest we just ran:

```
✅ Profitable: +2.46% return (+$2,052)
✅ Win Rate: 52.38% (11 wins, 10 losses)
✅ Profit Factor: 1.53 (good edge)

⚠️ Max Drawdown: -29.74% (too high!)
⚠️ Sharpe Ratio: 0.34 (low risk-adjusted returns)
```

## 🎯 Key Areas to Improve

### 1. **Reduce Drawdown** (Priority #1)
**Current**: -29.74% | **Target**: <15%

The 29% drawdown means at one point you were down nearly $30K from your peak. This is too risky.

**Solutions:**
- **Tighten stop losses**: Reduce `DEFAULT_STOP_LOSS` from 0.05 (5%) to 0.04 (4%)
- **Smaller positions**: Reduce `DEFAULT_POSITION_SIZE` from 0.10 (10%) to 0.08 (8%)
- **Higher signal threshold**: Increase `MIN_SIGNAL_CONFIDENCE` from 60 to 65

### 2. **Improve Sharpe Ratio** (Priority #2)
**Current**: 0.34 | **Target**: >1.0

Low Sharpe means you're not getting enough return for the risk you're taking.

**Solutions:**
- **Better risk/reward**: Increase `DEFAULT_TAKE_PROFIT` from 0.15 (15%) to 0.20 (20%)
- **Quality over quantity**: Increase `MIN_SIGNAL_CONFIDENCE` to 70
- **Reduce position size** to lower volatility

### 3. **Maintain Win Rate**
**Current**: 52.38% | **Keep**: >50%

Your win rate is solid - don't sacrifice this for higher returns.

## 🔧 Recommended Parameter Changes

### **Conservative Setup** (Lower Risk)
Best for: Preserving capital, smoother equity curve

```python
# Edit config.py:
MIN_SIGNAL_CONFIDENCE = 70      # Up from 60 (fewer but stronger signals)
DEFAULT_POSITION_SIZE = 0.08    # Down from 0.10 (smaller positions)
DEFAULT_STOP_LOSS = 0.04        # Down from 0.05 (tighter stops)
DEFAULT_TAKE_PROFIT = 0.18      # Up from 0.15 (better risk/reward)
```

**Expected Results:**
- Return: 1.5-2.5%
- Max Drawdown: 10-15%
- Sharpe Ratio: 0.6-0.8
- Win Rate: 55-60%

### **Balanced Setup** (Moderate Risk)
Best for: Balance between growth and safety

```python
MIN_SIGNAL_CONFIDENCE = 65      # Up from 60
DEFAULT_POSITION_SIZE = 0.12    # Up from 0.10
DEFAULT_STOP_LOSS = 0.06        # Up from 0.05
DEFAULT_TAKE_PROFIT = 0.20      # Up from 0.15
```

**Expected Results:**
- Return: 3-5%
- Max Drawdown: 15-20%
- Sharpe Ratio: 0.8-1.2
- Win Rate: 52-58%

### **Aggressive Setup** (Higher Risk/Reward)
Best for: Maximizing returns, can tolerate volatility

```python
MIN_SIGNAL_CONFIDENCE = 60      # Keep at 60 (more signals)
DEFAULT_POSITION_SIZE = 0.15    # Up from 0.10 (larger positions)
DEFAULT_STOP_LOSS = 0.08        # Up from 0.05 (room for volatility)
DEFAULT_TAKE_PROFIT = 0.25      # Up from 0.15 (bigger targets)
```

**Expected Results:**
- Return: 5-10%
- Max Drawdown: 25-35%
- Sharpe Ratio: 0.5-0.9
- Win Rate: 48-54%

## 📈 Step-by-Step Optimization Process

### **Step 1: Quick Test (5 minutes)**

Run the quick optimizer to test different combinations:

```bash
python optimize_parameters.py
# Select option 1: Quick Optimization
```

This will test:
- 4 signal confidence levels (55, 60, 65, 70)
- 3 position sizes (0.10, 0.15, 0.20)
- 3 stop losses (0.05, 0.08, 0.10)

**Total**: 36 combinations tested in ~5 minutes

### **Step 2: Apply Best Parameters**

After the optimizer finishes, it will show you the best configuration. Edit `config.py`:

```python
# Copy the recommended parameters from optimizer output
MIN_SIGNAL_CONFIDENCE = 65  # Example
DEFAULT_POSITION_SIZE = 0.12
DEFAULT_STOP_LOSS = 0.06
```

### **Step 3: Verify with Full Backtest**

Run a full backtest to confirm:

```bash
python backtest_eod.py
```

Check that:
- ✅ Max drawdown < 20%
- ✅ Sharpe ratio > 0.8
- ✅ Win rate > 50%
- ✅ Positive return

### **Step 4: Fine-Tune Technical Indicators**

Once risk parameters are dialed in, optimize technical indicators:

```bash
python optimize_parameters.py
# Select option 3: Single Parameter Analysis
# Test MA_FAST, RSI_PERIOD, etc.
```

## 🎯 Parameter Impact Guide

### **High Impact Parameters** (Test First)
These have the biggest effect on performance:

1. **MIN_SIGNAL_CONFIDENCE** (60 → 65)
   - Impact: Fewer trades, higher quality
   - Best for: Reducing drawdown
   - Test range: 55-75

2. **DEFAULT_POSITION_SIZE** (0.10 → 0.12)
   - Impact: Directly affects risk and return
   - Best for: Balancing risk/reward
   - Test range: 0.08-0.20

3. **DEFAULT_STOP_LOSS** (0.05 → 0.06)
   - Impact: Maximum loss per trade
   - Best for: Controlling drawdown
   - Test range: 0.03-0.10

### **Medium Impact Parameters**

4. **DEFAULT_TAKE_PROFIT** (0.15 → 0.20)
   - Impact: Win size and win rate trade-off
   - Best for: Improving profit factor
   - Test range: 0.12-0.30

5. **MA_FAST** (20 → 18)
   - Impact: Signal timing
   - Best for: More responsive signals
   - Test range: 15-25

### **Low Impact Parameters** (Optimize Last)

6. **RSI_PERIOD** (14 → 12)
   - Impact: Sensitivity of RSI signals
   - Test range: 10-20

7. **RSI_OVERBOUGHT/OVERSOLD** (70/30)
   - Impact: Timing of reversals
   - Test range: 65-75 / 25-35

## 📊 Example Optimization Results

Here's what you might see after running the optimizer:

```
TOP 3 BY TOTAL RETURN:

Rank 1:
  Return: +6.34% | Trades: 25 | Win Rate: 56.0%
  Profit Factor: 1.87 | Max DD: 18.2% | Sharpe: 1.15
  Parameters: MIN_SIGNAL_CONFIDENCE=65, DEFAULT_POSITION_SIZE=0.15,
              DEFAULT_STOP_LOSS=0.08

Rank 2:
  Return: +5.89% | Trades: 19 | Win Rate: 58.0%
  Profit Factor: 2.01 | Max DD: 15.3% | Sharpe: 1.32
  Parameters: MIN_SIGNAL_CONFIDENCE=70, DEFAULT_POSITION_SIZE=0.12,
              DEFAULT_STOP_LOSS=0.06

Rank 3:
  Return: +4.97% | Trades: 23 | Win Rate: 52.2%
  Profit Factor: 1.68 | Max DD: 19.8% | Sharpe: 0.94
  Parameters: MIN_SIGNAL_CONFIDENCE=60, DEFAULT_POSITION_SIZE=0.15,
              DEFAULT_STOP_LOSS=0.05
```

## 💡 Pro Tips

### 1. **Start Conservative**
Begin with lower risk parameters and gradually increase as you gain confidence.

### 2. **Watch Multiple Metrics**
Don't optimize for just one metric:
- High return with huge drawdown = bad
- Low return with low drawdown = too conservative
- Balance is key

### 3. **Out-of-Sample Testing**
After finding optimal parameters:
- Test on DIFFERENT time period
- If performance drops significantly, you may be overfitting

### 4. **Walk-Forward Analysis**
- Optimize on Year 1 data
- Test on Year 2 data
- Re-optimize periodically

### 5. **Market Regime Awareness**
Parameters that work in bull markets may not work in bear markets. Consider:
- Bull market (2023-2024): More aggressive
- Bear market (2022): More conservative
- Sideways market: Higher signal threshold

## ⚠️ Common Mistakes to Avoid

### ❌ **Don't:**
- Over-optimize on one metric (e.g., only max return)
- Use too many parameters (overfitting risk)
- Ignore drawdown in pursuit of returns
- Test parameters one at a time (they interact!)
- Trust results with <15 trades

### ✅ **Do:**
- Optimize for balanced performance
- Test parameter combinations together
- Prioritize risk management
- Verify on different time periods
- Keep enough trades for statistical significance

## 🚀 Quick Start Commands

```bash
# 1. See parameter explanations
python optimize_parameters.py
# Choose option 4

# 2. Quick optimization (recommended first)
python optimize_parameters.py
# Choose option 1

# 3. Test single parameter impact
python optimize_parameters.py
# Choose option 3

# 4. Comprehensive optimization (after quick test)
python optimize_parameters.py
# Choose option 2
```

## 📝 Optimization Checklist

- [ ] Run current backtest for baseline
- [ ] Note current drawdown and Sharpe ratio
- [ ] Run quick optimization
- [ ] Apply recommended parameters to config.py
- [ ] Run new backtest to verify improvement
- [ ] If satisfied, proceed to live paper trading
- [ ] If not, try single parameter analysis
- [ ] Document changes and results

## 🎓 Understanding the Metrics

### **Total Return**
Your profit/loss as a percentage. Higher is better, but not at the cost of huge drawdowns.

### **Win Rate**
Percentage of winning trades. 50-60% is good. Don't worry if it's not 80%+.

### **Profit Factor**
Gross profit ÷ Gross loss
- <1.0 = Losing strategy
- 1.0-1.5 = Marginal
- 1.5-2.0 = Good
- >2.0 = Excellent

### **Max Drawdown**
Largest peak-to-trough decline
- <10% = Very conservative
- 10-20% = Conservative to moderate
- 20-30% = Moderate to aggressive
- >30% = Very aggressive/risky

### **Sharpe Ratio**
Risk-adjusted returns (higher is better)
- <0.5 = Poor
- 0.5-1.0 = Fair
- 1.0-2.0 = Good
- >2.0 = Excellent

---

**Ready to optimize?** Run `python optimize_parameters.py` and select option 1 for a quick 5-minute test!
