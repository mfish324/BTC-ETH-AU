"""
Setup and Validation Script
Run this script to set up your trading system and validate configuration.
"""

import os
import sys
import subprocess

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def print_header(text):
    """Print formatted header."""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)

def print_step(step_num, text):
    """Print step number and description."""
    print(f"\n[Step {step_num}] {text}")

def check_python_version():
    """Check if Python version is compatible."""
    print_step(1, "Checking Python version...")

    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ required!")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False

    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def create_directories():
    """Create necessary directories."""
    print_step(2, "Creating directories...")

    directories = ['data', 'logs', 'backtest_results']

    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Created/verified directory: {directory}/")
        except Exception as e:
            print(f"❌ Error creating {directory}/: {e}")
            return False

    return True

def check_dependencies():
    """Check if required packages are installed."""
    print_step(3, "Checking dependencies...")

    required_packages = [
        'pandas',
        'numpy',
        'requests',
        'scipy',
        'colorama'
    ]

    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} installed")
        except ImportError:
            print(f"❌ {package} NOT installed")
            missing_packages.append(package)

    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print(f"   Run: pip install -r requirements.txt")
        return False

    return True

def check_config():
    """Check if config.py exists and is valid."""
    print_step(4, "Checking configuration...")

    if not os.path.exists('config.py'):
        print("❌ config.py not found!")
        print("\n   Creating config.py from config.example.py...")

        try:
            # Copy example config
            with open('config.example.py', 'r') as f:
                content = f.read()

            with open('config.py', 'w') as f:
                f.write(content)

            print("✅ config.py created from example")
            print("\n   ⚠️  IMPORTANT: Edit config.py and set your POLYGON_API_KEY!")
            return False
        except Exception as e:
            print(f"❌ Error creating config.py: {e}")
            return False

    # Try to import and validate config
    try:
        import config

        # Check API key
        if config.POLYGON_API_KEY == 'YOUR_POLYGON_API_KEY_HERE' or \
           config.POLYGON_API_KEY == 'YOUR_API_KEY_HERE':
            print("❌ API key not set in config.py!")
            print("\n   Options:")
            print("   1. Edit config.py and set POLYGON_API_KEY")
            print("   2. Set environment variable: export POLYGON_API_KEY=your_key")
            return False

        # Validate config
        config.validate_config()
        print("✅ Configuration valid")
        print(f"   - API Key: {config.POLYGON_API_KEY[:8]}...{config.POLYGON_API_KEY[-4:]}")
        print(f"   - Update Interval: {config.UPDATE_INTERVAL} seconds")
        print(f"   - Primary Timeframe: {config.PRIMARY_TIMEFRAME}")
        print(f"   - Paper Trading: {config.PAPER_TRADING_ENABLED}")

        return True

    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error loading config.py: {e}")
        return False

def test_api_connection():
    """Test connection to Polygon.io API."""
    print_step(5, "Testing API connection...")

    try:
        import config
        from data_fetcher import PolygonDataFetcher
        from datetime import datetime, timedelta

        fetcher = PolygonDataFetcher()

        # Try to fetch recent Bitcoin data
        print("   Fetching sample Bitcoin data...")
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)

        df = fetcher.fetch_aggregates(
            ticker='X:BTCUSD',
            timespan='minute',
            multiplier=15,
            from_date=start_date.strftime('%Y-%m-%d'),
            to_date=end_date.strftime('%Y-%m-%d')
        )

        if df.empty:
            print("❌ No data returned from API")
            print("   Check your API key and internet connection")
            return False

        print(f"✅ API connection successful!")
        print(f"   - Fetched {len(df)} data points")
        print(f"   - Latest BTC price: ${df['close'].iloc[-1]:,.2f}")

        return True

    except Exception as e:
        print(f"❌ API connection failed: {e}")
        print("\n   Possible issues:")
        print("   - Invalid API key")
        print("   - No internet connection")
        print("   - Polygon.io service issue")
        return False

def print_next_steps():
    """Print next steps for user."""
    print_header("Setup Complete!")

    print("\n🎉 Your trading system is ready to use!\n")

    print("Quick Start Commands:")
    print("-" * 70)
    print("1. Run a single analysis:")
    print("   python main.py --once\n")

    print("2. Start real-time monitoring (paper trading):")
    print("   python main.py\n")

    print("3. Run a backtest:")
    print("   python backtester.py\n")

    print("-" * 70)

    print("\n📚 Documentation:")
    print("   - README.md         : Full documentation")
    print("   - QUICKSTART.md     : Quick start guide")
    print("   - config.py         : Customize settings")

    print("\n⚠️  Important Reminders:")
    print("   - Always test in paper trading mode first")
    print("   - Review backtest results before live trading")
    print("   - Never risk more than you can afford to lose")
    print("   - This is NOT financial advice\n")

def main():
    """Main setup function."""
    print_header("Automated Trading System - Setup & Validation")

    # Run all checks
    checks = [
        check_python_version(),
        create_directories(),
        check_dependencies(),
        check_config(),
    ]

    # If basic checks pass, test API
    if all(checks):
        checks.append(test_api_connection())

    print("\n" + "="*70)
    print("  SETUP SUMMARY")
    print("="*70)

    steps = [
        "Python Version",
        "Directories",
        "Dependencies",
        "Configuration",
        "API Connection"
    ]

    for i, (step, passed) in enumerate(zip(steps[:len(checks)], checks), 1):
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"[{i}] {step:20} {status}")

    if all(checks):
        print_next_steps()
        return 0
    else:
        print("\n❌ Setup incomplete. Please fix the issues above and run again.\n")
        return 1

if __name__ == '__main__':
    sys.exit(main())
