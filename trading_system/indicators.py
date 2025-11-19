"""
Technical Indicators Module
Implements various technical analysis indicators and pattern recognition.
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional
from scipy.signal import argrelextrema
import logging

import config

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """
    Collection of technical analysis indicators and pattern recognition methods.
    """

    @staticmethod
    def calculate_sma(data: pd.Series, period: int) -> pd.Series:
        """Calculate Simple Moving Average."""
        return data.rolling(window=period, min_periods=1).mean()

    @staticmethod
    def calculate_ema(data: pd.Series, period: int) -> pd.Series:
        """Calculate Exponential Moving Average."""
        return data.ewm(span=period, adjust=False, min_periods=1).mean()

    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI).

        Args:
            data: Price series
            period: RSI period (default 14)

        Returns:
            RSI values (0-100)
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period, min_periods=1).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period, min_periods=1).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def calculate_macd(data: pd.Series, fast: int = 12, slow: int = 26,
                      signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate MACD (Moving Average Convergence Divergence).

        Args:
            data: Price series
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period

        Returns:
            Tuple of (MACD line, Signal line, Histogram)
        """
        ema_fast = TechnicalIndicators.calculate_ema(data, fast)
        ema_slow = TechnicalIndicators.calculate_ema(data, slow)

        macd_line = ema_fast - ema_slow
        signal_line = TechnicalIndicators.calculate_ema(macd_line, signal)
        histogram = macd_line - signal_line

        return macd_line, signal_line, histogram

    @staticmethod
    def calculate_bollinger_bands(data: pd.Series, period: int = 20,
                                 std_dev: float = 2) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Bollinger Bands.

        Args:
            data: Price series
            period: Moving average period
            std_dev: Number of standard deviations

        Returns:
            Tuple of (Upper band, Middle band, Lower band)
        """
        middle_band = TechnicalIndicators.calculate_sma(data, period)
        std = data.rolling(window=period, min_periods=1).std()

        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)

        return upper_band, middle_band, lower_band

    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series,
                     period: int = 14) -> pd.Series:
        """
        Calculate Average True Range (ATR).

        Args:
            high: High prices
            low: Low prices
            close: Close prices
            period: ATR period

        Returns:
            ATR values
        """
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())

        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period, min_periods=1).mean()

        return atr

    @staticmethod
    def detect_trend(data: pd.Series, min_periods: int = None) -> str:
        """
        Detect current trend (uptrend, downtrend, or consolidation).

        Args:
            data: Price series
            min_periods: Minimum periods to confirm trend

        Returns:
            Trend type: 'uptrend', 'downtrend', or 'consolidation'
        """
        min_periods = min_periods or config.TREND_MIN_PERIODS

        if len(data) < min_periods:
            return 'consolidation'

        # Calculate linear regression slope
        x = np.arange(len(data))
        y = data.values
        slope = np.polyfit(x[-min_periods:], y[-min_periods:], 1)[0]

        # Normalize slope by price
        normalized_slope = slope / data.iloc[-1]

        # Thresholds for trend detection
        if normalized_slope > 0.001:  # 0.1% per period
            return 'uptrend'
        elif normalized_slope < -0.001:
            return 'downtrend'
        else:
            return 'consolidation'

    @staticmethod
    def find_support_resistance(data: pd.Series, lookback: int = None,
                               tolerance: float = None) -> Dict[str, List[float]]:
        """
        Find support and resistance levels.

        Args:
            data: Price series
            lookback: Lookback period
            tolerance: Price tolerance for clustering

        Returns:
            Dictionary with 'support' and 'resistance' lists
        """
        lookback = lookback or config.SR_LOOKBACK_PERIODS
        tolerance = tolerance or config.SR_TOLERANCE

        if len(data) < lookback:
            return {'support': [], 'resistance': []}

        # Find local minima (support) and maxima (resistance)
        local_min_idx = argrelextrema(data.values, np.less_equal, order=5)[0]
        local_max_idx = argrelextrema(data.values, np.greater_equal, order=5)[0]

        support_levels = data.iloc[local_min_idx].values
        resistance_levels = data.iloc[local_max_idx].values

        # Cluster nearby levels
        def cluster_levels(levels, tolerance):
            if len(levels) == 0:
                return []

            levels = sorted(levels)
            clustered = []
            current_cluster = [levels[0]]

            for level in levels[1:]:
                if abs(level - current_cluster[-1]) / current_cluster[-1] <= tolerance:
                    current_cluster.append(level)
                else:
                    clustered.append(np.mean(current_cluster))
                    current_cluster = [level]

            clustered.append(np.mean(current_cluster))
            return clustered

        support = cluster_levels(support_levels[-lookback:], tolerance)
        resistance = cluster_levels(resistance_levels[-lookback:], tolerance)

        return {'support': support, 'resistance': resistance}

    @staticmethod
    def calculate_volume_profile(volume: pd.Series, period: int = None) -> Dict[str, float]:
        """
        Analyze volume profile.

        Args:
            volume: Volume series
            period: Lookback period

        Returns:
            Dictionary with volume statistics
        """
        period = period or config.VOLUME_MA_PERIOD

        avg_volume = volume.rolling(window=period, min_periods=1).mean()
        current_volume = volume.iloc[-1]
        volume_ratio = current_volume / avg_volume.iloc[-1] if avg_volume.iloc[-1] > 0 else 1

        return {
            'current_volume': current_volume,
            'average_volume': avg_volume.iloc[-1],
            'volume_ratio': volume_ratio,
            'is_surge': volume_ratio > config.VOLUME_SURGE_THRESHOLD
        }

    @staticmethod
    def detect_ma_crossover(fast_ma: pd.Series, slow_ma: pd.Series) -> Optional[str]:
        """
        Detect moving average crossovers.

        Args:
            fast_ma: Fast moving average
            slow_ma: Slow moving average

        Returns:
            'bullish_cross', 'bearish_cross', or None
        """
        if len(fast_ma) < 2 or len(slow_ma) < 2:
            return None

        # Current and previous positions
        current_fast = fast_ma.iloc[-1]
        current_slow = slow_ma.iloc[-1]
        prev_fast = fast_ma.iloc[-2]
        prev_slow = slow_ma.iloc[-2]

        # Detect crossover
        if prev_fast <= prev_slow and current_fast > current_slow:
            return 'bullish_cross'
        elif prev_fast >= prev_slow and current_fast < current_slow:
            return 'bearish_cross'

        return None

    @staticmethod
    def calculate_correlation(data1: pd.Series, data2: pd.Series,
                            period: int = None) -> float:
        """
        Calculate correlation between two price series.

        Args:
            data1: First price series
            data2: Second price series
            period: Correlation period

        Returns:
            Correlation coefficient (-1 to 1)
        """
        period = period or config.CORRELATION_PERIOD

        if len(data1) < period or len(data2) < period:
            return 0.0

        # Align indices and calculate correlation
        aligned = pd.DataFrame({'data1': data1, 'data2': data2}).dropna()

        if len(aligned) < period:
            return 0.0

        correlation = aligned['data1'].iloc[-period:].corr(aligned['data2'].iloc[-period:])

        return correlation if not np.isnan(correlation) else 0.0

    @staticmethod
    def detect_divergence(price: pd.Series, indicator: pd.Series,
                         lookback: int = 20) -> Optional[str]:
        """
        Detect price/indicator divergence.

        Args:
            price: Price series
            indicator: Indicator series (e.g., RSI)
            lookback: Lookback period

        Returns:
            'bullish_divergence', 'bearish_divergence', or None
        """
        if len(price) < lookback or len(indicator) < lookback:
            return None

        # Get recent data
        price_recent = price.iloc[-lookback:]
        indicator_recent = indicator.iloc[-lookback:]

        # Find peaks and troughs
        price_peak_idx = price_recent.idxmax()
        price_trough_idx = price_recent.idxmin()
        indicator_peak_idx = indicator_recent.idxmax()
        indicator_trough_idx = indicator_recent.idxmin()

        # Bullish divergence: price making lower lows, indicator making higher lows
        if price_trough_idx < price_peak_idx:
            if indicator_trough_idx > indicator_peak_idx:
                if price_recent.iloc[-1] < price_recent.iloc[0]:
                    if indicator_recent.iloc[-1] > indicator_recent.iloc[0]:
                        return 'bullish_divergence'

        # Bearish divergence: price making higher highs, indicator making lower highs
        if price_peak_idx > price_trough_idx:
            if indicator_peak_idx < indicator_trough_idx:
                if price_recent.iloc[-1] > price_recent.iloc[0]:
                    if indicator_recent.iloc[-1] < indicator_recent.iloc[0]:
                        return 'bearish_divergence'

        return None


class MarketAnalyzer:
    """
    High-level market analysis combining multiple indicators.
    """

    def __init__(self):
        self.indicators = TechnicalIndicators()

    def analyze_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add all technical indicators to a DataFrame.

        Args:
            df: DataFrame with OHLCV data

        Returns:
            DataFrame with added indicator columns
        """
        df = df.copy()

        # Moving averages
        df['sma_fast'] = self.indicators.calculate_sma(df['close'], config.MA_FAST)
        df['sma_medium'] = self.indicators.calculate_sma(df['close'], config.MA_MEDIUM)
        df['sma_slow'] = self.indicators.calculate_sma(df['close'], config.MA_SLOW)

        df['ema_fast'] = self.indicators.calculate_ema(df['close'], config.MA_FAST)
        df['ema_medium'] = self.indicators.calculate_ema(df['close'], config.MA_MEDIUM)
        df['ema_slow'] = self.indicators.calculate_ema(df['close'], config.MA_SLOW)

        # RSI
        df['rsi'] = self.indicators.calculate_rsi(df['close'], config.RSI_PERIOD)

        # MACD
        macd, signal, hist = self.indicators.calculate_macd(
            df['close'],
            config.MACD_FAST,
            config.MACD_SLOW,
            config.MACD_SIGNAL
        )
        df['macd'] = macd
        df['macd_signal'] = signal
        df['macd_hist'] = hist

        # Bollinger Bands
        bb_upper, bb_middle, bb_lower = self.indicators.calculate_bollinger_bands(
            df['close'],
            config.BB_PERIOD,
            config.BB_STD
        )
        df['bb_upper'] = bb_upper
        df['bb_middle'] = bb_middle
        df['bb_lower'] = bb_lower

        # ATR
        df['atr'] = self.indicators.calculate_atr(df['high'], df['low'], df['close'])

        # Volume analysis
        df['volume_ma'] = df['volume'].rolling(window=config.VOLUME_MA_PERIOD, min_periods=1).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']

        return df

    def get_market_summary(self, df: pd.DataFrame) -> Dict:
        """
        Generate comprehensive market summary.

        Args:
            df: DataFrame with OHLCV and indicator data

        Returns:
            Dictionary with market analysis
        """
        if df.empty or len(df) < 2:
            return {}

        # Ensure indicators are calculated
        if 'rsi' not in df.columns:
            df = self.analyze_dataframe(df)

        latest = df.iloc[-1]

        # Trend analysis
        trend = self.indicators.detect_trend(df['close'])

        # Moving average signals
        ma_cross = self.indicators.detect_ma_crossover(df['ema_fast'], df['ema_slow'])

        # Support/resistance
        sr_levels = self.indicators.find_support_resistance(df['close'])

        # Volume analysis
        volume_profile = self.indicators.calculate_volume_profile(df['volume'])

        # RSI interpretation
        rsi_signal = 'oversold' if latest['rsi'] < config.RSI_OVERSOLD else \
                    'overbought' if latest['rsi'] > config.RSI_OVERBOUGHT else 'neutral'

        # MACD signal
        macd_signal = 'bullish' if latest['macd'] > latest['macd_signal'] else 'bearish'

        # Bollinger Band position
        bb_position = (latest['close'] - latest['bb_lower']) / (latest['bb_upper'] - latest['bb_lower'])

        # Divergence detection
        divergence = self.indicators.detect_divergence(df['close'], df['rsi'])

        summary = {
            'current_price': latest['close'],
            'trend': trend,
            'ma_crossover': ma_cross,
            'rsi': latest['rsi'],
            'rsi_signal': rsi_signal,
            'macd_signal': macd_signal,
            'macd_histogram': latest['macd_hist'],
            'bb_position': bb_position,
            'volume_surge': volume_profile['is_surge'],
            'volume_ratio': volume_profile['volume_ratio'],
            'support_levels': sr_levels['support'][-3:] if sr_levels['support'] else [],
            'resistance_levels': sr_levels['resistance'][-3:] if sr_levels['resistance'] else [],
            'divergence': divergence,
            'atr': latest['atr']
        }

        return summary


def test_indicators():
    """Test technical indicators with sample data."""
    print("Testing Technical Indicators...")

    # Create sample data
    np.random.seed(42)
    dates = pd.date_range(start='2024-01-01', periods=100, freq='1h')
    prices = 100 + np.cumsum(np.random.randn(100) * 2)

    df = pd.DataFrame({
        'datetime': dates,
        'open': prices + np.random.randn(100) * 0.5,
        'high': prices + np.abs(np.random.randn(100)) * 1.5,
        'low': prices - np.abs(np.random.randn(100)) * 1.5,
        'close': prices,
        'volume': np.random.randint(1000, 10000, 100)
    })
    df = df.set_index('datetime')

    # Test analyzer
    analyzer = MarketAnalyzer()
    df_analyzed = analyzer.analyze_dataframe(df)

    print("\nDataFrame with indicators:")
    print(df_analyzed.tail())

    # Get market summary
    summary = analyzer.get_market_summary(df_analyzed)

    print("\nMarket Summary:")
    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == '__main__':
    test_indicators()
