"""
Configuration for AI NIFTY 500 Valuation Screener.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "inputs"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# Official / commonly used NSE index constituent CSV archive endpoints.
# If one fails due to NSE anti-bot rules, the code falls back to local manual CSV.
NIFTY_500_URLS = [
    "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv",
    "https://archives.nseindia.com/content/indices/ind_nifty500list.csv",
]

MANUAL_CONSTITUENTS_FILE = INPUT_DIR / "nifty500_manual.csv"

RISK_FREE_RATE = 0.06  # Used only if later Sharpe-style metrics are added.

SCORING_WEIGHTS = {
    "valuation_score": 0.30,
    "quality_score": 0.25,
    "growth_score": 0.20,
    "debt_safety_score": 0.15,
    "momentum_score": 0.10,
}

MIN_REQUIRED_NON_NULL_SCORE_COLUMNS = 2

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)
