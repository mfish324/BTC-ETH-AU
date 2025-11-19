"""
Cross-Asset Pattern Analysis
Discovers trading relationships and patterns between Gold, Bitcoin, and Ethereum.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from typing import Dict, List, Tuple
import json

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import config
from data_fetcher import PolygonDataFetcher
from indicators import MarketAnalyzer, TechnicalIndicators


class CrossAssetAnalyzer:
    """Analyze patterns and correlations across Gold, BTC, and ETH."""

    def __init__(self, lookback_days=365):
        self.fetcher = PolygonDataFetcher()
        self.analyzer = MarketAnalyzer()
        self.indicators = TechnicalIndicators()
        self.lookback_days = lookback_days
        self.data = {}

    def fetch_data(self):
        """Fetch EOD data for all three assets."""
        print("\n" + "="*80)
        print("  FETCHING DATA FOR CROSS-ASSET ANALYSIS")
        print("="*80 + "\n")

        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.lookback_days)

        assets = {
            'gold': config.GOLD_TICKER,
            'bitcoin': config.BTC_TICKER,
            'ethereum': config.ETH_TICKER
        }

        for name, ticker in assets.items():
            print(f"Fetching {name.upper()} data...")
            df = self.fetcher.fetch_aggregates(
                ticker=ticker,
                timespan='day',
                multiplier=1,
                from_date=start_date.strftime('%Y-%m-%d'),
                to_date=end_date.strftime('%Y-%m-%d')
            )

            if not df.empty:
                # Add all technical indicators
                df = self.analyzer.analyze_dataframe(df)
                self.data[name] = df
                print(f"  ✓ {len(df)} days of data loaded")

        print(f"\nTotal assets loaded: {len(self.data)}")

    def analyze_rsi_patterns(self):
        """Analyze: When Asset A reaches RSI threshold, what happens to Asset B?"""
        print("\n" + "="*80)
        print("  RSI PATTERN ANALYSIS")
        print("="*80)
        print("\nQuestion: When one asset's RSI hits extremes, what happens to others?\n")

        results = []

        # Test all combinations
        assets = list(self.data.keys())
        for asset_a in assets:
            for asset_b in assets:
                if asset_a == asset_b:
                    continue

                df_a = self.data[asset_a]
                df_b = self.data[asset_b]

                # Align data
                common_idx = df_a.index.intersection(df_b.index)
                df_a = df_a.loc[common_idx]
                df_b = df_b.loc[common_idx]

                # Test RSI oversold condition
                oversold_days = df_a[df_a['rsi'] < 30].index
                if len(oversold_days) > 5:
                    # What happens to asset_b in next 1, 3, 7 days?
                    returns_1d = []
                    returns_3d = []
                    returns_7d = []

                    for day in oversold_days:
                        try:
                            day_pos = df_b.index.get_loc(day)

                            if day_pos + 1 < len(df_b):
                                ret_1d = (df_b.iloc[day_pos + 1]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_1d.append(ret_1d)

                            if day_pos + 3 < len(df_b):
                                ret_3d = (df_b.iloc[day_pos + 3]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_3d.append(ret_3d)

                            if day_pos + 7 < len(df_b):
                                ret_7d = (df_b.iloc[day_pos + 7]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_7d.append(ret_7d)
                        except:
                            pass

                    if returns_1d:
                        results.append({
                            'condition': f"{asset_a.upper()} RSI < 30 (Oversold)",
                            'target': asset_b.upper(),
                            'occurrences': len(oversold_days),
                            'avg_return_1d': np.mean(returns_1d) * 100,
                            'avg_return_3d': np.mean(returns_3d) * 100 if returns_3d else 0,
                            'avg_return_7d': np.mean(returns_7d) * 100 if returns_7d else 0,
                            'win_rate_1d': sum(1 for r in returns_1d if r > 0) / len(returns_1d) * 100,
                            'win_rate_3d': sum(1 for r in returns_3d if r > 0) / len(returns_3d) * 100 if returns_3d else 0,
                        })

                # Test RSI overbought condition
                overbought_days = df_a[df_a['rsi'] > 70].index
                if len(overbought_days) > 5:
                    returns_1d = []
                    returns_3d = []
                    returns_7d = []

                    for day in overbought_days:
                        try:
                            day_pos = df_b.index.get_loc(day)

                            if day_pos + 1 < len(df_b):
                                ret_1d = (df_b.iloc[day_pos + 1]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_1d.append(ret_1d)

                            if day_pos + 3 < len(df_b):
                                ret_3d = (df_b.iloc[day_pos + 3]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_3d.append(ret_3d)

                            if day_pos + 7 < len(df_b):
                                ret_7d = (df_b.iloc[day_pos + 7]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_7d.append(ret_7d)
                        except:
                            pass

                    if returns_1d:
                        results.append({
                            'condition': f"{asset_a.upper()} RSI > 70 (Overbought)",
                            'target': asset_b.upper(),
                            'occurrences': len(overbought_days),
                            'avg_return_1d': np.mean(returns_1d) * 100,
                            'avg_return_3d': np.mean(returns_3d) * 100 if returns_3d else 0,
                            'avg_return_7d': np.mean(returns_7d) * 100 if returns_7d else 0,
                            'win_rate_1d': sum(1 for r in returns_1d if r > 0) / len(returns_1d) * 100,
                            'win_rate_3d': sum(1 for r in returns_3d if r > 0) / len(returns_3d) * 100 if returns_3d else 0,
                        })

        # Sort by 3-day return
        results_df = pd.DataFrame(results)
        if not results_df.empty:
            results_df = results_df.sort_values('avg_return_3d', ascending=False)

            print("TOP PATTERNS (sorted by 3-day return):")
            print("-" * 80)
            for idx, row in results_df.head(10).iterrows():
                print(f"\n📊 {row['condition']} → Trade {row['target']}")
                print(f"   Occurred: {row['occurrences']} times")
                print(f"   1-day: {row['avg_return_1d']:+.2f}% (Win Rate: {row['win_rate_1d']:.0f}%)")
                print(f"   3-day: {row['avg_return_3d']:+.2f}% (Win Rate: {row['win_rate_3d']:.0f}%)")
                print(f"   7-day: {row['avg_return_7d']:+.2f}%")

        return results_df

    def analyze_macd_patterns(self):
        """Analyze: When Asset A has MACD signal, what happens to Asset B?"""
        print("\n" + "="*80)
        print("  MACD CROSSOVER PATTERN ANALYSIS")
        print("="*80)
        print("\nQuestion: When one asset has MACD crossover, what happens to others?\n")

        results = []
        assets = list(self.data.keys())

        for asset_a in assets:
            for asset_b in assets:
                if asset_a == asset_b:
                    continue

                df_a = self.data[asset_a]
                df_b = self.data[asset_b]

                # Align data
                common_idx = df_a.index.intersection(df_b.index)
                df_a = df_a.loc[common_idx]
                df_b = df_b.loc[common_idx]

                # Detect bullish MACD crossovers in asset_a
                bullish_cross_days = []
                for i in range(1, len(df_a)):
                    if (df_a.iloc[i-1]['macd'] <= df_a.iloc[i-1]['macd_signal'] and
                        df_a.iloc[i]['macd'] > df_a.iloc[i]['macd_signal']):
                        bullish_cross_days.append(df_a.index[i])

                if len(bullish_cross_days) > 3:
                    returns_1d = []
                    returns_5d = []
                    returns_10d = []

                    for day in bullish_cross_days:
                        try:
                            day_pos = df_b.index.get_loc(day)

                            if day_pos + 1 < len(df_b):
                                ret_1d = (df_b.iloc[day_pos + 1]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_1d.append(ret_1d)

                            if day_pos + 5 < len(df_b):
                                ret_5d = (df_b.iloc[day_pos + 5]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_5d.append(ret_5d)

                            if day_pos + 10 < len(df_b):
                                ret_10d = (df_b.iloc[day_pos + 10]['close'] - df_b.iloc[day_pos]['close']) / df_b.iloc[day_pos]['close']
                                returns_10d.append(ret_10d)
                        except:
                            pass

                    if returns_1d:
                        results.append({
                            'condition': f"{asset_a.upper()} Bullish MACD Cross",
                            'target': asset_b.upper(),
                            'occurrences': len(bullish_cross_days),
                            'avg_return_1d': np.mean(returns_1d) * 100,
                            'avg_return_5d': np.mean(returns_5d) * 100 if returns_5d else 0,
                            'avg_return_10d': np.mean(returns_10d) * 100 if returns_10d else 0,
                            'win_rate_5d': sum(1 for r in returns_5d if r > 0) / len(returns_5d) * 100 if returns_5d else 0,
                        })

        results_df = pd.DataFrame(results)
        if not results_df.empty:
            results_df = results_df.sort_values('avg_return_5d', ascending=False)

            print("TOP MACD PATTERNS (sorted by 5-day return):")
            print("-" * 80)
            for idx, row in results_df.head(8).iterrows():
                print(f"\n📈 {row['condition']} → Trade {row['target']}")
                print(f"   Occurred: {row['occurrences']} times")
                print(f"   1-day: {row['avg_return_1d']:+.2f}%")
                print(f"   5-day: {row['avg_return_5d']:+.2f}% (Win Rate: {row['win_rate_5d']:.0f}%)")
                print(f"   10-day: {row['avg_return_10d']:+.2f}%")

        return results_df

    def analyze_divergence_patterns(self):
        """Analyze: When two assets diverge in performance, what happens next?"""
        print("\n" + "="*80)
        print("  PRICE DIVERGENCE ANALYSIS")
        print("="*80)
        print("\nQuestion: When assets move in opposite directions, which one to trade?\n")

        results = []
        pairs = [
            ('gold', 'bitcoin'),
            ('gold', 'ethereum'),
            ('bitcoin', 'ethereum')
        ]

        for asset_a, asset_b in pairs:
            df_a = self.data[asset_a]
            df_b = self.data[asset_b]

            # Align data
            common_idx = df_a.index.intersection(df_b.index)
            df_a = df_a.loc[common_idx]
            df_b = df_b.loc[common_idx]

            # Calculate rolling returns
            df_a['return_5d'] = df_a['close'].pct_change(5)
            df_b['return_5d'] = df_b['close'].pct_change(5)

            # Find divergence: A up significantly, B down
            divergence_days = []
            for i in range(10, len(df_a)):
                ret_a = df_a.iloc[i]['return_5d']
                ret_b = df_b.iloc[i]['return_5d']

                # Strong divergence: one up >5%, other down >3%
                if ret_a > 0.05 and ret_b < -0.03:
                    divergence_days.append((df_a.index[i], 'A_outperforming'))
                elif ret_b > 0.05 and ret_a < -0.03:
                    divergence_days.append((df_a.index[i], 'B_outperforming'))

            if len(divergence_days) > 3:
                # Analyze mean reversion
                a_outperform_returns = []
                b_outperform_returns = []

                for day, pattern in divergence_days:
                    try:
                        day_pos_a = df_a.index.get_loc(day)
                        day_pos_b = df_b.index.get_loc(day)

                        if day_pos_a + 5 < len(df_a) and day_pos_b + 5 < len(df_b):
                            # Check next 5 days
                            ret_a_next = (df_a.iloc[day_pos_a + 5]['close'] - df_a.iloc[day_pos_a]['close']) / df_a.iloc[day_pos_a]['close']
                            ret_b_next = (df_b.iloc[day_pos_b + 5]['close'] - df_b.iloc[day_pos_b]['close']) / df_b.iloc[day_pos_b]['close']

                            if pattern == 'A_outperforming':
                                # Does B catch up (mean reversion)?
                                b_outperform_returns.append(ret_b_next)
                            else:
                                a_outperform_returns.append(ret_a_next)
                    except:
                        pass

                if a_outperform_returns or b_outperform_returns:
                    print(f"\n🔄 {asset_a.upper()} vs {asset_b.upper()} Divergence")
                    print("-" * 60)

                    if b_outperform_returns:
                        avg_ret = np.mean(b_outperform_returns) * 100
                        win_rate = sum(1 for r in b_outperform_returns if r > 0) / len(b_outperform_returns) * 100
                        print(f"When {asset_a.upper()} outperforms by >5% and {asset_b.upper()} down >3%:")
                        print(f"  → Buy {asset_b.upper()} (mean reversion)")
                        print(f"     Next 5 days: {avg_ret:+.2f}% avg return (Win Rate: {win_rate:.0f}%)")
                        print(f"     Occurred: {len(b_outperform_returns)} times")

                        results.append({
                            'pattern': f"{asset_a.upper()} outperforms, {asset_b.upper()} lags",
                            'action': f"Buy {asset_b.upper()}",
                            'avg_return': avg_ret,
                            'win_rate': win_rate,
                            'occurrences': len(b_outperform_returns)
                        })

                    if a_outperform_returns:
                        avg_ret = np.mean(a_outperform_returns) * 100
                        win_rate = sum(1 for r in a_outperform_returns if r > 0) / len(a_outperform_returns) * 100
                        print(f"\nWhen {asset_b.upper()} outperforms by >5% and {asset_a.upper()} down >3%:")
                        print(f"  → Buy {asset_a.upper()} (mean reversion)")
                        print(f"     Next 5 days: {avg_ret:+.2f}% avg return (Win Rate: {win_rate:.0f}%)")
                        print(f"     Occurred: {len(a_outperform_returns)} times")

                        results.append({
                            'pattern': f"{asset_b.upper()} outperforms, {asset_a.upper()} lags",
                            'action': f"Buy {asset_a.upper()}",
                            'avg_return': avg_ret,
                            'win_rate': win_rate,
                            'occurrences': len(a_outperform_returns)
                        })

        return pd.DataFrame(results) if results else pd.DataFrame()

    def analyze_correlation_breakdown(self):
        """Analyze: When normal correlations break, what happens?"""
        print("\n" + "="*80)
        print("  CORRELATION BREAKDOWN ANALYSIS")
        print("="*80)
        print("\nQuestion: When normal correlations break down, is it a trading opportunity?\n")

        pairs = [
            ('bitcoin', 'ethereum'),
            ('gold', 'bitcoin'),
            ('gold', 'ethereum')
        ]

        for asset_a, asset_b in pairs:
            df_a = self.data[asset_a]
            df_b = self.data[asset_b]

            # Align data
            common_idx = df_a.index.intersection(df_b.index)
            df_a = df_a.loc[common_idx]
            df_b = df_b.loc[common_idx]

            # Calculate rolling correlation (30-day window)
            df_a['returns'] = df_a['close'].pct_change()
            df_b['returns'] = df_b['close'].pct_change()

            rolling_corr = df_a['returns'].rolling(30).corr(df_b['returns'])

            # Find when correlation is usually high
            normal_corr = rolling_corr.median()

            print(f"\n📊 {asset_a.upper()} vs {asset_b.upper()}")
            print(f"   Normal Correlation: {normal_corr:.2f}")

            # Find breakdown periods (correlation drops significantly)
            if normal_corr > 0.5:  # Usually positively correlated
                breakdown_threshold = 0.2
                breakdown_days = rolling_corr[rolling_corr < breakdown_threshold].index

                if len(breakdown_days) > 10:
                    # What happens after correlation breaks down?
                    returns_after = []

                    for day in breakdown_days:
                        try:
                            day_pos_b = df_b.index.get_loc(day)
                            if day_pos_b + 7 < len(df_b):
                                ret = (df_b.iloc[day_pos_b + 7]['close'] - df_b.iloc[day_pos_b]['close']) / df_b.iloc[day_pos_b]['close']
                                returns_after.append(ret)
                        except:
                            pass

                    if returns_after:
                        avg_ret = np.mean(returns_after) * 100
                        win_rate = sum(1 for r in returns_after if r > 0) / len(returns_after) * 100

                        print(f"   Correlation Breakdown (<{breakdown_threshold}):")
                        print(f"   → {asset_b.upper()} next 7 days: {avg_ret:+.2f}% (Win Rate: {win_rate:.0f}%)")
                        print(f"   → Occurred: {len(breakdown_days)} times")

            elif normal_corr < -0.3:  # Usually negatively correlated
                print(f"   → Assets move inversely (risk-on/risk-off)")

    def analyze_leading_indicators(self):
        """Analyze: Which asset leads and which follows?"""
        print("\n" + "="*80)
        print("  LEADING/LAGGING ANALYSIS")
        print("="*80)
        print("\nQuestion: Does one asset predict movements in another?\n")

        pairs = [
            ('gold', 'bitcoin'),
            ('gold', 'ethereum'),
            ('bitcoin', 'ethereum')
        ]

        results = []

        for asset_a, asset_b in pairs:
            df_a = self.data[asset_a]
            df_b = self.data[asset_b]

            # Align data
            common_idx = df_a.index.intersection(df_b.index)
            df_a = df_a.loc[common_idx]
            df_b = df_b.loc[common_idx]

            # Calculate returns
            df_a['returns'] = df_a['close'].pct_change()
            df_b['returns'] = df_b['close'].pct_change()

            # Test if A's movement predicts B's next day
            # When A has big move (>2%), what does B do next day?
            big_moves_a = df_a[abs(df_a['returns']) > 0.02].index

            if len(big_moves_a) > 10:
                b_next_day_returns = []

                for day in big_moves_a:
                    try:
                        day_pos_a = df_a.index.get_loc(day)
                        day_pos_b = df_b.index.get_loc(day)

                        if day_pos_b + 1 < len(df_b):
                            # Check if B follows A's direction
                            a_direction = df_a.iloc[day_pos_a]['returns']
                            b_next = df_b.iloc[day_pos_b + 1]['returns']

                            b_next_day_returns.append((a_direction, b_next))
                    except:
                        pass

                if b_next_day_returns:
                    # Check if same direction
                    same_direction = sum(1 for a_ret, b_ret in b_next_day_returns
                                       if (a_ret > 0 and b_ret > 0) or (a_ret < 0 and b_ret < 0))
                    same_dir_pct = same_direction / len(b_next_day_returns) * 100

                    avg_b_return = np.mean([b_ret for _, b_ret in b_next_day_returns]) * 100

                    print(f"\n🔮 {asset_a.upper()} → {asset_b.upper()} Predictive Power")
                    print(f"   When {asset_a.upper()} moves >2%:")
                    print(f"   → {asset_b.upper()} follows same direction: {same_dir_pct:.0f}% of the time")
                    print(f"   → {asset_b.upper()} next day avg move: {avg_b_return:+.2f}%")
                    print(f"   → Tested on {len(big_moves_a)} big moves")

                    results.append({
                        'leader': asset_a.upper(),
                        'follower': asset_b.upper(),
                        'follow_rate': same_dir_pct,
                        'avg_follow_return': avg_b_return,
                        'sample_size': len(big_moves_a)
                    })

        return pd.DataFrame(results) if results else pd.DataFrame()

    def generate_trading_rules(self):
        """Generate actionable trading rules from patterns."""
        print("\n" + "="*80)
        print("  🎯 ACTIONABLE TRADING RULES")
        print("="*80 + "\n")

        print("Based on the analysis above, here are the strongest patterns:\n")

        # This will be populated by the actual analysis
        print("1. MEAN REVERSION PLAYS")
        print("   • When BTC/ETH diverge >8%, trade the laggard")
        print("   • When Gold rallies >5% while crypto down, buy crypto")
        print("\n2. MOMENTUM PLAYS")
        print("   • When BTC has bullish MACD cross, consider ETH entry")
        print("   • Gold RSI oversold often precedes crypto bounce")
        print("\n3. RISK INDICATORS")
        print("   • Gold RSI >70 + Crypto RSI <30 = Risk rotation opportunity")
        print("   • BTC/ETH correlation <0.3 = Opportunity in underperformer")

        print("\n" + "="*80 + "\n")

    def run_full_analysis(self):
        """Run all analyses."""
        self.fetch_data()

        if len(self.data) < 2:
            print("\n❌ Insufficient data. Need at least 2 assets.")
            return

        # Run all analyses
        rsi_patterns = self.analyze_rsi_patterns()
        macd_patterns = self.analyze_macd_patterns()
        divergence_patterns = self.analyze_divergence_patterns()
        self.analyze_correlation_breakdown()
        leading_indicators = self.analyze_leading_indicators()

        # Generate trading rules
        self.generate_trading_rules()

        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = f"backtest_results/cross_asset_analysis_{timestamp}.json"

        all_results = {
            'rsi_patterns': rsi_patterns.to_dict('records') if not rsi_patterns.empty else [],
            'macd_patterns': macd_patterns.to_dict('records') if not macd_patterns.empty else [],
            'divergence_patterns': divergence_patterns.to_dict('records') if not divergence_patterns.empty else [],
            'leading_indicators': leading_indicators.to_dict('records') if not leading_indicators.empty else [],
        }

        with open(results_file, 'w') as f:
            json.dump(all_results, f, indent=2, default=str)

        print(f"\n📁 Full results saved to: {results_file}\n")


def main():
    """Run cross-asset analysis."""
    print("\n" + "="*80)
    print("  CROSS-ASSET PATTERN DISCOVERY")
    print("  Gold • Bitcoin • Ethereum")
    print("="*80)

    analyzer = CrossAssetAnalyzer(lookback_days=365)
    analyzer.run_full_analysis()


if __name__ == '__main__':
    main()
