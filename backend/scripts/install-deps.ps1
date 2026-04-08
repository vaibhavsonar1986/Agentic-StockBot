# StockBot Backend - Dependency Installation Script (PowerShell)
# Run this on a machine with unrestricted PyPI access.
#
# Usage:
#   cd backend
#   .\scripts\install-deps.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== StockBot Dependency Installer ===" -ForegroundColor Cyan

# Create virtual environment if not exists
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}

Write-Host "Activating virtual environment..."
.\.venv\Scripts\Activate.ps1

Write-Host "Upgrading pip..."
pip install --upgrade pip

Write-Host "Installing main package with all dependencies..."
pip install -e ".[dev]"

# If PyPI source packages are blocked (403 errors), install from GitHub:
Write-Host ""
Write-Host "=== Installing packages that may need GitHub fallback ===" -ForegroundColor Yellow
$fallbackPackages = @(
    @{ Name = "multitasking"; Repo = "git+https://github.com/ranaroussi/multitasking.git" },
    @{ Name = "sgmllib3k";    Repo = "git+https://github.com/hsoft/sgmllib.git" }
)

foreach ($pkg in $fallbackPackages) {
    try {
        python -c "import $($pkg.Name)" 2>$null
        Write-Host "$($pkg.Name): already installed" -ForegroundColor Green
    } catch {
        Write-Host "Installing $($pkg.Name) from GitHub..."
        pip install $pkg.Repo
    }
}

# Re-install yfinance and feedparser now that dependencies are available
pip install yfinance feedparser pandas_ta

# Verify critical imports
Write-Host ""
Write-Host "=== Verifying installations ===" -ForegroundColor Cyan
python -c "import fastapi; print(f'FastAPI: {fastapi.__version__}')"
python -c "import sqlalchemy; print(f'SQLAlchemy: {sqlalchemy.__version__}')"
python -c "import pandas; print(f'pandas: {pandas.__version__}')"
python -c "import yfinance; print(f'yfinance: {yfinance.__version__}')"
python -c "import feedparser; print(f'feedparser: {feedparser.__version__}')"
python -c "import google.generativeai; print('google-generativeai: OK')"
python -c "import pandas_ta; print(f'pandas_ta: {pandas_ta.version}')"
python -c "from kiteconnect import KiteConnect; print('kiteconnect: OK')"

Write-Host ""
Write-Host "=== All dependencies installed successfully! ===" -ForegroundColor Green
Write-Host "Run tests with: pytest tests/ -v"
