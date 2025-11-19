"""
Backtesting Framework
Test trading strategies on historical data and generate performance metrics.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
import json

import config
from data_fetcher import PolygonDataFetcher
from strategy import TradingStrategy, Signal

logger = logging.getLogger(__name__)


class Trade:
    """Represents a single trade."""

    def __init__(self, component: str, entry_time: datetime, entry_price: float,
                 direction: str, size: float, stop_loss: float = None,
                 take_profit: float = None):
        """
        Initialize a trade.

        Args:
            component: Asset component
            entry_time: Entry timestamp
            entry_price: Entry price
            direction: 'LONG' or 'SHORT'
            size: Position size
            stop_loss: Stop loss price
            take_profit: Take profit price
        """
        self.component = component
        self.entry_time = entry_time
        self.entry_price = entry_price
        self.direction = direction
        self.size = size
        self.stop_loss = stop_loss
        self.take_profit = take_profit

        self.exit_time = None
        self.exit_price = None
        self.exit_reason = None
        self.pnl = 0
        self.pnl_pct = 0
        self.commission = 0

    def close(self, exit_time: datetime, exit_price: float, reason: str):
        """Close the trade."""
        self.exit_time = exit_time
        self.exit_price = exit_price
        self.exit_reason = reason

        # Calculate P&L
        if self.direction == 'LONG':
            self.pnl = (exit_price - self.entry_price) * self.size
            self.pnl_pct = (exit_price - self.entry_price) / self.entry_price
        else:  # SHORT
            self.pnl = (self.entry_price - exit_price) * self.size
            self.pnl_pct = (self.entry_price - exit_price) / self.entry_price

        # Deduct commission
        self.commission = (self.entry_price + exit_price) * self.size * config.COMMISSION_RATE
        self.pnl -= self.commission

    def is_open(self) -> bool:
        """Check if trade is still open."""
        return self.exit_time is None

    def to_dict(self) -> Dict:
        """Convert trade to dictionary."""
        return {
            'component': self.component,
            'entry_time': self.entry_time.isoformat(),
            'entry_price': self.entry_price,
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
            'exit_price': self.exit_price,
            'direction': self.direction,
            'size': self.size,
            'pnl': self.pnl,
            'pnl_pct': self.pnl_pct * 100,
            'commission': self.commission,
            'exit_reason': self.exit_reason
        }


class Portfolio:
    """Manages portfolio and positions."""

    def __init__(self, initial_capital: float):
        """
        Initialize portfolio.

        Args:
            initial_capital: Starting capital
        """
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.equity = initial_capital
        self.open_trades: List[Trade] = []
        self.closed_trades: List[Trade] = []

    def can_open_trade(self, position_size: float) -> bool:
        """Check if we can open a new trade."""
        # Check available cash
        if position_size > self.cash:
            return False

        # Check maximum portfolio risk
        current_risk = sum(t.size for t in self.open_trades) / self.initial_capital
        new_risk = position_size / self.initial_capital

        return (current_risk + new_risk) <= config.MAX_PORTFOLIO_RISK

    def open_trade(self, trade: Trade) -> bool:
        """
        Open a new trade.

        Args:
            trade: Trade object

        Returns:
            True if trade opened successfully
        """
        position_value = trade.entry_price * trade.size

        if not self.can_open_trade(position_value):
            return False

        self.open_trades.append(trade)
        self.cash -= position_value
        logger.info(f"Opened {trade.direction} trade: {trade.component} @ ${trade.entry_price:.2f}")

        return True

    def close_trade(self, trade: Trade, exit_time: datetime,
                   exit_price: float, reason: str):
        """Close an open trade."""
        trade.close(exit_time, exit_price, reason)

        # Update cash
        if trade.direction == 'LONG':
            self.cash += exit_price * trade.size
        else:
            self.cash += trade.entry_price * trade.size + trade.pnl

        # Move to closed trades
        self.open_trades.remove(trade)
        self.closed_trades.append(trade)

        logger.info(f"Closed {trade.direction} trade: {trade.component} @ ${exit_price:.2f}, "
                   f"P&L: ${trade.pnl:.2f} ({trade.pnl_pct*100:.2f}%), Reason: {reason}")

    def update_equity(self, current_prices: Dict[str, float]):
        """
        Update portfolio equity based on current prices.

        Args:
            current_prices: Dictionary of component -> current price
        """
        open_pnl = 0

        for trade in self.open_trades:
            if trade.component in current_prices:
                current_price = current_prices[trade.component]

                if trade.direction == 'LONG':
                    pnl = (current_price - trade.entry_price) * trade.size
                else:
                    pnl = (trade.entry_price - current_price) * trade.size

                open_pnl += pnl

        self.equity = self.cash + open_pnl

    def get_total_pnl(self) -> float:
        """Get total realized P&L."""
        return sum(t.pnl for t in self.closed_trades)

    def get_open_positions(self) -> List[Trade]:
        """Get list of open positions."""
        return self.open_trades.copy()


class Backtester:
    """
    Backtesting engine for testing strategies on historical data.
    """

    def __init__(self, initial_capital: float = None):
        """
        Initialize backtester.

        Args:
            initial_capital: Starting capital
        """
        self.initial_capital = initial_capital or config.INITIAL_CAPITAL
        self.portfolio = Portfolio(self.initial_capital)
        self.strategy = TradingStrategy()
        self.fetcher = PolygonDataFetcher()

        self.equity_curve = []
        self.trade_log = []

    def calculate_position_size(self, signal: Signal, available_cash: float) -> float:
        """
        Calculate position size based on signal confidence and risk management.

        Args:
            signal: Trading signal
            available_cash: Available cash

        Returns:
            Position size in dollars
        """
        # Base position size
        base_size = available_cash * config.DEFAULT_POSITION_SIZE

        # Adjust based on confidence
        confidence_multiplier = signal.confidence / 100

        # Apply maximum position size limit
        max_size = available_cash * config.MAX_POSITION_SIZE

        position_size = min(base_size * confidence_multiplier, max_size)

        return position_size

    def check_stops(self, trade: Trade, current_price: float,
                   current_time: datetime) -> bool:
        """
        Check if stop loss or take profit hit.

        Args:
            trade: Open trade
            current_price: Current price
            current_time: Current timestamp

        Returns:
            True if stop hit and trade closed
        """
        if trade.direction == 'LONG':
            if trade.stop_loss and current_price <= trade.stop_loss:
                self.portfolio.close_trade(trade, current_time, trade.stop_loss, 'Stop Loss')
                return True
            if trade.take_profit and current_price >= trade.take_profit:
                self.portfolio.close_trade(trade, current_time, trade.take_profit, 'Take Profit')
                return True
        else:  # SHORT
            if trade.stop_loss and current_price >= trade.stop_loss:
                self.portfolio.close_trade(trade, current_time, trade.stop_loss, 'Stop Loss')
                return True
            if trade.take_profit and current_price <= trade.take_profit:
                self.portfolio.close_trade(trade, current_time, trade.take_profit, 'Take Profit')
                return True

        return False

    def run_backtest(self, start_date: str = None, end_date: str = None) -> Dict:
        """
        Run backtest on historical data.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Dictionary with backtest results
        """
        start_date = start_date or config.BACKTEST_START_DATE
        end_date = end_date or config.BACKTEST_END_DATE

        logger.info(f"Running backtest from {start_date} to {end_date}")

        # Fetch historical data
        logger.info("Fetching historical data...")
        all_data = self.fetcher.fetch_all_components(
            timeframes={config.PRIMARY_TIMEFRAME: config.TIMEFRAMES[config.PRIMARY_TIMEFRAME]},
            lookback_days=(datetime.strptime(end_date, '%Y-%m-%d') -
                          datetime.strptime(start_date, '%Y-%m-%d')).days
        )

        # Get primary timeframe data
        primary_tf = config.PRIMARY_TIMEFRAME

        # Combine all data into single timeline
        timeline_data = {}
        for component, tf_data in all_data.items():
            if primary_tf in tf_data:
                timeline_data[component] = tf_data[primary_tf]

        if not timeline_data:
            logger.error("No data available for backtesting")
            return {}

        # Get common timestamps
        timestamps = None
        for component, df in timeline_data.items():
            if timestamps is None:
                timestamps = df.index
            else:
                timestamps = timestamps.intersection(df.index)

        logger.info(f"Backtesting on {len(timestamps)} time periods")

        # Iterate through timeline
        for i, timestamp in enumerate(timestamps):
            # Get current prices
            current_prices = {}
            for component, df in timeline_data.items():
                if timestamp in df.index:
                    if 'close' in df.columns:
                        current_prices[component] = df.loc[timestamp, 'close']
                    elif 'basket_price' in df.columns:
                        current_prices[component] = df.loc[timestamp, 'basket_price']

            # Update portfolio equity
            self.portfolio.update_equity(current_prices)
            self.equity_curve.append({
                'timestamp': timestamp,
                'equity': self.portfolio.equity,
                'cash': self.portfolio.cash
            })

            # Check stops on open trades
            for trade in self.portfolio.get_open_positions():
                if trade.component in current_prices:
                    self.check_stops(trade, current_prices[trade.component], timestamp)

            # Generate signals every N periods (to reduce computation)
            if i % 5 == 0:  # Every 5 periods
                # Get data up to current point
                current_data = {}
                for component, df in timeline_data.items():
                    current_data[component] = {
                        primary_tf: df[df.index <= timestamp]
                    }

                # Generate signals
                signals = self.strategy.generate_signals(current_data)

                # Process signals
                for signal in signals:
                    if signal.signal_type in ['BUY', 'STRONG_BUY']:
                        # Check if already have position
                        has_position = any(t.component == signal.component and t.direction == 'LONG'
                                         for t in self.portfolio.open_trades)

                        if not has_position:
                            position_size = self.calculate_position_size(
                                signal, self.portfolio.cash
                            )

                            if position_size > 0:
                                # Calculate stop loss and take profit
                                stop_loss = signal.price * (1 - config.DEFAULT_STOP_LOSS)
                                take_profit = signal.price * (1 + config.DEFAULT_TAKE_PROFIT)

                                trade = Trade(
                                    component=signal.component,
                                    entry_time=timestamp,
                                    entry_price=signal.price,
                                    direction='LONG',
                                    size=position_size / signal.price,
                                    stop_loss=stop_loss,
                                    take_profit=take_profit
                                )

                                self.portfolio.open_trade(trade)

                    elif signal.signal_type in ['SELL', 'STRONG_SELL']:
                        # Close any open long positions
                        for trade in self.portfolio.get_open_positions():
                            if (trade.component == signal.component and
                                trade.direction == 'LONG'):
                                self.portfolio.close_trade(
                                    trade, timestamp, signal.price, 'Signal Exit'
                                )

        # Close any remaining open trades
        for trade in self.portfolio.get_open_positions().copy():
            if trade.component in current_prices:
                self.portfolio.close_trade(
                    trade, timestamps[-1], current_prices[trade.component], 'Backtest End'
                )

        # Calculate performance metrics
        results = self.calculate_performance_metrics()

        logger.info(f"Backtest complete. Final equity: ${self.portfolio.equity:,.2f}")

        return results

    def calculate_performance_metrics(self) -> Dict:
        """Calculate comprehensive performance metrics."""
        trades = self.portfolio.closed_trades

        if not trades:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'total_return': 0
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

        # Sharpe ratio (simplified, assuming risk-free rate = 0)
        if not equity_curve_df.empty:
            equity_curve_df['returns'] = equity_curve_df['equity'].pct_change()
            sharpe_ratio = (equity_curve_df['returns'].mean() /
                          equity_curve_df['returns'].std() * np.sqrt(252)) \
                          if equity_curve_df['returns'].std() > 0 else 0
        else:
            sharpe_ratio = 0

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
            'total_commission': sum(t.commission for t in trades)
        }

        return results

    def save_results(self, results: Dict, filename: str = None):
        """
        Save backtest results to file.

        Args:
            results: Results dictionary
            filename: Output filename
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"backtest_results/backtest_{timestamp}.json"

        # Add trade log
        results['trades'] = [t.to_dict() for t in self.portfolio.closed_trades]
        results['equity_curve'] = self.equity_curve

        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        logger.info(f"Results saved to {filename}")

    def print_summary(self, results: Dict):
        """Print backtest summary."""
        print("\n" + "="*60)
        print("BACKTEST RESULTS SUMMARY")
        print("="*60)
        print(f"Initial Capital:    ${results['initial_capital']:,.2f}")
        print(f"Final Equity:       ${results['final_equity']:,.2f}")
        print(f"Total P&L:          ${results['total_pnl']:,.2f}")
        print(f"Total Return:       {results['total_return']:.2f}%")
        print(f"\nTotal Trades:       {results['total_trades']}")
        print(f"Winning Trades:     {results['winning_trades']}")
        print(f"Losing Trades:      {results['losing_trades']}")
        print(f"Win Rate:           {results['win_rate']:.2f}%")
        print(f"\nAverage Win:        ${results['avg_win']:,.2f}")
        print(f"Average Loss:       ${results['avg_loss']:,.2f}")
        print(f"Profit Factor:      {results['profit_factor']:.2f}")
        print(f"\nMax Drawdown:       {results['max_drawdown']:.2f}%")
        print(f"Sharpe Ratio:       {results['sharpe_ratio']:.2f}")
        print(f"Total Commission:   ${results['total_commission']:,.2f}")
        print("="*60 + "\n")


def run_sample_backtest():
    """Run a sample backtest."""
    print("Running sample backtest...")

    backtester = Backtester(initial_capital=100000)

    # Run backtest for last 3 months
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)

    results = backtester.run_backtest(
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d')
    )

    if results:
        backtester.print_summary(results)
        backtester.save_results(results)


if __name__ == '__main__':
    run_sample_backtest()
