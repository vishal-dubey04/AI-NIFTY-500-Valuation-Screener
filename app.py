"""
Streamlit dashboard for AI NIFTY 500 Valuation Screener.

Run:
    streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

OUTPUT_FILE = Path("outputs/nifty500_valuation_screener_latest.csv")

st.set_page_config(page_title="AI NIFTY 500 Valuation Screener", layout="wide")

st.title("AI NIFTY 500 Valuation Screener")
st.caption("Educational equity research dashboard | Not investment advice")

if not OUTPUT_FILE.exists():
    st.warning("No report found yet. First run: python main.py --limit 50")
    st.stop()

df = pd.read_csv(OUTPUT_FILE)

for col in ["final_score", "valuation_score", "quality_score", "growth_score", "debt_safety_score", "momentum_score"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

left, middle, right = st.columns(3)
left.metric("Stocks Scanned", len(df))
middle.metric("Avg Final Score", f"{df['final_score'].mean():.1f}" if "final_score" in df else "NA")
right.metric("Potential Value Watchlist", int(df["valuation_label"].isin(["Potentially Undervalued Quality", "Value Watchlist"]).sum()) if "valuation_label" in df else 0)

st.sidebar.header("Filters")
sectors = sorted([s for s in df.get("sector", pd.Series(dtype=str)).dropna().unique()])
selected_sector = st.sidebar.multiselect("Sector", sectors, default=[])
labels = sorted([s for s in df.get("valuation_label", pd.Series(dtype=str)).dropna().unique()])
selected_label = st.sidebar.multiselect("Valuation Label", labels, default=[])
min_score = st.sidebar.slider("Minimum Final Score", 0, 100, 0)

filtered = df.copy()
if selected_sector:
    filtered = filtered[filtered["sector"].isin(selected_sector)]
if selected_label:
    filtered = filtered[filtered["valuation_label"].isin(selected_label)]
if "final_score" in filtered.columns:
    filtered = filtered[filtered["final_score"] >= min_score]

st.subheader("Screener Table")
show_cols = [
    "rank", "Symbol", "Company Name", "sector", "current_price", "trailing_pe", "price_to_book",
    "valuation_score", "quality_score", "growth_score", "debt_safety_score", "momentum_score", "final_score", "valuation_label"
]
show_cols = [c for c in show_cols if c in filtered.columns]
st.dataframe(filtered[show_cols].sort_values("final_score", ascending=False), use_container_width=True)

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Final Score by Sector")
    if "sector" in filtered.columns and "final_score" in filtered.columns:
        sector_df = filtered.groupby("sector", dropna=False)["final_score"].mean().reset_index().sort_values("final_score", ascending=False).head(15)
        fig = px.bar(sector_df, x="sector", y="final_score", title="Average Final Score - Top 15 Sectors")
        st.plotly_chart(fig, use_container_width=True)

with chart_col2:
    st.subheader("Valuation vs Quality")
    if {"valuation_score", "quality_score", "final_score"}.issubset(filtered.columns):
        fig = px.scatter(
            filtered,
            x="valuation_score",
            y="quality_score",
            size="final_score",
            color="valuation_label" if "valuation_label" in filtered.columns else None,
            hover_name="Symbol" if "Symbol" in filtered.columns else None,
            title="Valuation Score vs Quality Score",
        )
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Methodology")
st.write(
    "Final Score = Valuation 30% + Quality 25% + Growth 20% + Debt Safety 15% + Momentum 10%. "
    "The model is a rule-based screening framework, not a buy/sell recommendation."
)
