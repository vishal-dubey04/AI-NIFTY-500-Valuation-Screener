"""
Rule-based valuation and quality scoring engine.

Important:
- This is not a prediction model.
- It ranks stocks using relative valuation, growth, quality, leverage, and momentum.
- Lower multiples are rewarded only after controlling through other quality/growth scores.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import MIN_REQUIRED_NON_NULL_SCORE_COLUMNS, SCORING_WEIGHTS


def _clip_series(s: pd.Series, lower_q: float = 0.02, upper_q: float = 0.98) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    if s.dropna().empty:
        return s
    lo = s.quantile(lower_q)
    hi = s.quantile(upper_q)
    return s.clip(lower=lo, upper=hi)


def _percentile_score(s: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Return percentile score from 0 to 100."""
    s = _clip_series(s)
    if s.dropna().nunique() <= 1:
        return pd.Series(np.nan, index=s.index)
    rank = s.rank(pct=True, na_option="keep") * 100
    if not higher_is_better:
        rank = 100 - rank
    return rank


def _mean_available(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    available = [c for c in cols if c in df.columns]
    if not available:
        return pd.Series(np.nan, index=df.index)
    return df[available].mean(axis=1, skipna=True)


def calculate_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Clean impossible / misleading values for valuation multiples.
    for col in ["trailing_pe", "forward_pe", "price_to_book", "enterprise_to_revenue", "enterprise_to_ebitda"]:
        if col in df.columns:
            df.loc[df[col] <= 0, col] = np.nan

    # Lower multiples are better.
    df["trailing_pe_score"] = _percentile_score(df.get("trailing_pe", np.nan), higher_is_better=False)
    df["forward_pe_score"] = _percentile_score(df.get("forward_pe", np.nan), higher_is_better=False)
    df["pb_score"] = _percentile_score(df.get("price_to_book", np.nan), higher_is_better=False)
    df["ev_sales_score"] = _percentile_score(df.get("enterprise_to_revenue", np.nan), higher_is_better=False)
    df["ev_ebitda_score"] = _percentile_score(df.get("enterprise_to_ebitda", np.nan), higher_is_better=False)
    df["valuation_score"] = _mean_available(
        df,
        ["trailing_pe_score", "forward_pe_score", "pb_score", "ev_sales_score", "ev_ebitda_score"],
    )

    # Higher profitability/returns are better.
    df["profit_margin_score"] = _percentile_score(df.get("profit_margin", np.nan), higher_is_better=True)
    df["operating_margin_score"] = _percentile_score(df.get("operating_margin", np.nan), higher_is_better=True)
    df["roe_score"] = _percentile_score(df.get("return_on_equity", np.nan), higher_is_better=True)
    df["roa_score"] = _percentile_score(df.get("return_on_assets", np.nan), higher_is_better=True)
    df["quality_score"] = _mean_available(
        df,
        ["profit_margin_score", "operating_margin_score", "roe_score", "roa_score"],
    )

    # Higher growth is better, but extreme growth is clipped.
    df["revenue_growth_score"] = _percentile_score(df.get("revenue_growth", np.nan), higher_is_better=True)
    df["earnings_growth_score"] = _percentile_score(df.get("earnings_growth", np.nan), higher_is_better=True)
    df["growth_score"] = _mean_available(df, ["revenue_growth_score", "earnings_growth_score"])

    # Lower debt-to-equity is better. Missing debt data is neutral-ish, not zero.
    df["debt_safety_score"] = _percentile_score(df.get("debt_to_equity", np.nan), higher_is_better=False)

    # Momentum combines 1Y and 3M trend with drawdown control.
    df["return_1y_score"] = _percentile_score(df.get("return_1y", np.nan), higher_is_better=True)
    df["return_3m_score"] = _percentile_score(df.get("return_3m", np.nan), higher_is_better=True)
    df["drawdown_score"] = _percentile_score(df.get("max_drawdown", np.nan), higher_is_better=True)
    df["momentum_score"] = _mean_available(df, ["return_1y_score", "return_3m_score", "drawdown_score"])

    # Final score with weighted available components.
    score_cols = list(SCORING_WEIGHTS.keys())
    for col in score_cols:
        if col not in df.columns:
            df[col] = np.nan

    weighted_sum = pd.Series(0.0, index=df.index)
    weight_sum = pd.Series(0.0, index=df.index)
    for col, weight in SCORING_WEIGHTS.items():
        mask = df[col].notna()
        weighted_sum.loc[mask] += df.loc[mask, col] * weight
        weight_sum.loc[mask] += weight

    df["available_score_components"] = df[score_cols].notna().sum(axis=1)
    df["final_score"] = np.where(
        df["available_score_components"] >= MIN_REQUIRED_NON_NULL_SCORE_COLUMNS,
        weighted_sum / weight_sum.replace(0, np.nan),
        np.nan,
    )

    df["valuation_label"] = df.apply(_label_stock, axis=1)
    df["rank"] = df["final_score"].rank(method="dense", ascending=False, na_option="bottom").astype("Int64")

    return df.sort_values(["final_score", "valuation_score", "quality_score"], ascending=False)


def _label_stock(row: pd.Series) -> str:
    final = row.get("final_score", np.nan)
    valuation = row.get("valuation_score", np.nan)
    quality = row.get("quality_score", np.nan)
    growth = row.get("growth_score", np.nan)
    debt = row.get("debt_safety_score", np.nan)

    if pd.isna(final):
        return "Insufficient Data"

    if final >= 72 and valuation >= 58 and quality >= 50:
        return "Potentially Undervalued Quality"
    if final >= 65 and valuation >= 50:
        return "Value Watchlist"
    if final >= 60 and quality >= 65 and growth >= 55:
        return "Quality Growth Watchlist"
    if valuation <= 30 and final <= 50:
        return "Potentially Overvalued"
    if debt <= 25 and final <= 55:
        return "High Debt Risk Watchlist"
    if final < 45:
        return "Weak Score / Avoid List"
    return "Neutral / Further Research"


def add_sector_ranks(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    sector_col = "sector"
    if sector_col not in df.columns or df[sector_col].isna().all():
        df["sector_rank"] = pd.NA
        return df
    df["sector_rank"] = df.groupby(sector_col)["final_score"].rank(
        method="dense", ascending=False, na_option="bottom"
    ).astype("Int64")
    return df
