"""
Data loading and market data fetching utilities.

Primary input:
- NIFTY 500 constituents from NSE CSV endpoint.
Fallback:
- inputs/nifty500_manual.csv

Market/fundamental data:
- yfinance Ticker.info and price history.
"""

from __future__ import annotations

import time
from io import StringIO
from typing import Iterable, Optional

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from config import MANUAL_CONSTITUENTS_FILE, NIFTY_500_URLS, USER_AGENT


def _clean_symbol(symbol: str) -> str:
    symbol = str(symbol).strip().upper()
    symbol = symbol.replace("&", "")
    symbol = symbol.replace(" ", "")
    if symbol.endswith(".NS"):
        return symbol
    return f"{symbol}.NS"


def load_nifty500_constituents(source: str = "auto") -> pd.DataFrame:
    """
    Load NIFTY 500 constituent list.

    source='auto': try NSE URL, then local CSV.
    source='local': use inputs/nifty500_manual.csv only.
    """
    if source not in {"auto", "local"}:
        raise ValueError("source must be 'auto' or 'local'")

    if source == "auto":
        headers = {"User-Agent": USER_AGENT, "Accept": "text/csv,*/*"}
        for url in NIFTY_500_URLS:
            try:
                response = requests.get(url, headers=headers, timeout=20)
                if response.status_code == 200 and "Symbol" in response.text:
                    df = pd.read_csv(StringIO(response.text))
                    if "Symbol" in df.columns:
                        df = df.copy()
                        df["Yahoo Symbol"] = df["Symbol"].map(_clean_symbol)
                        return df
            except Exception:
                continue

    if MANUAL_CONSTITUENTS_FILE.exists():
        df = pd.read_csv(MANUAL_CONSTITUENTS_FILE)
        if "Symbol" not in df.columns:
            raise ValueError("Manual CSV must contain a 'Symbol' column.")
        df = df.copy()
        df["Yahoo Symbol"] = df["Symbol"].map(_clean_symbol)
        return df

    raise FileNotFoundError(
        "Unable to load NIFTY 500 list. Add inputs/nifty500_manual.csv with a Symbol column."
    )


def fetch_price_metrics(symbols: Iterable[str], period: str = "1y") -> pd.DataFrame:
    """
    Fetch batch adjusted price data and calculate return, volatility, drawdown metrics.
    """
    symbols = list(symbols)
    if not symbols:
        return pd.DataFrame()

    raw = yf.download(
        symbols,
        period=period,
        auto_adjust=True,
        progress=False,
        threads=True,
        group_by="column",
    )

    if raw.empty:
        return pd.DataFrame({"Yahoo Symbol": symbols})

    if isinstance(raw.columns, pd.MultiIndex):
        close = raw["Close"].copy()
    else:
        close = raw[["Close"]].copy()
        close.columns = symbols[:1]

    results = []
    for symbol in symbols:
        if symbol not in close.columns:
            results.append({"Yahoo Symbol": symbol})
            continue

        s = close[symbol].dropna()
        if len(s) < 30:
            results.append({"Yahoo Symbol": symbol})
            continue

        daily_returns = s.pct_change().dropna()
        total_return_1y = (s.iloc[-1] / s.iloc[0]) - 1 if s.iloc[0] else np.nan
        volatility_annual = daily_returns.std() * np.sqrt(252) if not daily_returns.empty else np.nan
        high_watermark = s.cummax()
        drawdown = (s / high_watermark) - 1
        max_drawdown = drawdown.min()

        if len(s) >= 63:
            return_3m = (s.iloc[-1] / s.iloc[-63]) - 1
        else:
            return_3m = np.nan

        results.append(
            {
                "Yahoo Symbol": symbol,
                "current_price_hist": float(s.iloc[-1]),
                "return_1y": float(total_return_1y),
                "return_3m": float(return_3m) if pd.notna(return_3m) else np.nan,
                "volatility_annual": float(volatility_annual),
                "max_drawdown": float(max_drawdown),
            }
        )

    return pd.DataFrame(results)


def _safe_get(info: dict, key: str, default=np.nan):
    value = info.get(key, default)
    if value in [None, "None", "", "NaN"]:
        return default
    return value


def fetch_fundamental_metrics(symbols: Iterable[str], sleep_seconds: float = 0.15) -> pd.DataFrame:
    """
    Fetch fundamental metrics one stock at a time using yfinance.
    For full NIFTY 500 this can take time, so test with --limit first.
    """
    rows = []
    symbols = list(symbols)

    for i, symbol in enumerate(symbols, start=1):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}

            rows.append(
                {
                    "Yahoo Symbol": symbol,
                    "company_name_yf": _safe_get(info, "longName"),
                    "sector": _safe_get(info, "sector"),
                    "industry_yf": _safe_get(info, "industry"),
                    "market_cap": _safe_get(info, "marketCap"),
                    "current_price": _safe_get(info, "currentPrice", _safe_get(info, "regularMarketPrice")),
                    "trailing_pe": _safe_get(info, "trailingPE"),
                    "forward_pe": _safe_get(info, "forwardPE"),
                    "price_to_book": _safe_get(info, "priceToBook"),
                    "enterprise_to_revenue": _safe_get(info, "enterpriseToRevenue"),
                    "enterprise_to_ebitda": _safe_get(info, "enterpriseToEbitda"),
                    "profit_margin": _safe_get(info, "profitMargins"),
                    "operating_margin": _safe_get(info, "operatingMargins"),
                    "return_on_equity": _safe_get(info, "returnOnEquity"),
                    "return_on_assets": _safe_get(info, "returnOnAssets"),
                    "revenue_growth": _safe_get(info, "revenueGrowth"),
                    "earnings_growth": _safe_get(info, "earningsGrowth"),
                    "debt_to_equity": _safe_get(info, "debtToEquity"),
                    "dividend_yield": _safe_get(info, "dividendYield"),
                    "beta": _safe_get(info, "beta"),
                    "data_error": "",
                }
            )
        except Exception as exc:
            rows.append({"Yahoo Symbol": symbol, "data_error": str(exc)})

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    df = pd.DataFrame(rows)
    numeric_cols = [
        "market_cap",
        "current_price",
        "trailing_pe",
        "forward_pe",
        "price_to_book",
        "enterprise_to_revenue",
        "enterprise_to_ebitda",
        "profit_margin",
        "operating_margin",
        "return_on_equity",
        "return_on_assets",
        "revenue_growth",
        "earnings_growth",
        "debt_to_equity",
        "dividend_yield",
        "beta",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df
