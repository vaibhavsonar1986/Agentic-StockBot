#!/bin/bash
# StockBot Backend - Dependency Installation Script
# Run this on a machine with unrestricted PyPI access.
#
# Usage:
#   cd backend
#   chmod +x scripts/install-deps.sh
#   ./scripts/install-deps.sh

set -e

echo "=== StockBot Dependency Installer ==="

# Create virtual environment if not exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Upgrading pip..."
pip install --upgrade pip

echo "Installing main package with all dependencies..."
pip install -e ".[dev]"

# Verify critical imports
echo ""
echo "=== Verifying installations ==="
python -c "import fastapi; print(f'FastAPI: {fastapi.__version__}')"
python -c "import sqlalchemy; print(f'SQLAlchemy: {sqlalchemy.__version__}')"
python -c "import pandas; print(f'pandas: {pandas.__version__}')"
python -c "import yfinance; print(f'yfinance: {yfinance.__version__}')"
python -c "import feedparser; print(f'feedparser: {feedparser.__version__}')"
python -c "import google.generativeai; print('google-generativeai: OK')"
python -c "import pandas_ta; print(f'pandas_ta: {pandas_ta.version}')"
python -c "from kiteconnect import KiteConnect; print('kiteconnect: OK')"

echo ""
echo "=== All dependencies installed successfully! ==="
echo "Run tests with: pytest tests/ -v"
