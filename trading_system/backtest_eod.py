"""
EOD (End-of-Day) Backtester
Simplified backtester using only daily data to avoid API rate limits.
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


class EODBacktester:
    """Backtester using only End-of-Day data."""

    def __init__(self, initial_capital=100000, lookback_days=365):
        """
        Initialize EOD backtester.

        Args:
            initial_capital: Starting capital
            lookback_days: Days of historical data to fetch
        """
        self.initial_capital = initial_capital
        self.lookback_days = lookback_days
        self.portfolio = Portfolio(initial_capital)
        self.strategy = TradingStrategy()
        self.fetcher = PolygonDataFetcher()

        self.equity_curve = []

    def fetch_eod_data(self):
        """Fetch End-of-Day data for all components."""
        logger.info("Fetching EOD data...")

        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.lookback_days)

        # Only fetch daily data
        timeframes = {'daily': 'D'}

        all_data = {}

        # Fetch Gold
        logger.info("Fetching Gold (GLD) daily data...")
        gold_data = self.fetcher.fetch_aggregates(
            ticker=config.GOLD_TICKER,
            timespan='day',
            multiplier=1,
            from_date=start_date.strftime('%Y-%m-%d'),
            to_date=end_date.strftime('%Y-%m-%d')
        )
        if not gold_data.empty:
            all_data['gold'] = {'daily': gold_data}

        # Fetch Bitcoin
        logger.info("Fetching Bitcoin daily data...")
        btc_data = self.fetcher.fetch_aggregates(
            ticker=config.BTC_TICKER,
            timespan='day',
            multiplier=1,
            from_date=start_date.strftime('%Y-%m-%d'),
            to_date=end_date.strftime('%Y-%m-%d')
        )
        if not btc_data.empty:
            all_data['bitcoin'] = {'daily': btc_data}

        # Fetch Ethereum
        logger.info("Fetching Ethereum daily data...")
        eth_data = self.fetcher.fetch_aggregates(
            ticker=config.ETH_TICKER,
            timespan='day',
            multiplier=1,
            from_date=start_date.strftime('%Y-%m-%d'),
            to_date=end_date.strftime('%Y-%m-%d')
        )
        if not eth_data.empty:
            all_data['ethereum'] = {'daily': eth_data}

        logger.info(f"Fetched data for {len(all_data)} components")
        return all_data

    def run_backtest(self):
        """Run the backtest on EOD data."""
        print("\n" + "="*80)
        print("  BACKTESTING WITH END-OF-DAY DATA")
        print("="*80 + "\n")

        # Fetch data
        all_data = self.fetch_eod_data()

        if len(all_data) < 2:
            logger.error("Insufficient data for backtesting")
            return None

        # Get union of all timestamps (crypto trades 24/7, stocks don't)
        # We'll use forward-fill for missing stock data
        all_timestamps = set()
        for component, tf_data in all_data.items():
            if 'daily' in tf_data:
                all_timestamps.update(tf_data['daily'].index)

        timestamps = sorted(list(all_timestamps))

        if not timestamps or len(timestamps) < 50:
            logger.error("Not enough timestamps")
            return None

        # Forward fill missing data for each component
        for component, tf_data in all_data.items():
            if 'daily' in tf_data:
                df = tf_data['daily']
                # Reindex to all timestamps and forward fill
                df_reindexed = df.reindex(timestamps, method='ffill')
                all_data[component]['daily'] = df_reindexed

        logger.info(f"Backtesting on {len(timestamps)} days")

        # Track metrics
        trades_by_component = {c: [] for c in all_data.keys()}

        # Iterate through each day
        for i, timestamp in enumerate(timestamps):
            # Skip first 200 days to have enough data for indicators
            if i < 200:
                continue

            # Get current prices
            current_prices = {}
            for component, tf_data in all_data.items():
                df = tf_data['daily']
                if timestamp in df.index:
                    current_prices[component] = df.loc[timestamp, 'close']

            # Update portfolio equity
            self.portfolio.update_equity(current_prices)
            self.equity_curve.append({
                'date': timestamp,
                'equity': self.portfolio.equity,
                'cash': self.portfolio.cash
            })

            # Check stops on open trades
            for trade in self.portfolio.get_open_positions().copy():
                if trade.component in current_prices:
                    self.check_stops(trade, current_prices[trade.component], timestamp)

            # Generate signals every day
            if i % 5 == 0:  # Every 5 days to reduce computation
                # Get data up to current point
                current_data = {}
                for component, tf_data in all_data.items():
                    df = tf_data['daily']
                    current_data[component] = {'daily': df[df.index <= timestamp]}

                # Generate signals
                signals = self.strategy.generate_signals(current_data)

                # Process signals
                for signal in signals:
                    if signal.confidence < 65:  # Higher threshold for EOD
                        continue

                    if signal.signal_type in ['BUY', 'STRONG_BUY']:
                        # Check if already have position
                        has_position = any(
                            t.component == signal.component and t.direction == 'LONG'
                            for t in self.portfolio.open_trades
                        )

                        if not has_position:
                            # Calculate position size
                            position_value = self.portfolio.cash * 0.15  # 15% positions
                            position_value *= (signal.confidence / 100)

                            if position_value > 100:  # Minimum $100 position
                                # Calculate stop loss and take profit
                                stop_loss = signal.price * 0.92  # 8% stop
                                take_profit = signal.price * 1.20  # 20% target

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
                                    logger.info(
                                        f"{timestamp.strftime('%Y-%m-%d')}: "
                                        f"BUY {signal.component} @ ${signal.price:.2f} "
                                        f"(Conf: {signal.confidence:.0f}%)"
                                    )

                    elif signal.signal_type in ['SELL', 'STRONG_SELL']:
                        # Close any open long positions
                        for trade in self.portfolio.get_open_positions().copy():
                            if trade.component == signal.component and trade.direction == 'LONG':
                                self.portfolio.close_trade(
                                    trade, timestamp, signal.price, 'Signal Exit'
                                )
                                logger.info(
                                    f"{timestamp.strftime('%Y-%m-%d')}: "
                                    f"SELL {signal.component} @ ${signal.price:.2f}"
                                )

        # Close any remaining positions
        final_date = timestamps[-1]
        for trade in self.portfolio.get_open_positions().copy():
            if trade.component in current_prices:
                self.portfolio.close_trade(
                    trade, final_date, current_prices[trade.component], 'Backtest End'
                )

        # Calculate results
        results = self.calculate_metrics()

        return results

    def check_stops(self, trade, current_price, current_date):
        """Check stop loss and take profit."""
        if trade.direction == 'LONG':
            if trade.stop_loss and current_price <= trade.stop_loss:
                self.portfolio.close_trade(trade, current_date, trade.stop_loss, 'Stop Loss')
                logger.info(f"Stop Loss hit: {trade.component}")
                return True
            if trade.take_profit and current_price >= trade.take_profit:
                self.portfolio.close_trade(trade, current_date, trade.take_profit, 'Take Profit')
                logger.info(f"Take Profit hit: {trade.component}")
                return True
        return False

    def calculate_metrics(self):
        """Calculate performance metrics."""
        trades = self.portfolio.closed_trades

        if not trades:
            return {
                'total_trades': 0,
                'message': 'No trades executed'
            }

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

        # Maximum drawdown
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

        # Trades by component
        trades_by_comp = {}
        for trade in trades:
            if trade.component not in trades_by_comp:
                trades_by_comp[trade.component] = {'count': 0, 'pnl': 0}
            trades_by_comp[trade.component]['count'] += 1
            trades_by_comp[trade.component]['pnl'] += trade.pnl

        results = {
            'initial_capital': self.initial_capital,
            'final_equity': self.portfolio.equity,
            'total_pnl': total_pnl,
            'total_return': total_return * 100,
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
            'longest_win_streak': self.calculate_streak(trades, True),
            'longest_loss_streak': self.calculate_streak(trades, False),
        }

        return results

    def calculate_streak(self, trades, wins=True):
        """Calculate longest winning or losing streak."""
        if not trades:
            return 0

        max_streak = 0
        current_streak = 0

        for trade in trades:
            if (wins and trade.pnl > 0) or (not wins and trade.pnl <= 0):
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0

        return max_streak

    def print_summary(self, results):
        """Print backtest summary."""
        print("\n" + "="*80)
        print("  BACKTEST RESULTS (EOD DATA)")
        print("="*80)
        print(f"\nInitial Capital:    ${results['initial_capital']:,.2f}")
        print(f"Final Equity:       ${results['final_equity']:,.2f}")

        pnl_color = '\033[92m' if results['total_pnl'] >= 0 else '\033[91m'
        print(f"Total P&L:          {pnl_color}${results['total_pnl']:+,.2f}\033[0m")
        print(f"Total Return:       {pnl_color}{results['total_return']:+.2f}%\033[0m")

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

        print(f"\nLongest Win Streak:  {results['longest_win_streak']}")
        print(f"Longest Loss Streak: {results['longest_loss_streak']}")

        print(f"\nTotal Commission:   ${results['total_commission']:,.2f}")

        # Trades by component
        if results.get('trades_by_component'):
            print("\n" + "-"*80)
            print("TRADES BY COMPONENT:")
            print("-"*80)
            for comp, stats in results['trades_by_component'].items():
                pnl_color = '\033[92m' if stats['pnl'] >= 0 else '\033[91m'
                print(f"{comp.upper():12} | Trades: {stats['count']:3} | "
                      f"P&L: {pnl_color}${stats['pnl']:+,.2f}\033[0m")

        print("="*80 + "\n")

    def save_results(self, results):
        """Save results to JSON file."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backtest_results/backtest_eod_{timestamp}.json"

        results['trades'] = [t.to_dict() for t in self.portfolio.closed_trades]
        results['equity_curve'] = [
            {k: (v.isoformat() if isinstance(v, datetime) else v)
             for k, v in point.items()}
            for point in self.equity_curve
        ]

        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        print(f"Results saved to: {filename}\n")


def main():
    """Run EOD backtest."""
    print("Starting EOD Backtest...")

    # Create backtester with 1 year of data
    backtester = EODBacktester(
        initial_capital=100000,
        lookback_days=365
    )

    # Run backtest
    results = backtester.run_backtest()

    if results and results.get('total_trades', 0) > 0:
        backtester.print_summary(results)
        backtester.save_results(results)
    else:
        print("\n❌ Backtest completed but no trades were executed.")
        print("   Try adjusting signal thresholds or lookback period.\n")


if __name__ == '__main__':
    main()
