"""
Trading Strategy Module
Implements signal generation logic based on multi-component analysis.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import logging

import config
from indicators import MarketAnalyzer, TechnicalIndicators

logger = logging.getLogger(__name__)


class Signal:
    """Represents a trading signal."""

    def __init__(self, component: str, signal_type: str, confidence: float,
                 price: float, timeframe: str, reasons: List[str],
                 timestamp: datetime = None):
        """
        Initialize a trading signal.

        Args:
            component: Asset component (gold, bitcoin, ethereum, altcoin_basket)
            signal_type: Signal type (BUY, SELL, HOLD, STRONG_BUY, STRONG_SELL)
            confidence: Confidence score (0-100)
            price: Current price
            timeframe: Timeframe of signal
            reasons: List of reasons for the signal
            timestamp: Signal timestamp
        """
        self.component = component
        self.signal_type = signal_type
        self.confidence = confidence
        self.price = price
        self.timeframe = timeframe
        self.reasons = reasons
        self.timestamp = timestamp or datetime.now()

    def to_dict(self) -> Dict:
        """Convert signal to dictionary."""
        return {
            'component': self.component,
            'signal_type': self.signal_type,
            'confidence': self.confidence,
            'price': self.price,
            'timeframe': self.timeframe,
            'reasons': self.reasons,
            'timestamp': self.timestamp.isoformat()
        }

    def __repr__(self):
        return (f"Signal({self.component}, {self.signal_type}, "
                f"conf={self.confidence:.1f}%, ${self.price:.2f})")


class TradingStrategy:
    """
    Multi-component trading strategy that analyzes Gold, BTC, ETH, and Altcoin basket.
    """

    def __init__(self):
        self.analyzer = MarketAnalyzer()
        self.indicators = TechnicalIndicators()

    def analyze_component(self, df: pd.DataFrame, component: str,
                         timeframe: str) -> Tuple[str, float, List[str]]:
        """
        Analyze a single component and generate signal.

        Args:
            df: DataFrame with OHLCV data
            component: Component name
            timeframe: Timeframe name

        Returns:
            Tuple of (signal_type, confidence, reasons)
        """
        if df.empty or len(df) < config.MA_SLOW:
            return 'HOLD', 0, ['Insufficient data']

        # Add indicators if not present
        if 'rsi' not in df.columns:
            df = self.analyzer.analyze_dataframe(df)

        # Get market summary
        summary = self.analyzer.get_market_summary(df)

        # Initialize scoring
        bullish_score = 0
        bearish_score = 0
        reasons = []

        # 1. Trend Analysis (weight: 20 points)
        if summary['trend'] == 'uptrend':
            bullish_score += 20
            reasons.append(f"Uptrend detected")
        elif summary['trend'] == 'downtrend':
            bearish_score += 20
            reasons.append(f"Downtrend detected")

        # 2. Moving Average Crossover (weight: 25 points)
        if summary['ma_crossover'] == 'bullish_cross':
            bullish_score += 25
            reasons.append("Bullish MA crossover")
        elif summary['ma_crossover'] == 'bearish_cross':
            bearish_score += 25
            reasons.append("Bearish MA crossover")

        # Current MA alignment
        latest = df.iloc[-1]
        if latest['ema_fast'] > latest['ema_medium'] > latest['ema_slow']:
            bullish_score += 10
            reasons.append("Bullish MA alignment")
        elif latest['ema_fast'] < latest['ema_medium'] < latest['ema_slow']:
            bearish_score += 10
            reasons.append("Bearish MA alignment")

        # 3. RSI Analysis (weight: 15 points)
        if summary['rsi_signal'] == 'oversold':
            bullish_score += 15
            reasons.append(f"RSI oversold ({summary['rsi']:.1f})")
        elif summary['rsi_signal'] == 'overbought':
            bearish_score += 15
            reasons.append(f"RSI overbought ({summary['rsi']:.1f})")

        # 4. MACD Analysis (weight: 15 points)
        if summary['macd_signal'] == 'bullish' and summary['macd_histogram'] > 0:
            bullish_score += 15
            reasons.append("Bullish MACD")
        elif summary['macd_signal'] == 'bearish' and summary['macd_histogram'] < 0:
            bearish_score += 15
            reasons.append("Bearish MACD")

        # 5. Volume Confirmation (weight: 10 points)
        if summary['volume_surge']:
            if bullish_score > bearish_score:
                bullish_score += 10
                reasons.append(f"Volume surge confirms bullish move ({summary['volume_ratio']:.2f}x)")
            else:
                bearish_score += 10
                reasons.append(f"Volume surge confirms bearish move ({summary['volume_ratio']:.2f}x)")

        # 6. Bollinger Bands (weight: 10 points)
        if summary['bb_position'] < 0.2:
            bullish_score += 10
            reasons.append("Price near lower Bollinger Band")
        elif summary['bb_position'] > 0.8:
            bearish_score += 10
            reasons.append("Price near upper Bollinger Band")

        # 7. Divergence (weight: 15 points)
        if summary['divergence'] == 'bullish_divergence':
            bullish_score += 15
            reasons.append("Bullish divergence detected")
        elif summary['divergence'] == 'bearish_divergence':
            bearish_score += 15
            reasons.append("Bearish divergence detected")

        # 8. Support/Resistance (weight: 10 points)
        current_price = summary['current_price']
        if summary['support_levels']:
            nearest_support = min(summary['support_levels'], key=lambda x: abs(x - current_price))
            if abs(current_price - nearest_support) / current_price < 0.02:
                bullish_score += 10
                reasons.append(f"Price near support level (${nearest_support:.2f})")

        if summary['resistance_levels']:
            nearest_resistance = min(summary['resistance_levels'], key=lambda x: abs(x - current_price))
            if abs(current_price - nearest_resistance) / current_price < 0.02:
                bearish_score += 10
                reasons.append(f"Price near resistance level (${nearest_resistance:.2f})")

        # Determine signal type and confidence
        max_score = 100  # Total possible points
        net_score = bullish_score - bearish_score

        if net_score > 50:
            signal_type = 'STRONG_BUY'
            confidence = min(95, 50 + (net_score - 50) / 50 * 45)
        elif net_score > 20:
            signal_type = 'BUY'
            confidence = 50 + net_score / 50 * 30
        elif net_score < -50:
            signal_type = 'STRONG_SELL'
            confidence = min(95, 50 + (-net_score - 50) / 50 * 45)
        elif net_score < -20:
            signal_type = 'SELL'
            confidence = 50 + (-net_score) / 50 * 30
        else:
            signal_type = 'HOLD'
            confidence = 50 - abs(net_score) / 20 * 30

        return signal_type, confidence, reasons

    def check_timeframe_alignment(self, signals: Dict[str, Signal],
                                  component: str) -> bool:
        """
        Check if signals align across multiple timeframes.

        Args:
            signals: Dictionary of timeframe -> Signal
            component: Component name

        Returns:
            True if sufficient alignment exists
        """
        buy_signals = sum(1 for s in signals.values()
                         if s.signal_type in ['BUY', 'STRONG_BUY'])
        sell_signals = sum(1 for s in signals.values()
                          if s.signal_type in ['SELL', 'STRONG_SELL'])

        return (buy_signals >= config.MIN_TIMEFRAME_ALIGNMENT or
                sell_signals >= config.MIN_TIMEFRAME_ALIGNMENT)

    def analyze_cross_component_correlation(self, all_data: Dict[str, Dict[str, pd.DataFrame]],
                                          timeframe: str) -> Dict[str, float]:
        """
        Analyze correlations between components.

        Args:
            all_data: Nested dict of component -> timeframe -> DataFrame
            timeframe: Timeframe to analyze

        Returns:
            Dictionary of correlation pairs
        """
        correlations = {}

        components = ['gold', 'bitcoin', 'ethereum']
        for i, comp1 in enumerate(components):
            for comp2 in components[i+1:]:
                if (comp1 in all_data and timeframe in all_data[comp1] and
                    comp2 in all_data and timeframe in all_data[comp2]):

                    df1 = all_data[comp1][timeframe]
                    df2 = all_data[comp2][timeframe]

                    corr = self.indicators.calculate_correlation(
                        df1['close'], df2['close']
                    )
                    correlations[f"{comp1}_{comp2}"] = corr

        return correlations

    def detect_divergence_opportunities(self, all_data: Dict[str, Dict[str, pd.DataFrame]],
                                      timeframe: str) -> List[str]:
        """
        Detect divergence opportunities between components.

        Args:
            all_data: Nested dict of component -> timeframe -> DataFrame
            timeframe: Timeframe to analyze

        Returns:
            List of divergence opportunities
        """
        opportunities = []

        # Check BTC vs ETH divergence
        if ('bitcoin' in all_data and timeframe in all_data['bitcoin'] and
            'ethereum' in all_data and timeframe in all_data['ethereum']):

            btc_df = all_data['bitcoin'][timeframe]
            eth_df = all_data['ethereum'][timeframe]

            if len(btc_df) > 20 and len(eth_df) > 20:
                btc_change = (btc_df['close'].iloc[-1] - btc_df['close'].iloc[-20]) / btc_df['close'].iloc[-20]
                eth_change = (eth_df['close'].iloc[-1] - eth_df['close'].iloc[-20]) / eth_df['close'].iloc[-20]

                divergence_pct = abs(btc_change - eth_change) * 100

                if divergence_pct > config.DIVERGENCE_MIN_PERCENTAGE:
                    if btc_change > eth_change:
                        opportunities.append(
                            f"BTC outperforming ETH by {divergence_pct:.1f}% (BTC: {btc_change*100:.1f}%, ETH: {eth_change*100:.1f}%)"
                        )
                    else:
                        opportunities.append(
                            f"ETH outperforming BTC by {divergence_pct:.1f}% (ETH: {eth_change*100:.1f}%, BTC: {btc_change*100:.1f}%)"
                        )

        # Check Gold vs Crypto (risk-on/risk-off)
        if ('gold' in all_data and timeframe in all_data['gold'] and
            'bitcoin' in all_data and timeframe in all_data['bitcoin']):

            gold_df = all_data['gold'][timeframe]
            btc_df = all_data['bitcoin'][timeframe]

            if len(gold_df) > 20 and len(btc_df) > 20:
                gold_change = (gold_df['close'].iloc[-1] - gold_df['close'].iloc[-20]) / gold_df['close'].iloc[-20]
                btc_change = (btc_df['close'].iloc[-1] - btc_df['close'].iloc[-20]) / btc_df['close'].iloc[-20]

                # Inverse correlation suggests risk-on/risk-off shift
                if gold_change > 0.02 and btc_change < -0.02:
                    opportunities.append(
                        f"Risk-OFF signal: Gold up {gold_change*100:.1f}%, BTC down {btc_change*100:.1f}%"
                    )
                elif gold_change < -0.02 and btc_change > 0.02:
                    opportunities.append(
                        f"Risk-ON signal: Gold down {gold_change*100:.1f}%, BTC up {btc_change*100:.1f}%"
                    )

        return opportunities

    def generate_signals(self, all_data: Dict[str, Dict[str, pd.DataFrame]]) -> List[Signal]:
        """
        Generate trading signals for all components and timeframes.

        Args:
            all_data: Nested dict of component -> timeframe -> DataFrame

        Returns:
            List of Signal objects
        """
        all_signals = []

        # Analyze each component across all timeframes
        for component, timeframe_data in all_data.items():
            component_signals = {}

            for timeframe, df in timeframe_data.items():
                signal_type, confidence, reasons = self.analyze_component(
                    df, component, timeframe
                )

                if confidence >= config.MIN_SIGNAL_CONFIDENCE:
                    signal = Signal(
                        component=component,
                        signal_type=signal_type,
                        confidence=confidence,
                        price=df['close'].iloc[-1] if 'close' in df.columns else df['basket_price'].iloc[-1],
                        timeframe=timeframe,
                        reasons=reasons
                    )
                    component_signals[timeframe] = signal
                    all_signals.append(signal)

            # Check timeframe alignment
            if component_signals and self.check_timeframe_alignment(component_signals, component):
                logger.info(f"Timeframe alignment detected for {component}")

        # Analyze cross-component relationships
        primary_tf = config.PRIMARY_TIMEFRAME
        correlations = self.analyze_cross_component_correlation(all_data, primary_tf)
        divergences = self.detect_divergence_opportunities(all_data, primary_tf)

        # Log insights
        if correlations:
            logger.info(f"Correlations: {correlations}")

        if divergences:
            logger.info(f"Divergence opportunities: {divergences}")

        return all_signals

    def filter_high_confidence_signals(self, signals: List[Signal]) -> List[Signal]:
        """
        Filter signals by high confidence threshold.

        Args:
            signals: List of Signal objects

        Returns:
            Filtered list of high-confidence signals
        """
        return [s for s in signals
                if s.confidence >= config.HIGH_CONFIDENCE_THRESHOLD]

    def get_aggregated_signal(self, signals: List[Signal], component: str) -> Optional[Signal]:
        """
        Aggregate signals for a component across timeframes.

        Args:
            signals: List of Signal objects
            component: Component name

        Returns:
            Aggregated Signal or None
        """
        component_signals = [s for s in signals if s.component == component]

        if not component_signals:
            return None

        # Count signal types
        buy_count = sum(1 for s in component_signals if s.signal_type in ['BUY', 'STRONG_BUY'])
        sell_count = sum(1 for s in component_signals if s.signal_type in ['SELL', 'STRONG_SELL'])

        # Aggregate confidence
        avg_confidence = np.mean([s.confidence for s in component_signals])

        # Determine aggregated signal
        if buy_count > sell_count and buy_count >= config.MIN_TIMEFRAME_ALIGNMENT:
            signal_type = 'BUY' if avg_confidence < 80 else 'STRONG_BUY'
        elif sell_count > buy_count and sell_count >= config.MIN_TIMEFRAME_ALIGNMENT:
            signal_type = 'SELL' if avg_confidence < 80 else 'STRONG_SELL'
        else:
            signal_type = 'HOLD'

        # Aggregate reasons
        all_reasons = []
        for s in component_signals:
            all_reasons.extend([f"{s.timeframe}: {r}" for r in s.reasons])

        # Use primary timeframe price
        primary_signal = next((s for s in component_signals
                              if s.timeframe == config.PRIMARY_TIMEFRAME), component_signals[0])

        return Signal(
            component=component,
            signal_type=signal_type,
            confidence=avg_confidence,
            price=primary_signal.price,
            timeframe='aggregated',
            reasons=all_reasons[:5]  # Limit to top 5 reasons
        )


def test_strategy():
    """Test strategy with sample data."""
    print("Testing Trading Strategy...")

    # Create sample data
    np.random.seed(42)
    dates = pd.date_range(start='2024-01-01', periods=200, freq='15min')
    prices = 100 + np.cumsum(np.random.randn(200) * 2)

    df = pd.DataFrame({
        'datetime': dates,
        'open': prices + np.random.randn(200) * 0.5,
        'high': prices + np.abs(np.random.randn(200)) * 1.5,
        'low': prices - np.abs(np.random.randn(200)) * 1.5,
        'close': prices,
        'volume': np.random.randint(1000, 10000, 200)
    })
    df = df.set_index('datetime')

    # Test strategy
    strategy = TradingStrategy()
    signal_type, confidence, reasons = strategy.analyze_component(df, 'test', '15min')

    print(f"\nSignal: {signal_type}")
    print(f"Confidence: {confidence:.1f}%")
    print(f"Reasons:")
    for reason in reasons:
        print(f"  - {reason}")


if __name__ == '__main__':
    test_strategy()
