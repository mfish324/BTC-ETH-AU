"""
Results Viewer
View backtests, signals, and portfolio performance.
"""

import json
import os
from datetime import datetime
from typing import List, Dict
import glob

def print_header(text):
    """Print formatted header."""
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80 + "\n")

def view_backtest_results():
    """View backtest results."""
    print_header("Backtest Results")

    # Find backtest result files
    result_files = glob.glob("backtest_results/backtest_*.json")

    if not result_files:
        print("No backtest results found.")
        print("Run: python backtester.py")
        return

    # Sort by timestamp (newest first)
    result_files.sort(reverse=True)

    print(f"Found {len(result_files)} backtest(s):\n")

    for i, filepath in enumerate(result_files[:5], 1):  # Show last 5
        filename = os.path.basename(filepath)
        timestamp_str = filename.replace('backtest_', '').replace('.json', '')

        try:
            timestamp = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
            print(f"{i}. {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        except:
            print(f"{i}. {filename}")

    # Ask user which one to view
    try:
        choice = input("\nSelect backtest to view (1-5, or Enter for latest): ")
        if not choice:
            choice = 1
        else:
            choice = int(choice)

        if choice < 1 or choice > len(result_files):
            print("Invalid choice.")
            return

        filepath = result_files[choice - 1]

        # Load and display results
        with open(filepath, 'r') as f:
            results = json.load(f)

        print_backtest_summary(results)

        # Ask if user wants to see trades
        show_trades = input("\nShow individual trades? (y/n): ").lower() == 'y'
        if show_trades and 'trades' in results:
            print_trades(results['trades'])

    except ValueError:
        print("Invalid input.")
    except Exception as e:
        print(f"Error loading results: {e}")

def print_backtest_summary(results: Dict):
    """Print backtest summary."""
    print_header("Backtest Summary")

    print(f"Initial Capital:    ${results.get('initial_capital', 0):,.2f}")
    print(f"Final Equity:       ${results.get('final_equity', 0):,.2f}")
    print(f"Total P&L:          ${results.get('total_pnl', 0):,.2f}")

    total_return = results.get('total_return', 0)
    color = '\033[92m' if total_return >= 0 else '\033[91m'  # Green/Red
    print(f"Total Return:       {color}{total_return:+.2f}%\033[0m")

    print(f"\nTotal Trades:       {results.get('total_trades', 0)}")
    print(f"Winning Trades:     {results.get('winning_trades', 0)}")
    print(f"Losing Trades:      {results.get('losing_trades', 0)}")

    win_rate = results.get('win_rate', 0)
    color = '\033[92m' if win_rate >= 50 else '\033[91m'
    print(f"Win Rate:           {color}{win_rate:.2f}%\033[0m")

    print(f"\nAverage Win:        ${results.get('avg_win', 0):,.2f}")
    print(f"Average Loss:       ${results.get('avg_loss', 0):,.2f}")

    profit_factor = results.get('profit_factor', 0)
    color = '\033[92m' if profit_factor >= 1.5 else '\033[91m'
    print(f"Profit Factor:      {color}{profit_factor:.2f}\033[0m")

    print(f"\nMax Drawdown:       {results.get('max_drawdown', 0):.2f}%")

    sharpe = results.get('sharpe_ratio', 0)
    color = '\033[92m' if sharpe >= 1.0 else '\033[91m'
    print(f"Sharpe Ratio:       {color}{sharpe:.2f}\033[0m")

    print(f"\nTotal Commission:   ${results.get('total_commission', 0):,.2f}")

def print_trades(trades: List[Dict]):
    """Print individual trades."""
    print_header("Individual Trades")

    print(f"{'#':<5} {'Component':<12} {'Direction':<6} {'Entry Price':<12} "
          f"{'Exit Price':<12} {'P&L':<12} {'Exit Reason':<15}")
    print("-" * 80)

    for i, trade in enumerate(trades[-20:], 1):  # Show last 20 trades
        pnl = trade.get('pnl', 0)
        pnl_pct = trade.get('pnl_pct', 0)

        color = '\033[92m' if pnl >= 0 else '\033[91m'

        print(f"{i:<5} {trade.get('component', ''):<12} {trade.get('direction', ''):<6} "
              f"${trade.get('entry_price', 0):<11,.2f} ${trade.get('exit_price', 0):<11,.2f} "
              f"{color}${pnl:<11,.2f}\033[0m {trade.get('exit_reason', ''):<15}")

def view_recent_signals():
    """View recent trading signals."""
    print_header("Recent Trading Signals")

    log_file = "logs/signals.log"

    if not os.path.exists(log_file):
        print("No signals logged yet.")
        print("Run: python main.py --once")
        return

    # Read last N lines
    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()

        if not lines:
            print("No signals logged yet.")
            return

        print(f"Last {min(20, len(lines))} signals:\n")
        print(f"{'Timestamp':<20} {'Component':<12} {'Signal':<12} {'Confidence':<12} {'Price':<12}")
        print("-" * 80)

        for line in lines[-20:]:
            print(line.strip())

    except Exception as e:
        print(f"Error reading signal log: {e}")

def view_portfolio_state():
    """View latest portfolio state."""
    print_header("Portfolio State")

    # Find latest portfolio state file
    state_files = glob.glob("logs/portfolio_state_*.json")

    if not state_files:
        print("No portfolio state found.")
        print("Run the system in paper trading mode first.")
        return

    # Get latest file
    state_files.sort(reverse=True)
    latest_file = state_files[0]

    try:
        with open(latest_file, 'r') as f:
            portfolio = json.load(f)

        filename = os.path.basename(latest_file)
        timestamp_str = filename.replace('portfolio_state_', '').replace('.json', '')
        timestamp = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')

        print(f"Last Updated: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n")

        initial = portfolio.get('initial_capital', 0)
        final = portfolio.get('final_equity', 0)
        pnl = portfolio.get('total_pnl', 0)
        pnl_pct = (final - initial) / initial * 100 if initial > 0 else 0

        print(f"Initial Capital:    ${initial:,.2f}")
        print(f"Current Equity:     ${final:,.2f}")

        color = '\033[92m' if pnl >= 0 else '\033[91m'
        print(f"Total P&L:          {color}${pnl:+,.2f} ({pnl_pct:+.2f}%)\033[0m")

        open_trades = portfolio.get('open_trades', [])
        closed_trades = portfolio.get('closed_trades', [])

        print(f"\nOpen Positions:     {len(open_trades)}")
        print(f"Closed Trades:      {len(closed_trades)}")

        if closed_trades:
            winning = sum(1 for t in closed_trades if t.get('pnl', 0) > 0)
            win_rate = winning / len(closed_trades) * 100
            color = '\033[92m' if win_rate >= 50 else '\033[91m'
            print(f"Win Rate:           {color}{win_rate:.2f}%\033[0m")

        # Show open positions
        if open_trades:
            print("\n" + "-" * 80)
            print("Open Positions:")
            print("-" * 80)

            for i, trade in enumerate(open_trades, 1):
                entry_time = datetime.fromisoformat(trade['entry_time'])
                print(f"\n{i}. {trade['component'].upper()}")
                print(f"   Entry: ${trade['entry_price']:,.2f} @ {entry_time.strftime('%Y-%m-%d %H:%M')}")
                print(f"   Direction: {trade['direction']}")
                print(f"   Size: {trade['size']:.4f}")
                if trade.get('stop_loss'):
                    print(f"   Stop Loss: ${trade['stop_loss']:,.2f}")
                if trade.get('take_profit'):
                    print(f"   Take Profit: ${trade['take_profit']:,.2f}")

    except Exception as e:
        print(f"Error reading portfolio state: {e}")

def view_database_stats():
    """View database statistics."""
    print_header("Database Statistics")

    import sqlite3
    import config

    if not os.path.exists(config.DATABASE_PATH):
        print("Database not found.")
        return

    try:
        conn = sqlite3.connect(config.DATABASE_PATH)
        cursor = conn.cursor()

        # Get data counts
        cursor.execute("SELECT ticker, timeframe, COUNT(*) FROM price_data GROUP BY ticker, timeframe")
        results = cursor.fetchall()

        if not results:
            print("No data in database yet.")
            conn.close()
            return

        print(f"{'Ticker':<15} {'Timeframe':<12} {'Records':<12}")
        print("-" * 40)

        for ticker, timeframe, count in results:
            print(f"{ticker:<15} {timeframe:<12} {count:<12,}")

        # Get date range
        cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM price_data")
        min_ts, max_ts = cursor.fetchone()

        if min_ts and max_ts:
            min_date = datetime.fromtimestamp(min_ts / 1000)
            max_date = datetime.fromtimestamp(max_ts / 1000)

            print(f"\nDate Range: {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}")

        conn.close()

    except Exception as e:
        print(f"Error reading database: {e}")

def main_menu():
    """Display main menu."""
    while True:
        print_header("Trading System - Results Viewer")

        print("1. View Backtest Results")
        print("2. View Recent Signals")
        print("3. View Portfolio State")
        print("4. View Database Statistics")
        print("5. Exit")

        choice = input("\nSelect option (1-5): ")

        if choice == '1':
            view_backtest_results()
        elif choice == '2':
            view_recent_signals()
        elif choice == '3':
            view_portfolio_state()
        elif choice == '4':
            view_database_stats()
        elif choice == '5':
            print("\nGoodbye!")
            break
        else:
            print("Invalid choice. Please select 1-5.")

        input("\nPress Enter to continue...")

if __name__ == '__main__':
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\nError: {e}")
