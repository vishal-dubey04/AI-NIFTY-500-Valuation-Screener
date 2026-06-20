# AI NIFTY 500 Valuation Screener

A Python-based Indian equity valuation screener that ranks NIFTY 500 stocks using valuation multiples, quality metrics, growth indicators, debt risk, and price momentum.

> Educational project only. Not investment advice.

## Why this project?

This project is designed for Equity Research, Investment Analyst, Portfolio Analyst, and Financial Analyst profiles. It converts raw market and fundamental data into a structured research-style Excel report and dashboard.

## Key Features

- Downloads NIFTY 500 constituents where possible
- Fetches financial metrics using `yfinance`
- Calculates valuation score using P/E, forward P/E, P/B, EV/Sales, EV/EBITDA
- Calculates quality score using margins, ROE, and ROA
- Calculates growth score using revenue and earnings growth
- Calculates debt safety score using debt-to-equity
- Calculates momentum score using 1Y return, 3M return, and max drawdown
- Generates Excel report with multiple sheets
- Provides Streamlit dashboard

## Folder Structure

```text
AI_NIFTY_500_Valuation_Screener/
│
├── main.py
├── app.py
├── config.py
├── data_fetcher.py
├── scoring_engine.py
├── report_generator.py
├── requirements.txt
├── README.md
├── DISCLAIMER.md
│
├── inputs/
│   └── nifty500_manual.csv
│
└── outputs/
    └── generated reports
```

## Setup

```bash
conda create -n nifty500_screener python=3.11 -y
conda activate nifty500_screener
pip install -r requirements.txt
```

## Run Test Version

Start with 50 stocks first:

```bash
python main.py --limit 50
```

Run with local sample list only:

```bash
python main.py --source local --limit 10
```

Run full available list:

```bash
python main.py --full
```

## Start Dashboard

```bash
streamlit run app.py
```

## Excel Output Sheets

- Full Screener
- Top Value Watchlist
- Overvalued Risk List
- Sector Summary
- Methodology

## Scoring Methodology

| Component | Weight |
|---|---:|
| Valuation Score | 30% |
| Quality Score | 25% |
| Growth Score | 20% |
| Debt Safety Score | 15% |
| Momentum Score | 10% |

## Resume Line

Developed a Python-based NIFTY 500 Valuation Screener to rank listed Indian equities using valuation multiples, profitability, growth, debt risk, momentum, and sector-wise scoring.

## LinkedIn Post Draft

Built an AI NIFTY 500 Valuation Screener using Python to analyze and rank Indian equities based on valuation, quality, growth, leverage, and momentum indicators.

The tool generates a structured Excel report and dashboard with stock-wise rankings, sector summaries, value watchlists, and overvaluation risk flags. This project helped me strengthen my practical understanding of equity research, financial analysis, market-wide screening, and Python-based investment analytics.

Key features:
- NIFTY 500 stock universe
- P/E, P/B, EV/Sales, EV/EBITDA valuation scoring
- Profitability and growth scoring
- Debt risk analysis
- Momentum and drawdown metrics
- Excel research report
- Streamlit dashboard

Disclaimer: This project is for educational and research purposes only and does not constitute investment advice.

## Disclaimer

This project is for educational and research purposes only. It is not investment advice or a buy/sell/hold recommendation.
