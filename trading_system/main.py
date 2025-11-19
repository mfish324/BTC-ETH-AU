"""
Main Trading System
Real-time monitoring and automated signal generation.
"""

import time
import logging
from datetime import datetime
from typing import Dict, List, Tuple
import sys
import os
import json
from colorama import init, Fore, Back, Style

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import config
from data_fetcher import PolygonDataFetcher
from strategy import TradingStrategy, Signal
from backtester import Portfolio, Trade

# Initialize colorama for cross-platform color support
init(autoreset=True)

# Configure logging
os.makedirs(config.LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO if config.VERBOSE_LOGGING else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.ERROR_LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class SignalLogger:
    """Handles logging of trading signals."""

    def __init__(self):
        self.signal_handler = logging.FileHandler(config.SIGNAL_LOG_FILE)
        self.signal_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        self.signal_handler.setFormatter(formatter)

        self.signal_logger = logging.getLogger('signals')
        self.signal_logger.setLevel(logging.INFO)
        self.signal_logger.addHandler(self.signal_handler)

    def log_signal(self, signal: Signal):
        """Log a trading signal."""
        self.signal_logger.info(
            f"{signal.component} | {signal.signal_type} | "
            f"Confidence: {signal.confidence:.1f}% | "
            f"Price: ${signal.price:.2f} | "
            f"Timeframe: {signal.timeframe}"
        )


class TradingSystemUI:
    """Handles console UI with color-coded output."""

    @staticmethod
    def print_header():
        """Print system header."""
        if config.ENABLE_COLOR_OUTPUT:
            print(Fore.CYAN + Style.BRIGHT + "\n" + "="*80)
            print(Fore.CYAN + Style.BRIGHT + "  AUTOMATED TRADING SYSTEM - Multi-Asset Strategy Monitor")
            print(Fore.CYAN + Style.BRIGHT + "  Components: Gold | Bitcoin | Ethereum | Altcoin Basket")
            print(Fore.CYAN + Style.BRIGHT + "="*80 + "\n")
        else:
            print("\n" + "="*80)
            print("  AUTOMATED TRADING SYSTEM - Multi-Asset Strategy Monitor")
            print("  Components: Gold | Bitcoin | Ethereum | Altcoin Basket")
            print("="*80 + "\n")

    @staticmethod
    def print_signal(signal: Signal):
        """Print a color-coded signal."""
        if not config.ENABLE_COLOR_OUTPUT:
            print(f"[{signal.timestamp.strftime('%H:%M:%S')}] {signal.component.upper()} - "
                  f"{signal.signal_type} (Confidence: {signal.confidence:.1f}%) @ ${signal.price:.2f}")
            return

        # Color coding based on signal type
        if signal.signal_type == 'STRONG_BUY':
            color = Fore.GREEN + Style.BRIGHT
            icon = "▲▲"
        elif signal.signal_type == 'BUY':
            color = Fore.GREEN
            icon = "▲ "
        elif signal.signal_type == 'STRONG_SELL':
            color = Fore.RED + Style.BRIGHT
            icon = "▼▼"
        elif signal.signal_type == 'SELL':
            color = Fore.RED
            icon = "▼ "
        else:
            color = Fore.YELLOW
            icon = "◆ "

        print(color + f"{icon} [{signal.timestamp.strftime('%H:%M:%S')}] "
              f"{signal.component.upper():15} | {signal.signal_type:12} | "
              f"Confidence: {signal.confidence:5.1f}% | Price: ${signal.price:10,.2f}")

    @staticmethod
    def print_signals_summary(signals: List[Signal]):
        """Print summary of all signals."""
        if not signals:
            if config.ENABLE_COLOR_OUTPUT:
                print(Fore.YELLOW + "No signals generated in this cycle.\n")
            else:
                print("No signals generated in this cycle.\n")
            return

        print("\n" + "-"*80)
        print(f"SIGNALS GENERATED: {len(signals)}")
        print("-"*80)

        for signal in signals:
            TradingSystemUI.print_signal(signal)

        # Print top reasons
        print("\nKey Reasons:")
        for signal in signals[:3]:  # Top 3 signals
            print(f"\n{signal.component.upper()} ({signal.signal_type}):")
            for reason in signal.reasons[:3]:
                print(f"  • {reason}")

        print("-"*80 + "\n")

    @staticmethod
    def print_portfolio_status(portfolio: Portfolio):
        """Print portfolio status."""
        if config.ENABLE_COLOR_OUTPUT:
            print(Fore.CYAN + "\nPORTFOLIO STATUS:")
            print(Fore.CYAN + "-"*40)
        else:
            print("\nPORTFOLIO STATUS:")
            print("-"*40)

        total_pnl = portfolio.get_total_pnl()
        pnl_pct = (portfolio.equity - portfolio.initial_capital) / portfolio.initial_capital * 100

        # Color code P&L
        if config.ENABLE_COLOR_OUTPUT:
            pnl_color = Fore.GREEN if total_pnl >= 0 else Fore.RED
            print(f"Equity:        ${portfolio.equity:,.2f}")
            print(f"Cash:          ${portfolio.cash:,.2f}")
            print(pnl_color + f"Total P&L:     ${total_pnl:,.2f} ({pnl_pct:+.2f}%)")
        else:
            print(f"Equity:        ${portfolio.equity:,.2f}")
            print(f"Cash:          ${portfolio.cash:,.2f}")
            print(f"Total P&L:     ${total_pnl:,.2f} ({pnl_pct:+.2f}%)")

        print(f"Open Positions: {len(portfolio.open_trades)}")
        print(f"Closed Trades:  {len(portfolio.closed_trades)}")

        if portfolio.closed_trades:
            winning_trades = sum(1 for t in portfolio.closed_trades if t.pnl > 0)
            win_rate = winning_trades / len(portfolio.closed_trades) * 100
            print(f"Win Rate:       {win_rate:.1f}%")

        print("-"*40 + "\n")

    @staticmethod
    def print_market_overview(data_summary: Dict):
        """Print current market overview."""
        if config.ENABLE_COLOR_OUTPUT:
            print(Fore.MAGENTA + "\nMARKET OVERVIEW:")
            print(Fore.MAGENTA + "-"*80)
        else:
            print("\nMARKET OVERVIEW:")
            print("-"*80)

        for component, summary in data_summary.items():
            if not summary:
                continue

            trend_color = Fore.GREEN if summary.get('trend') == 'uptrend' else \
                         Fore.RED if summary.get('trend') == 'downtrend' else Fore.YELLOW

            if config.ENABLE_COLOR_OUTPUT:
                print(f"{component.upper():15} | Price: ${summary.get('current_price', 0):10,.2f} | " +
                      trend_color + f"Trend: {summary.get('trend', 'N/A'):13}" + Fore.MAGENTA +
                      f" | RSI: {summary.get('rsi', 0):5.1f}")
            else:
                print(f"{component.upper():15} | Price: ${summary.get('current_price', 0):10,.2f} | "
                      f"Trend: {summary.get('trend', 'N/A'):13} | RSI: {summary.get('rsi', 0):5.1f}")

        print("-"*80 + "\n")


class TradingSystem:
    """Main trading system coordinator."""

    def __init__(self, paper_trading: bool = True):
        """
        Initialize trading system.

        Args:
            paper_trading: Enable paper trading mode
        """
        self.paper_trading = paper_trading
        self.fetcher = PolygonDataFetcher()
        self.strategy = TradingStrategy()
        self.signal_logger = SignalLogger()
        self.ui = TradingSystemUI()

        # Initialize portfolio if paper trading
        if self.paper_trading:
            self.portfolio = Portfolio(config.PAPER_TRADING_INITIAL_BALANCE)
        else:
            self.portfolio = None

        self.running = False
        self.cycle_count = 0

    def fetch_latest_data(self) -> Dict:
        """Fetch latest market data for all components."""
        try:
            logger.info("Fetching latest market data...")
            all_data = self.fetcher.fetch_all_components(
                timeframes=config.TIMEFRAMES,
                lookback_days=config.DATA_LOOKBACK_DAYS
            )
            return all_data
        except Exception as e:
            logger.error(f"Error fetching data: {e}")
            return {}

    def analyze_market(self, all_data: Dict) -> Tuple[List[Signal], Dict]:
        """
        Analyze market and generate signals.

        Args:
            all_data: Market data for all components

        Returns:
            Tuple of (signals, market summaries)
        """
        try:
            # Generate signals
            signals = self.strategy.generate_signals(all_data)

            # Get market summaries
            market_summaries = {}
            primary_tf = config.PRIMARY_TIMEFRAME

            for component, tf_data in all_data.items():
                if primary_tf in tf_data:
                    df = tf_data[primary_tf]
                    if not df.empty:
                        summary = self.strategy.analyzer.get_market_summary(df)
                        market_summaries[component] = summary

            # Filter high confidence signals
            high_conf_signals = self.strategy.filter_high_confidence_signals(signals)

            return signals, market_summaries

        except Exception as e:
            logger.error(f"Error analyzing market: {e}")
            return [], {}

    def process_signals(self, signals: List[Signal]):
        """
        Process signals and execute trades if in paper trading mode.

        Args:
            signals: List of trading signals
        """
        if not self.paper_trading or not signals:
            return

        # Filter for primary timeframe signals
        primary_signals = [s for s in signals if s.timeframe == config.PRIMARY_TIMEFRAME]

        for signal in primary_signals:
            if signal.signal_type in ['BUY', 'STRONG_BUY']:
                # Check if already have position
                has_position = any(t.component == signal.component and t.direction == 'LONG'
                                 for t in self.portfolio.open_trades)

                if not has_position and signal.confidence >= config.MIN_SIGNAL_CONFIDENCE:
                    # Calculate position size
                    position_value = self.portfolio.cash * config.DEFAULT_POSITION_SIZE
                    position_value *= (signal.confidence / 100)  # Scale by confidence

                    if position_value > 0:
                        # Create trade
                        stop_loss = signal.price * (1 - config.DEFAULT_STOP_LOSS)
                        take_profit = signal.price * (1 + config.DEFAULT_TAKE_PROFIT)

                        trade = Trade(
                            component=signal.component,
                            entry_time=signal.timestamp,
                            entry_price=signal.price,
                            direction='LONG',
                            size=position_value / signal.price,
                            stop_loss=stop_loss,
                            take_profit=take_profit
                        )

                        if self.portfolio.open_trade(trade):
                            logger.info(f"Paper trade opened: {trade.component} @ ${trade.entry_price:.2f}")

            elif signal.signal_type in ['SELL', 'STRONG_SELL']:
                # Close any open long positions
                for trade in self.portfolio.get_open_positions().copy():
                    if trade.component == signal.component and trade.direction == 'LONG':
                        self.portfolio.close_trade(
                            trade, signal.timestamp, signal.price, 'Signal Exit'
                        )

    def run_cycle(self):
        """Run one analysis cycle."""
        self.cycle_count += 1

        print(f"\n{'='*80}")
        print(f"Cycle #{self.cycle_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}\n")

        # Fetch data
        all_data = self.fetch_latest_data()

        if not all_data:
            logger.warning("No data fetched, skipping cycle")
            return

        # Analyze market
        signals, market_summaries = self.analyze_market(all_data)

        # Display market overview
        self.ui.print_market_overview(market_summaries)

        # Display signals
        self.ui.print_signals_summary(signals)

        # Log signals
        for signal in signals:
            self.signal_logger.log_signal(signal)

        # Process signals if paper trading
        if self.paper_trading:
            self.process_signals(signals)

            # Update portfolio with current prices
            current_prices = {}
            primary_tf = config.PRIMARY_TIMEFRAME
            for component, tf_data in all_data.items():
                if primary_tf in tf_data:
                    df = tf_data[primary_tf]
                    if not df.empty:
                        if 'close' in df.columns:
                            current_prices[component] = df['close'].iloc[-1]
                        elif 'basket_price' in df.columns:
                            current_prices[component] = df['basket_price'].iloc[-1]

            self.portfolio.update_equity(current_prices)
            self.ui.print_portfolio_status(self.portfolio)

    def start(self):
        """Start the trading system."""
        logger.info("Starting trading system...")

        # Validate configuration
        try:
            config.validate_config()
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            return

        self.ui.print_header()

        if self.paper_trading:
            print(Fore.YELLOW + Style.BRIGHT + "⚠ PAPER TRADING MODE ENABLED\n")
        else:
            print(Fore.RED + Style.BRIGHT + "⚠ LIVE TRADING MODE - USE WITH CAUTION\n")

        self.running = True

        try:
            while self.running:
                try:
                    self.run_cycle()

                    # Wait for next cycle
                    print(f"Next cycle in {config.UPDATE_INTERVAL} seconds...\n")
                    time.sleep(config.UPDATE_INTERVAL)

                except KeyboardInterrupt:
                    logger.info("Keyboard interrupt received")
                    break
                except Exception as e:
                    logger.error(f"Error in cycle: {e}", exc_info=True)
                    time.sleep(60)  # Wait 1 minute before retrying

        finally:
            self.stop()

    def stop(self):
        """Stop the trading system."""
        logger.info("Stopping trading system...")
        self.running = False

        if self.paper_trading and self.portfolio:
            print("\n" + "="*80)
            print("FINAL PORTFOLIO STATUS")
            print("="*80)
            self.ui.print_portfolio_status(self.portfolio)

            # Save portfolio state
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{config.LOG_DIR}/portfolio_state_{timestamp}.json"

            portfolio_state = {
                'initial_capital': self.portfolio.initial_capital,
                'final_equity': self.portfolio.equity,
                'total_pnl': self.portfolio.get_total_pnl(),
                'open_trades': [t.to_dict() for t in self.portfolio.open_trades],
                'closed_trades': [t.to_dict() for t in self.portfolio.closed_trades]
            }

            with open(filename, 'w') as f:
                json.dump(portfolio_state, f, indent=2, default=str)

            logger.info(f"Portfolio state saved to {filename}")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Automated Trading System')
    parser.add_argument('--live', action='store_true',
                       help='Enable live trading (default: paper trading)')
    parser.add_argument('--once', action='store_true',
                       help='Run only one cycle and exit')

    args = parser.parse_args()

    # Initialize system
    system = TradingSystem(paper_trading=not args.live)

    if args.once:
        # Run single cycle
        system.ui.print_header()
        system.run_cycle()
    else:
        # Run continuous monitoring
        system.start()


if __name__ == '__main__':
    main()
