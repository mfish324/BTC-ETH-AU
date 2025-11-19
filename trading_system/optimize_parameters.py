"""
Parameter Optimization Tool
Test different parameter combinations to find optimal settings.
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys
import itertools
from typing import Dict, List, Tuple

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import config
from backtest_eod import EODBacktester


class ParameterOptimizer:
    """Optimize strategy parameters through grid search."""

    def __init__(self):
        self.results = []

    def test_parameters(self, params: Dict) -> Dict:
        """
        Test a specific parameter combination.

        Args:
            params: Dictionary of parameters to override

        Returns:
            Backtest results
        """
        # Temporarily override config parameters
        original_values = {}
        for key, value in params.items():
            if hasattr(config, key):
                original_values[key] = getattr(config, key)
                setattr(config, key, value)

        # Run backtest
        try:
            backtester = EODBacktester(initial_capital=100000, lookback_days=365)
            results = backtester.run_backtest()

            # Add parameters to results
            if results:
                results['parameters'] = params.copy()

        except Exception as e:
            print(f"Error testing parameters {params}: {e}")
            results = None
        finally:
            # Restore original values
            for key, value in original_values.items():
                setattr(config, key, value)

        return results

    def grid_search(self, param_grid: Dict[str, List]) -> pd.DataFrame:
        """
        Perform grid search over parameter combinations.

        Args:
            param_grid: Dictionary mapping parameter names to lists of values to test

        Returns:
            DataFrame with results for each combination
        """
        print("\n" + "="*80)
        print("  PARAMETER OPTIMIZATION - GRID SEARCH")
        print("="*80 + "\n")

        # Generate all combinations
        param_names = list(param_grid.keys())
        param_values = [param_grid[name] for name in param_names]
        combinations = list(itertools.product(*param_values))

        print(f"Testing {len(combinations)} parameter combinations...")
        print(f"Parameters: {', '.join(param_names)}\n")

        results = []

        for i, combo in enumerate(combinations, 1):
            params = dict(zip(param_names, combo))

            print(f"[{i}/{len(combinations)}] Testing: {params}")

            result = self.test_parameters(params)

            if result and result.get('total_trades', 0) > 0:
                summary = {
                    'test_num': i,
                    'total_return': result['total_return'],
                    'total_trades': result['total_trades'],
                    'win_rate': result['win_rate'],
                    'profit_factor': result['profit_factor'],
                    'max_drawdown': result['max_drawdown'],
                    'sharpe_ratio': result['sharpe_ratio'],
                    **params
                }
                results.append(summary)

                print(f"   → Return: {result['total_return']:+.2f}% | "
                      f"Win Rate: {result['win_rate']:.1f}% | "
                      f"Profit Factor: {result['profit_factor']:.2f}")
            else:
                print(f"   → No trades executed")

        if not results:
            print("\n❌ No successful backtests. Try different parameter ranges.\n")
            return pd.DataFrame()

        df = pd.DataFrame(results)
        return df

    def analyze_results(self, df: pd.DataFrame):
        """Analyze and display optimization results."""
        if df.empty:
            return

        print("\n" + "="*80)
        print("  OPTIMIZATION RESULTS")
        print("="*80 + "\n")

        # Sort by different metrics
        metrics = [
            ('Total Return', 'total_return', True),
            ('Sharpe Ratio', 'sharpe_ratio', True),
            ('Profit Factor', 'profit_factor', True),
            ('Win Rate', 'win_rate', True),
            ('Max Drawdown', 'max_drawdown', False),  # Lower is better
        ]

        for metric_name, metric_col, ascending in metrics:
            top = df.nlargest(3, metric_col) if ascending else df.nsmallest(3, metric_col)

            print(f"\n📊 TOP 3 BY {metric_name.upper()}:")
            print("-" * 80)

            for idx, row in top.iterrows():
                print(f"\nRank {top.index.get_loc(idx) + 1}:")
                print(f"  Return: {row['total_return']:+.2f}% | "
                      f"Trades: {row['total_trades']:.0f} | "
                      f"Win Rate: {row['win_rate']:.1f}%")
                print(f"  Profit Factor: {row['profit_factor']:.2f} | "
                      f"Max DD: {row['max_drawdown']:.1f}% | "
                      f"Sharpe: {row['sharpe_ratio']:.2f}")

                # Show parameters
                param_cols = [col for col in df.columns if col not in [
                    'test_num', 'total_return', 'total_trades', 'win_rate',
                    'profit_factor', 'max_drawdown', 'sharpe_ratio'
                ]]
                params_str = ', '.join([f"{col}={row[col]}" for col in param_cols])
                print(f"  Parameters: {params_str}")

        # Overall best (balanced score)
        print("\n" + "="*80)
        print("  🏆 RECOMMENDED PARAMETERS (BALANCED SCORE)")
        print("="*80)

        # Calculate composite score
        df['composite_score'] = (
            df['total_return'] * 0.3 +  # 30% weight
            df['sharpe_ratio'] * 20 * 0.2 +  # 20% weight (scaled)
            df['profit_factor'] * 10 * 0.2 +  # 20% weight (scaled)
            df['win_rate'] * 0.1 +  # 10% weight
            -df['max_drawdown'] * 0.2  # 20% weight (negative because lower is better)
        )

        best = df.loc[df['composite_score'].idxmax()]

        print(f"\n✅ Best Overall Configuration:")
        print(f"   Return: {best['total_return']:+.2f}%")
        print(f"   Win Rate: {best['win_rate']:.1f}%")
        print(f"   Profit Factor: {best['profit_factor']:.2f}")
        print(f"   Max Drawdown: {best['max_drawdown']:.1f}%")
        print(f"   Sharpe Ratio: {best['sharpe_ratio']:.2f}")
        print(f"   Total Trades: {best['total_trades']:.0f}")

        print(f"\n📋 Optimal Parameters:")
        param_cols = [col for col in df.columns if col not in [
            'test_num', 'total_return', 'total_trades', 'win_rate',
            'profit_factor', 'max_drawdown', 'sharpe_ratio', 'composite_score'
        ]]

        for col in param_cols:
            print(f"   {col} = {best[col]}")

        print("\n" + "="*80 + "\n")

        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backtest_results/optimization_{timestamp}.csv"
        df.to_csv(filename, index=False)
        print(f"📁 Full results saved to: {filename}\n")


def quick_optimization():
    """Run a quick optimization on key parameters."""
    optimizer = ParameterOptimizer()

    # Define parameter grid - focus on most impactful parameters
    param_grid = {
        'MIN_SIGNAL_CONFIDENCE': [55, 60, 65, 70],  # Signal threshold
        'DEFAULT_POSITION_SIZE': [0.10, 0.15, 0.20],  # Position sizing
        'DEFAULT_STOP_LOSS': [0.05, 0.08, 0.10],  # Stop loss %
    }

    print("\n🔍 QUICK OPTIMIZATION")
    print("Testing combinations of:")
    print("  • Signal Confidence: How strong a signal must be")
    print("  • Position Size: What % of portfolio per trade")
    print("  • Stop Loss: Maximum loss per trade")
    print(f"\nTotal combinations: {len(list(itertools.product(*param_grid.values())))}")

    results_df = optimizer.grid_search(param_grid)
    optimizer.analyze_results(results_df)


def comprehensive_optimization():
    """Run a comprehensive optimization (takes longer)."""
    optimizer = ParameterOptimizer()

    # More comprehensive parameter grid
    param_grid = {
        'MIN_SIGNAL_CONFIDENCE': [55, 60, 65, 70, 75],
        'DEFAULT_POSITION_SIZE': [0.08, 0.12, 0.15, 0.20],
        'DEFAULT_STOP_LOSS': [0.05, 0.07, 0.10, 0.12],
        'DEFAULT_TAKE_PROFIT': [0.15, 0.20, 0.25],
    }

    total_tests = len(list(itertools.product(*param_grid.values())))

    print(f"\n🔬 COMPREHENSIVE OPTIMIZATION")
    print(f"⚠️  Warning: This will run {total_tests} backtests (may take 10-20 minutes)")

    response = input("\nContinue? (y/n): ")
    if response.lower() != 'y':
        print("Cancelled.")
        return

    results_df = optimizer.grid_search(param_grid)
    optimizer.analyze_results(results_df)


def test_single_parameter():
    """Test impact of a single parameter."""
    print("\n" + "="*80)
    print("  SINGLE PARAMETER ANALYSIS")
    print("="*80)

    print("\nAvailable parameters to test:")
    print("  1. MIN_SIGNAL_CONFIDENCE - Signal threshold (current: 60)")
    print("  2. DEFAULT_POSITION_SIZE - Position size (current: 0.10)")
    print("  3. DEFAULT_STOP_LOSS - Stop loss % (current: 0.05)")
    print("  4. DEFAULT_TAKE_PROFIT - Take profit % (current: 0.15)")
    print("  5. MA_FAST - Fast moving average (current: 20)")
    print("  6. RSI_PERIOD - RSI period (current: 14)")

    choice = input("\nSelect parameter (1-6): ")

    param_configs = {
        '1': ('MIN_SIGNAL_CONFIDENCE', [50, 55, 60, 65, 70, 75, 80]),
        '2': ('DEFAULT_POSITION_SIZE', [0.05, 0.08, 0.10, 0.12, 0.15, 0.18, 0.20]),
        '3': ('DEFAULT_STOP_LOSS', [0.03, 0.05, 0.07, 0.10, 0.12, 0.15]),
        '4': ('DEFAULT_TAKE_PROFIT', [0.10, 0.15, 0.20, 0.25, 0.30]),
        '5': ('MA_FAST', [10, 15, 20, 25, 30]),
        '6': ('RSI_PERIOD', [10, 12, 14, 16, 18, 20]),
    }

    if choice not in param_configs:
        print("Invalid choice.")
        return

    param_name, values = param_configs[choice]

    optimizer = ParameterOptimizer()
    results_df = optimizer.grid_search({param_name: values})

    if not results_df.empty:
        # Show how parameter affects performance
        print("\n" + "="*80)
        print(f"  PARAMETER IMPACT: {param_name}")
        print("="*80 + "\n")

        print(f"{'Value':<12} {'Return':<10} {'Trades':<8} {'Win Rate':<10} {'Sharpe':<8}")
        print("-" * 60)

        for _, row in results_df.iterrows():
            print(f"{row[param_name]:<12} {row['total_return']:>+8.2f}% "
                  f"{row['total_trades']:>6.0f}  {row['win_rate']:>8.1f}% "
                  f"{row['sharpe_ratio']:>7.2f}")

        # Find optimal value
        best_idx = results_df['total_return'].idxmax()
        best_value = results_df.loc[best_idx, param_name]

        print(f"\n✅ Optimal {param_name}: {best_value}")
        print(f"   Return: {results_df.loc[best_idx, 'total_return']:+.2f}%")


def main():
    """Main menu for parameter optimization."""
    print("\n" + "="*80)
    print("  PARAMETER OPTIMIZATION TOOL")
    print("="*80)

    print("\n📊 Current Configuration Performance:")
    print("   Return: +2.46% | Win Rate: 52.38% | Profit Factor: 1.53")
    print("   Max Drawdown: -29.74% | Sharpe: 0.34")

    print("\n🎯 Optimization Goals:")
    print("   1. Increase total return")
    print("   2. Reduce maximum drawdown")
    print("   3. Improve Sharpe ratio (risk-adjusted returns)")
    print("   4. Maintain or improve win rate")

    print("\n" + "="*80)
    print("\nSelect optimization mode:")
    print("  1. Quick Optimization (3-5 minutes, ~36 tests)")
    print("  2. Comprehensive Optimization (15-20 minutes, ~240 tests)")
    print("  3. Single Parameter Analysis (1-2 minutes)")
    print("  4. Show Parameter Explanations")
    print("  5. Exit")

    choice = input("\nYour choice (1-5): ")

    if choice == '1':
        quick_optimization()
    elif choice == '2':
        comprehensive_optimization()
    elif choice == '3':
        test_single_parameter()
    elif choice == '4':
        show_parameter_guide()
    elif choice == '5':
        print("\nExiting...\n")
    else:
        print("Invalid choice.")


def show_parameter_guide():
    """Show detailed explanation of each parameter."""
    print("\n" + "="*80)
    print("  PARAMETER GUIDE")
    print("="*80)

    params = [
        ("MIN_SIGNAL_CONFIDENCE", "60", "Signal Threshold",
         "Minimum confidence (0-100%) required to generate a signal.\n"
         "   Higher = Fewer but stronger signals\n"
         "   Lower = More signals but potentially weaker\n"
         "   Recommendation: 60-70 for balanced approach"),

        ("DEFAULT_POSITION_SIZE", "0.10", "Position Sizing",
         "Percentage of portfolio to allocate per trade (0.0-1.0).\n"
         "   Higher = Larger positions, more risk/reward\n"
         "   Lower = Smaller positions, less risk\n"
         "   Recommendation: 0.10-0.15 (10-15%)"),

        ("DEFAULT_STOP_LOSS", "0.05", "Stop Loss",
         "Maximum loss per trade as percentage (0.0-1.0).\n"
         "   Higher = Looser stop, more room for volatility\n"
         "   Lower = Tighter stop, less max loss but more stop-outs\n"
         "   Recommendation: 0.05-0.08 (5-8%)"),

        ("DEFAULT_TAKE_PROFIT", "0.15", "Take Profit",
         "Target profit per trade as percentage (0.0-1.0).\n"
         "   Higher = Larger targets, fewer wins but bigger\n"
         "   Lower = Smaller targets, more wins but smaller\n"
         "   Recommendation: 0.15-0.20 (15-20%)"),

        ("MA_FAST", "20", "Fast Moving Average",
         "Period for fast moving average (days).\n"
         "   Lower = More responsive to price changes\n"
         "   Higher = Smoother, less noise\n"
         "   Recommendation: 15-25"),

        ("MA_SLOW", "200", "Slow Moving Average",
         "Period for slow moving average (days).\n"
         "   Lower = More signals\n"
         "   Higher = Only long-term trends\n"
         "   Recommendation: 150-200"),

        ("RSI_PERIOD", "14", "RSI Period",
         "Lookback period for RSI calculation.\n"
         "   Lower = More sensitive\n"
         "   Higher = Smoother\n"
         "   Recommendation: 12-16"),

        ("RSI_OVERBOUGHT", "70", "RSI Overbought Level",
         "RSI level considered overbought.\n"
         "   Higher = Fewer overbought signals\n"
         "   Lower = More overbought signals\n"
         "   Recommendation: 65-75"),

        ("RSI_OVERSOLD", "30", "RSI Oversold Level",
         "RSI level considered oversold.\n"
         "   Higher = More oversold signals\n"
         "   Lower = Fewer oversold signals\n"
         "   Recommendation: 25-35"),
    ]

    for param, current, name, description in params:
        print(f"\n📌 {name} ({param})")
        print(f"   Current value: {current}")
        print(f"   {description}")

    print("\n" + "="*80)
    print("\n💡 Tips for Optimization:")
    print("   • Start with quick optimization to test major parameters")
    print("   • Focus on reducing drawdown if it's too high (>25%)")
    print("   • Aim for Sharpe ratio > 1.0 for good risk-adjusted returns")
    print("   • Win rate of 50-60% is good for systematic trading")
    print("   • Profit factor > 1.5 indicates profitable edge")
    print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nOptimization cancelled.\n")
    except Exception as e:
        print(f"\nError: {e}\n")
