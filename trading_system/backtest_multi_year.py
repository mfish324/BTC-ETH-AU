"""
Multi-Year Backtesting
Goes as far back as possible to test strategy over different market regimes.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import json
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import config
from data_fetcher import PolygonDataFetcher
from strategy import TradingStrategy
from backtester import Portfolio, Trade

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MultiYearBacktester:
    """Extended backtester for multi-year analysis."""

    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        self.portfolio = Portfolio(initial_capital)
        self.strategy = TradingStrategy()
        self.fetcher = PolygonDataFetcher()
        self.equity_curve = []
        self.yearly_results = []

    def determine_max_lookback(self):
        """
        Determine how far back we can go based on available data.
        Bitcoin started trading in 2010, but liquid markets start around 2013.
        Ethereum launched in 2015.
        """
        print("\n" + "="*80)
        print("  DETERMINING MAXIMUM DATA AVAILABILITY")
        print("="*80 + "\n")

        # Test different start dates
        test_dates = [
            ('2020-10-01', '4+ years (Oct 2020 start)'),
        ]

        max_date = None
        max_days = 0

        for start_date, description in test_dates:
            print(f"Testing {start_date} ({description})...")

            # Try to fetch Bitcoin data
            try:
                btc_df = self.fetcher.fetch_aggregates(
                    ticker='X:BTCUSD',
                    timespan='day',
                    multiplier=1,
                    from_date=start_date,
                    to_date=datetime.now().strftime('%Y-%m-%d')
                )

                if not btc_df.empty:
                    days = len(btc_df)
                    print(f"  ✓ Bitcoin: {days} days available")

                    if days > max_days:
                        max_days = days
                        max_date = start_date
                else:
                    print(f"  ✗ No data")

            except Exception as e:
                print(f"  ✗ Error: {e}")

        print(f"\n🎯 Maximum lookback: {max_date} ({max_days} days)")
        return max_date, max_days

    def fetch_all_data(self, start_date):
        """Fetch maximum available data for all three assets."""
        print("\n" + "="*80)
        print(f"  FETCHING HISTORICAL DATA FROM {start_date}")
        print("="*80 + "\n")

        end_date = datetime.now().strftime('%Y-%m-%d')
        all_data = {}

        assets = {
            'gold': config.GOLD_TICKER,
            'bitcoin': config.BTC_TICKER,
            'ethereum': config.ETH_TICKER
        }

        for name, ticker in assets.items():
            print(f"Fetching {name.upper()}...")
            try:
                df = self.fetcher.fetch_aggregates(
                    ticker=ticker,
                    timespan='day',
                    multiplier=1,
                    from_date=start_date,
                    to_date=end_date
                )

                if not df.empty:
                    all_data[name] = df
                    print(f"  ✓ {len(df)} days ({df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')})")
                else:
                    print(f"  ✗ No data available")

            except Exception as e:
                print(f"  ✗ Error: {e}")

        return all_data

    def run_backtest(self, start_date='2020-01-01'):
        """Run comprehensive multi-year backtest."""
        print("\n" + "="*80)
        print("  MULTI-YEAR BACKTEST")
        print("="*80 + "\n")

        # Fetch data
        all_data = self.fetch_all_data(start_date)

        if len(all_data) < 2:
            logger.error("Need at least 2 assets")
            return None

        # Get common timeline
        all_timestamps = set()
        for name, df in all_data.items():
            all_timestamps.update(df.index)

        timestamps = sorted(list(all_timestamps))

        # Forward fill missing data
        for name in all_data:
            df = all_data[name]
            df_reindexed = df.reindex(timestamps, method='ffill')
            all_data[name] = df_reindexed

        # Add indicators to each asset
        from indicators import MarketAnalyzer
        analyzer = MarketAnalyzer()

        for name in all_data:
            print(f"Calculating indicators for {name}...")
            all_data[name] = analyzer.analyze_dataframe(all_data[name])

        logger.info(f"Backtesting on {len(timestamps)} days")
        logger.info(f"Period: {timestamps[0].strftime('%Y-%m-%d')} to {timestamps[-1].strftime('%Y-%m-%d')}")

        # Calculate years
        years = (timestamps[-1] - timestamps[0]).days / 365.25
        logger.info(f"Duration: {years:.1f} years")

        # Track yearly performance
        current_year = timestamps[0].year
        year_start_equity = self.initial_capital
        year_trades = []

        # Iterate through timeline
        for i, timestamp in enumerate(timestamps):
            # Skip first 200 days for indicators
            if i < 200:
                continue

            # Year boundary tracking
            if timestamp.year != current_year:
                # Save previous year's results
                year_end_equity = self.portfolio.equity
                year_return = (year_end_equity - year_start_equity) / year_start_equity * 100

                self.yearly_results.append({
                    'year': current_year,
                    'start_equity': year_start_equity,
                    'end_equity': year_end_equity,
                    'return': year_return,
                    'trades': len(year_trades),
                    'winning_trades': sum(1 for t in year_trades if t.pnl > 0),
                })

                logger.info(f"Year {current_year}: {year_return:+.2f}% ({len(year_trades)} trades)")

                # Reset for new year
                current_year = timestamp.year
                year_start_equity = year_end_equity
                year_trades = []

            # Get current prices
            current_prices = {}
            for name, df in all_data.items():
                if timestamp in df.index:
                    current_prices[name] = df.loc[timestamp, 'close']

            # Update portfolio equity
            self.portfolio.update_equity(current_prices)
            self.equity_curve.append({
                'date': timestamp,
                'equity': self.portfolio.equity,
                'cash': self.portfolio.cash
            })

            # Check stops
            for trade in self.portfolio.get_open_positions().copy():
                if trade.component in current_prices:
                    self.check_stops(trade, current_prices[trade.component], timestamp)

            # Generate signals every 5 days
            if i % 5 == 0:
                # Get data up to current point
                current_data = {}
                for name, df in all_data.items():
                    current_data[name] = {'daily': df[df.index <= timestamp]}

                # Generate signals
                signals = self.strategy.generate_signals(current_data)

                # Add cross-asset signals
                cross_signals = self.generate_cross_asset_signals(all_data, timestamp)
                signals.extend(cross_signals)

                # Process signals
                for signal in signals:
                    if signal.confidence < 65:
                        continue

                    if signal.signal_type in ['BUY', 'STRONG_BUY']:
                        has_position = any(
                            t.component == signal.component and t.direction == 'LONG'
                            for t in self.portfolio.open_trades
                        )

                        if not has_position:
                            position_value = self.portfolio.cash * 0.12
                            position_value *= (signal.confidence / 100)

                            if position_value > 100:
                                stop_loss = signal.price * 0.94
                                take_profit = signal.price * 1.20

                                trade = Trade(
                                    component=signal.component,
                                    entry_time=timestamp,
                                    entry_price=signal.price,
                                    direction='LONG',
                                    size=position_value / signal.price,
                                    stop_loss=stop_loss,
                                    take_profit=take_profit
                                )

                                if self.portfolio.open_trade(trade):
                                    year_trades.append(trade)

                    elif signal.signal_type in ['SELL', 'STRONG_SELL']:
                        for trade in self.portfolio.get_open_positions().copy():
                            if trade.component == signal.component and trade.direction == 'LONG':
                                self.portfolio.close_trade(trade, timestamp, signal.price, 'Signal Exit')

        # Close remaining trades
        final_date = timestamps[-1]
        for trade in self.portfolio.get_open_positions().copy():
            if trade.component in current_prices:
                self.portfolio.close_trade(trade, final_date, current_prices[trade.component], 'Backtest End')

        # Save final year
        if year_trades:
            year_end_equity = self.portfolio.equity
            year_return = (year_end_equity - year_start_equity) / year_start_equity * 100
            self.yearly_results.append({
                'year': current_year,
                'start_equity': year_start_equity,
                'end_equity': year_end_equity,
                'return': year_return,
                'trades': len(year_trades),
                'winning_trades': sum(1 for t in year_trades if t.pnl > 0),
            })

        # Calculate overall metrics
        results = self.calculate_metrics()
        results['yearly_breakdown'] = self.yearly_results
        results['years_tested'] = years

        return results

    def generate_cross_asset_signals(self, all_data, current_date):
        """Generate cross-asset signals based on discovered patterns."""
        from strategy import Signal

        signals = []

        # Get current RSI values
        rsi_values = {}
        for name, df in all_data.items():
            if current_date in df.index and 'rsi' in df.columns:
                rsi_values[name] = df.loc[current_date, 'rsi']

        # Pattern 1: ETH oversold -> Buy BTC
        if 'ethereum' in rsi_values and 'bitcoin' in all_data:
            if rsi_values['ethereum'] < 30:
                btc_price = all_data['bitcoin'].loc[current_date, 'close']
                signals.append(Signal(
                    component='bitcoin',
                    signal_type='BUY',
                    confidence=75,
                    price=btc_price,
                    timeframe='daily',
                    reasons=['ETH oversold (RSI<30) - cross-asset pattern'],
                    timestamp=current_date
                ))

        # Pattern 2: BTC oversold -> Buy ETH
        if 'bitcoin' in rsi_values and 'ethereum' in all_data:
            if rsi_values['bitcoin'] < 30:
                eth_price = all_data['ethereum'].loc[current_date, 'close']
                signals.append(Signal(
                    component='ethereum',
                    signal_type='BUY',
                    confidence=72,
                    price=eth_price,
                    timeframe='daily',
                    reasons=['BTC oversold (RSI<30) - cross-asset pattern'],
                    timestamp=current_date
                ))

        # Pattern 3: BTC overbought -> Buy ETH
        if 'bitcoin' in rsi_values and 'ethereum' in rsi_values and 'ethereum' in all_data:
            if rsi_values['bitcoin'] > 70 and rsi_values['ethereum'] < 60:
                eth_price = all_data['ethereum'].loc[current_date, 'close']
                signals.append(Signal(
                    component='ethereum',
                    signal_type='BUY',
                    confidence=70,
                    price=eth_price,
                    timeframe='daily',
                    reasons=['BTC overbought (RSI>70), ETH normal - rotation pattern'],
                    timestamp=current_date
                ))

        return signals

    def check_stops(self, trade, current_price, current_date):
        """Check stop loss and take profit."""
        if trade.direction == 'LONG':
            if trade.stop_loss and current_price <= trade.stop_loss:
                self.portfolio.close_trade(trade, current_date, trade.stop_loss, 'Stop Loss')
                return True
            if trade.take_profit and current_price >= trade.take_profit:
                self.portfolio.close_trade(trade, current_date, trade.take_profit, 'Take Profit')
                return True
        return False

    def calculate_metrics(self):
        """Calculate comprehensive performance metrics."""
        trades = self.portfolio.closed_trades

        if not trades:
            return {'total_trades': 0}

        # Basic metrics
        total_trades = len(trades)
        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades = [t for t in trades if t.pnl <= 0]

        win_rate = len(winning_trades) / total_trades if total_trades > 0 else 0
        total_pnl = sum(t.pnl for t in trades)
        total_return = (self.portfolio.equity - self.initial_capital) / self.initial_capital

        # Average win/loss
        avg_win = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t.pnl for t in losing_trades]) if losing_trades else 0

        # Profit factor
        gross_profit = sum(t.pnl for t in winning_trades)
        gross_loss = abs(sum(t.pnl for t in losing_trades))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        # Drawdown
        equity_curve_df = pd.DataFrame(self.equity_curve)
        if not equity_curve_df.empty:
            running_max = equity_curve_df['equity'].expanding().max()
            drawdown = (equity_curve_df['equity'] - running_max) / running_max
            max_drawdown = drawdown.min()
        else:
            max_drawdown = 0

        # Sharpe ratio
        if not equity_curve_df.empty and len(equity_curve_df) > 1:
            equity_curve_df['returns'] = equity_curve_df['equity'].pct_change()
            daily_returns = equity_curve_df['returns'].dropna()
            if len(daily_returns) > 0 and daily_returns.std() > 0:
                sharpe_ratio = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)
            else:
                sharpe_ratio = 0
        else:
            sharpe_ratio = 0

        # CAGR (Compound Annual Growth Rate)
        years = len(equity_curve_df) / 252 if len(equity_curve_df) > 0 else 1
        cagr = (self.portfolio.equity / self.initial_capital) ** (1/years) - 1 if years > 0 else 0

        # Trades by component
        trades_by_comp = {}
        for trade in trades:
            if trade.component not in trades_by_comp:
                trades_by_comp[trade.component] = {'count': 0, 'pnl': 0, 'wins': 0}
            trades_by_comp[trade.component]['count'] += 1
            trades_by_comp[trade.component]['pnl'] += trade.pnl
            if trade.pnl > 0:
                trades_by_comp[trade.component]['wins'] += 1

        results = {
            'initial_capital': self.initial_capital,
            'final_equity': self.portfolio.equity,
            'total_pnl': total_pnl,
            'total_return': total_return * 100,
            'cagr': cagr * 100,
            'total_trades': total_trades,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate * 100,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown * 100,
            'sharpe_ratio': sharpe_ratio,
            'total_commission': sum(t.commission for t in trades),
            'trades_by_component': trades_by_comp,
        }

        return results

    def print_summary(self, results):
        """Print comprehensive backtest summary."""
        print("\n" + "="*80)
        print("  MULTI-YEAR BACKTEST RESULTS")
        print("="*80)

        print(f"\nTest Period: {results.get('years_tested', 0):.1f} years")
        print(f"Initial Capital:    ${results['initial_capital']:,.2f}")
        print(f"Final Equity:       ${results['final_equity']:,.2f}")

        pnl_color = '\033[92m' if results['total_pnl'] >= 0 else '\033[91m'
        print(f"Total P&L:          {pnl_color}${results['total_pnl']:+,.2f}\033[0m")
        print(f"Total Return:       {pnl_color}{results['total_return']:+.2f}%\033[0m")
        print(f"CAGR:               {pnl_color}{results['cagr']:+.2f}%\033[0m")

        print(f"\nTotal Trades:       {results['total_trades']}")
        print(f"Winning Trades:     {results['winning_trades']}")
        print(f"Losing Trades:      {results['losing_trades']}")

        wr_color = '\033[92m' if results['win_rate'] >= 50 else '\033[91m'
        print(f"Win Rate:           {wr_color}{results['win_rate']:.2f}%\033[0m")

        print(f"\nAverage Win:        ${results['avg_win']:,.2f}")
        print(f"Average Loss:       ${results['avg_loss']:,.2f}")

        pf_color = '\033[92m' if results['profit_factor'] >= 1.5 else '\033[91m'
        print(f"Profit Factor:      {pf_color}{results['profit_factor']:.2f}\033[0m")

        print(f"\nMax Drawdown:       {results['max_drawdown']:.2f}%")

        sr_color = '\033[92m' if results['sharpe_ratio'] >= 1.0 else '\033[91m'
        print(f"Sharpe Ratio:       {sr_color}{results['sharpe_ratio']:.2f}\033[0m")

        # Yearly breakdown
        if 'yearly_breakdown' in results and results['yearly_breakdown']:
            print("\n" + "-"*80)
            print("YEARLY PERFORMANCE:")
            print("-"*80)
            print(f"{'Year':<8} {'Return':<12} {'Trades':<10} {'Win Rate':<12} {'Equity':<15}")
            print("-"*80)

            for year_data in results['yearly_breakdown']:
                wr = year_data['winning_trades'] / year_data['trades'] * 100 if year_data['trades'] > 0 else 0
                ret_color = '\033[92m' if year_data['return'] >= 0 else '\033[91m'
                print(f"{year_data['year']:<8} {ret_color}{year_data['return']:>+10.2f}%\033[0m "
                      f"{year_data['trades']:>8}  {wr:>9.1f}%  ${year_data['end_equity']:>12,.0f}")

        # Component breakdown
        if results.get('trades_by_component'):
            print("\n" + "-"*80)
            print("PERFORMANCE BY ASSET:")
            print("-"*80)
            for comp, stats in results['trades_by_component'].items():
                comp_wr = stats['wins'] / stats['count'] * 100 if stats['count'] > 0 else 0
                pnl_color = '\033[92m' if stats['pnl'] >= 0 else '\033[91m'
                print(f"{comp.upper():12} | Trades: {stats['count']:3} | "
                      f"Win Rate: {comp_wr:5.1f}% | "
                      f"P&L: {pnl_color}${stats['pnl']:+,.2f}\033[0m")

        print("="*80 + "\n")

    def save_results(self, results):
        """Save results to JSON."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backtest_results/multiyear_backtest_{timestamp}.json"

        results['trades'] = [t.to_dict() for t in self.portfolio.closed_trades]
        results['equity_curve'] = [
            {k: (v.isoformat() if isinstance(v, datetime) else v)
             for k, v in point.items()}
            for point in self.equity_curve
        ]

        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        print(f"📁 Results saved to: {filename}\n")
        return filename


def main():
    """Run multi-year backtest."""
    print("\n" + "="*80)
    print("  MULTI-YEAR COMPREHENSIVE BACKTEST")
    print("="*80)

    backtester = MultiYearBacktester(initial_capital=100000)

    # Determine max lookback
    max_date, max_days = backtester.determine_max_lookback()

    if not max_date:
        print("\n❌ Could not determine data availability")
        return

    print(f"\n📊 Will backtest from {max_date} (approximately {max_days/365:.1f} years)")

    # Run backtest
    results = backtester.run_backtest(start_date=max_date)

    if results and results.get('total_trades', 0) > 0:
        backtester.print_summary(results)
        backtester.save_results(results)
    else:
        print("\n❌ Backtest failed or no trades executed")


if __name__ == '__main__':
    main()
