"""
AI NIFTY 500 Valuation Screener

Run examples:
    python main.py --limit 50
    python main.py --full
    python main.py --source local --limit 10

Output:
    outputs/nifty500_valuation_screener.xlsx
    outputs/nifty500_valuation_screener.csv
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import OUTPUT_DIR
from data_fetcher import fetch_fundamental_metrics, fetch_price_metrics, load_nifty500_constituents
from report_generator import create_excel_report
from scoring_engine import add_sector_ranks, calculate_scores


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI NIFTY 500 Valuation Screener")
    parser.add_argument("--limit", type=int, default=50, help="Number of stocks to scan for test run. Default: 50")
    parser.add_argument("--full", action="store_true", help="Scan full available NIFTY 500 list")
    parser.add_argument("--source", choices=["auto", "local"], default="auto", help="Constituent source")
    parser.add_argument("--sleep", type=float, default=0.15, help="Sleep seconds between yfinance fundamental calls")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("=" * 72)
    print("AI NIFTY 500 VALUATION SCREENER")
    print("Educational equity research project - not investment advice")
    print("=" * 72)

    constituents = load_nifty500_constituents(source=args.source)
    constituents = constituents.drop_duplicates(subset=["Yahoo Symbol"]).reset_index(drop=True)

    if not args.full:
        constituents = constituents.head(args.limit)
        print(f"Mode: TEST RUN | Stocks selected: {len(constituents)}")
    else:
        print(f"Mode: FULL RUN | Stocks selected: {len(constituents)}")

    symbols = constituents["Yahoo Symbol"].dropna().tolist()
    print("Fetching price metrics...")
    price_df = fetch_price_metrics(symbols, period="1y")

    print("Fetching fundamental metrics...")
    fundamental_df = fetch_fundamental_metrics(symbols, sleep_seconds=args.sleep)

    print("Combining data...")
    df = constituents.merge(fundamental_df, on="Yahoo Symbol", how="left")
    df = df.merge(price_df, on="Yahoo Symbol", how="left")

    if "current_price" in df.columns and "current_price_hist" in df.columns:
        df["current_price"] = df["current_price"].fillna(df["current_price_hist"])

    print("Calculating valuation scores...")
    scored = calculate_scores(df)
    scored = add_sector_ranks(scored)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    csv_path = OUTPUT_DIR / f"nifty500_valuation_screener_{timestamp}.csv"
    excel_path = OUTPUT_DIR / f"nifty500_valuation_screener_{timestamp}.xlsx"
    latest_csv = OUTPUT_DIR / "nifty500_valuation_screener_latest.csv"
    latest_excel = OUTPUT_DIR / "nifty500_valuation_screener_latest.xlsx"

    scored.to_csv(csv_path, index=False)
    scored.to_csv(latest_csv, index=False)
    create_excel_report(scored, excel_path)
    create_excel_report(scored, latest_excel)

    print("=" * 72)
    print("RUN COMPLETE")
    print(f"CSV Report   : {csv_path}")
    print(f"Excel Report : {excel_path}")
    print("=" * 72)

    display_cols = [
        "rank",
        "Symbol",
        "Company Name",
        "sector",
        "valuation_score",
        "quality_score",
        "growth_score",
        "debt_safety_score",
        "momentum_score",
        "final_score",
        "valuation_label",
    ]
    display_cols = [c for c in display_cols if c in scored.columns]
    print("\nTOP 15 STOCKS BY FINAL SCORE")
    print(scored[display_cols].head(15).to_string(index=False))


if __name__ == "__main__":
    main()
