"""
Data Fetcher Module for Polygon.io API Integration
Handles fetching tick data, aggregates, and historical data for all asset components.
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import sqlite3
from typing import Dict, List, Optional, Tuple
import logging

import config

# Configure logging
logging.basicConfig(
    level=logging.INFO if config.VERBOSE_LOGGING else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PolygonDataFetcher:
    """
    Handles all interactions with Polygon.io API for fetching market data.
    """

    def __init__(self, api_key: str = None):
        """
        Initialize the data fetcher.

        Args:
            api_key: Polygon.io API key (defaults to config.POLYGON_API_KEY)
        """
        self.api_key = api_key or config.POLYGON_API_KEY
        self.base_url = "https://api.polygon.io"
        self.session = requests.Session()
        self.session.headers.update({'Authorization': f'Bearer {self.api_key}'})

        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 60.0 / config.POLYGON_RATE_LIMIT

        # Initialize database
        self.init_database()

    def init_database(self):
        """Initialize SQLite database for storing historical data."""
        try:
            conn = sqlite3.connect(config.DATABASE_PATH)
            cursor = conn.cursor()

            # Create tables for each asset type
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS price_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    timeframe TEXT NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume REAL,
                    vwap REAL,
                    UNIQUE(ticker, timestamp, timeframe)
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS altcoin_basket (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp INTEGER NOT NULL,
                    timeframe TEXT NOT NULL,
                    basket_price REAL,
                    basket_volume REAL,
                    UNIQUE(timestamp, timeframe)
                )
            ''')

            # Create indices for faster queries
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_ticker_timestamp
                ON price_data(ticker, timestamp, timeframe)
            ''')

            conn.commit()
            conn.close()
            logger.info("Database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise

    def _rate_limit(self):
        """Implement rate limiting to avoid hitting API limits."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            sleep_time = self.min_request_interval - elapsed
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """
        Make a rate-limited request to Polygon.io API.

        Args:
            endpoint: API endpoint
            params: Query parameters

        Returns:
            JSON response as dictionary
        """
        self._rate_limit()

        url = f"{self.base_url}{endpoint}"
        params = params or {}
        params['apiKey'] = self.api_key

        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise

    def fetch_aggregates(self, ticker: str, timespan: str, multiplier: int,
                        from_date: str, to_date: str) -> pd.DataFrame:
        """
        Fetch aggregate bars for a ticker.

        Args:
            ticker: Ticker symbol (e.g., 'GLD', 'X:BTCUSD')
            timespan: Timespan (minute, hour, day, week, month)
            multiplier: Multiplier for timespan (e.g., 5 for 5-minute bars)
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)

        Returns:
            DataFrame with OHLCV data
        """
        endpoint = f"/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{from_date}/{to_date}"

        try:
            data = self._make_request(endpoint, {'adjusted': 'true', 'sort': 'asc', 'limit': 50000})

            if 'results' not in data or not data['results']:
                logger.warning(f"No data returned for {ticker}")
                return pd.DataFrame()

            df = pd.DataFrame(data['results'])

            # Rename columns to standard format
            df = df.rename(columns={
                't': 'timestamp',
                'o': 'open',
                'h': 'high',
                'l': 'low',
                'c': 'close',
                'v': 'volume',
                'vw': 'vwap',
                'n': 'transactions'
            })

            # Convert timestamp to datetime
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
            df = df.set_index('datetime')

            # Add ticker column
            df['ticker'] = ticker

            logger.info(f"Fetched {len(df)} bars for {ticker} ({timespan})")
            return df[['ticker', 'timestamp', 'open', 'high', 'low', 'close', 'volume', 'vwap']]

        except Exception as e:
            logger.error(f"Error fetching aggregates for {ticker}: {e}")
            return pd.DataFrame()

    def fetch_latest_quote(self, ticker: str) -> Dict:
        """
        Fetch the latest quote for a ticker.

        Args:
            ticker: Ticker symbol

        Returns:
            Dictionary with latest quote data
        """
        # Determine if crypto or stock
        if ticker.startswith('X:'):
            endpoint = f"/v3/quotes/{ticker}"
        else:
            endpoint = f"/v2/last/nbbo/{ticker}"

        try:
            data = self._make_request(endpoint)
            return data

        except Exception as e:
            logger.error(f"Error fetching latest quote for {ticker}: {e}")
            return {}

    def fetch_multiple_timeframes(self, ticker: str,
                                  timeframes: Dict[str, int],
                                  lookback_days: int = None) -> Dict[str, pd.DataFrame]:
        """
        Fetch data for multiple timeframes.

        Args:
            ticker: Ticker symbol
            timeframes: Dictionary of timeframe names to minute values
            lookback_days: Number of days to look back

        Returns:
            Dictionary mapping timeframe names to DataFrames
        """
        lookback_days = lookback_days or config.DATA_LOOKBACK_DAYS
        to_date = datetime.now()
        from_date = to_date - timedelta(days=lookback_days)

        results = {}

        for tf_name, tf_value in timeframes.items():
            if tf_value == 'D':
                timespan = 'day'
                multiplier = 1
            elif tf_value >= 60:
                timespan = 'hour'
                multiplier = tf_value // 60
            else:
                timespan = 'minute'
                multiplier = tf_value

            df = self.fetch_aggregates(
                ticker=ticker,
                timespan=timespan,
                multiplier=multiplier,
                from_date=from_date.strftime('%Y-%m-%d'),
                to_date=to_date.strftime('%Y-%m-%d')
            )

            if not df.empty:
                results[tf_name] = df

        return results

    def calculate_altcoin_basket(self, timeframe: str,
                                lookback_days: int = None) -> pd.DataFrame:
        """
        Calculate weighted altcoin basket index.

        Args:
            timeframe: Timeframe name (e.g., '5min', '1hour')
            lookback_days: Number of days to look back

        Returns:
            DataFrame with basket price and volume
        """
        lookback_days = lookback_days or config.DATA_LOOKBACK_DAYS
        weights = config.get_altcoin_weights()

        basket_data = []

        # Fetch data for all altcoins
        for ticker in config.ALTCOIN_TICKERS:
            tf_data = self.fetch_multiple_timeframes(
                ticker=ticker,
                timeframes={timeframe: config.TIMEFRAMES[timeframe]},
                lookback_days=lookback_days
            )

            if timeframe in tf_data:
                df = tf_data[timeframe].copy()
                df['weighted_close'] = df['close'] * weights[ticker]
                df['weighted_volume'] = df['volume'] * weights[ticker]
                basket_data.append(df[['weighted_close', 'weighted_volume']])

        if not basket_data:
            logger.error("No altcoin data available for basket calculation")
            return pd.DataFrame()

        # Combine all altcoin data
        combined = pd.concat(basket_data, axis=1)

        # Sum weighted prices and volumes
        basket_df = pd.DataFrame({
            'basket_price': combined.filter(like='weighted_close').sum(axis=1),
            'basket_volume': combined.filter(like='weighted_volume').sum(axis=1)
        })

        logger.info(f"Calculated altcoin basket with {len(basket_df)} data points")
        return basket_df

    def save_to_database(self, df: pd.DataFrame, ticker: str, timeframe: str):
        """
        Save DataFrame to database.

        Args:
            df: DataFrame with price data
            ticker: Ticker symbol
            timeframe: Timeframe name
        """
        try:
            conn = sqlite3.connect(config.DATABASE_PATH)

            # Prepare data
            data = df.copy()
            data['ticker'] = ticker
            data['timeframe'] = timeframe

            # Insert or replace
            data.to_sql('price_data', conn, if_exists='append', index=False)

            conn.commit()
            conn.close()

            logger.info(f"Saved {len(df)} records to database for {ticker} ({timeframe})")

        except Exception as e:
            logger.error(f"Error saving to database: {e}")

    def load_from_database(self, ticker: str, timeframe: str,
                          start_date: datetime = None,
                          end_date: datetime = None) -> pd.DataFrame:
        """
        Load historical data from database.

        Args:
            ticker: Ticker symbol
            timeframe: Timeframe name
            start_date: Start datetime
            end_date: End datetime

        Returns:
            DataFrame with historical data
        """
        try:
            conn = sqlite3.connect(config.DATABASE_PATH)

            query = """
                SELECT * FROM price_data
                WHERE ticker = ? AND timeframe = ?
            """
            params = [ticker, timeframe]

            if start_date:
                query += " AND timestamp >= ?"
                params.append(int(start_date.timestamp() * 1000))

            if end_date:
                query += " AND timestamp <= ?"
                params.append(int(end_date.timestamp() * 1000))

            query += " ORDER BY timestamp ASC"

            df = pd.read_sql_query(query, conn, params=params)
            conn.close()

            if not df.empty:
                df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
                df = df.set_index('datetime')

            return df

        except Exception as e:
            logger.error(f"Error loading from database: {e}")
            return pd.DataFrame()

    def fetch_all_components(self, timeframes: Dict[str, int] = None,
                           lookback_days: int = None) -> Dict[str, Dict[str, pd.DataFrame]]:
        """
        Fetch data for all four components (Gold, BTC, ETH, Altcoin Basket).

        Args:
            timeframes: Dictionary of timeframe names to values
            lookback_days: Number of days to look back

        Returns:
            Nested dictionary: {component: {timeframe: DataFrame}}
        """
        timeframes = timeframes or config.TIMEFRAMES
        lookback_days = lookback_days or config.DATA_LOOKBACK_DAYS

        components = {
            'gold': config.GOLD_TICKER,
            'bitcoin': config.BTC_TICKER,
            'ethereum': config.ETH_TICKER
        }

        all_data = {}

        # Fetch data for each component
        for component, ticker in components.items():
            logger.info(f"Fetching data for {component} ({ticker})...")
            all_data[component] = self.fetch_multiple_timeframes(
                ticker=ticker,
                timeframes=timeframes,
                lookback_days=lookback_days
            )

        # Calculate altcoin basket for each timeframe
        logger.info("Calculating altcoin basket...")
        all_data['altcoin_basket'] = {}

        for tf_name in timeframes.keys():
            basket_df = self.calculate_altcoin_basket(
                timeframe=tf_name,
                lookback_days=lookback_days
            )
            if not basket_df.empty:
                all_data['altcoin_basket'][tf_name] = basket_df

        return all_data


def test_data_fetcher():
    """Test the data fetcher functionality."""
    print("Testing Polygon Data Fetcher...")

    fetcher = PolygonDataFetcher()

    # Test fetching Bitcoin data
    print("\nFetching Bitcoin 15-minute data...")
    btc_data = fetcher.fetch_aggregates(
        ticker='X:BTCUSD',
        timespan='minute',
        multiplier=15,
        from_date=(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
        to_date=datetime.now().strftime('%Y-%m-%d')
    )

    if not btc_data.empty:
        print(f"Successfully fetched {len(btc_data)} records")
        print(btc_data.head())
        print(f"\nLatest close: ${btc_data['close'].iloc[-1]:,.2f}")
    else:
        print("No data returned")

    # Test multiple timeframes
    print("\n\nFetching multiple timeframes for Ethereum...")
    eth_data = fetcher.fetch_multiple_timeframes(
        ticker='X:ETHUSD',
        timeframes={'15min': 15, '1hour': 60},
        lookback_days=7
    )

    for tf, df in eth_data.items():
        print(f"{tf}: {len(df)} records")


if __name__ == '__main__':
    test_data_fetcher()
