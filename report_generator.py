"""
Excel report generator for the NIFTY 500 Valuation Screener.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def _format_workbook(path: Path) -> None:
    wb = load_workbook(path)
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for column_cells in ws.columns:
            max_length = 0
            col_letter = get_column_letter(column_cells[0].column)
            for cell in column_cells:
                try:
                    value = str(cell.value) if cell.value is not None else ""
                    max_length = max(max_length, len(value))
                except Exception:
                    pass
            ws.column_dimensions[col_letter].width = min(max(max_length + 2, 12), 35)

        ws.auto_filter.ref = ws.dimensions

    wb.save(path)


def create_excel_report(df: pd.DataFrame, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    main_cols = [
        "rank",
        "Symbol",
        "Yahoo Symbol",
        "Company Name",
        "sector",
        "Industry",
        "current_price",
        "market_cap",
        "trailing_pe",
        "forward_pe",
        "price_to_book",
        "enterprise_to_revenue",
        "enterprise_to_ebitda",
        "profit_margin",
        "return_on_equity",
        "revenue_growth",
        "earnings_growth",
        "debt_to_equity",
        "return_1y",
        "return_3m",
        "max_drawdown",
        "valuation_score",
        "quality_score",
        "growth_score",
        "debt_safety_score",
        "momentum_score",
        "final_score",
        "sector_rank",
        "valuation_label",
        "data_error",
    ]
    available_cols = [c for c in main_cols if c in df.columns]
    report_df = df[available_cols].copy()

    top_undervalued = report_df[
        report_df["valuation_label"].isin(["Potentially Undervalued Quality", "Value Watchlist"])
    ].head(25)

    overvalued = report_df[
        report_df["valuation_label"].isin(["Potentially Overvalued", "Weak Score / Avoid List"])
    ].sort_values("final_score", ascending=True).head(25)

    sector_summary = (
        df.groupby("sector", dropna=False)
        .agg(
            stocks=("Yahoo Symbol", "count"),
            avg_final_score=("final_score", "mean"),
            avg_valuation_score=("valuation_score", "mean"),
            avg_quality_score=("quality_score", "mean"),
            median_pe=("trailing_pe", "median"),
            median_pb=("price_to_book", "median"),
        )
        .reset_index()
        .sort_values("avg_final_score", ascending=False)
    )

    methodology = pd.DataFrame(
        {
            "Component": [
                "Valuation Score",
                "Quality Score",
                "Growth Score",
                "Debt Safety Score",
                "Momentum Score",
                "Final Score",
                "Important Warning",
            ],
            "Explanation": [
                "Rewards relatively lower P/E, forward P/E, P/B, EV/Sales, and EV/EBITDA.",
                "Rewards stronger profit margin, operating margin, ROE, and ROA.",
                "Rewards stronger revenue and earnings growth.",
                "Rewards lower debt-to-equity. Missing data may reduce confidence.",
                "Rewards stronger 1Y/3M returns and lower drawdown pressure.",
                "Weighted blend: valuation 30%, quality 25%, growth 20%, debt 15%, momentum 10%.",
                "Educational model only. Verify with annual reports, exchange filings, and professional judgment.",
            ],
        }
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        report_df.to_excel(writer, index=False, sheet_name="Full Screener")
        top_undervalued.to_excel(writer, index=False, sheet_name="Top Value Watchlist")
        overvalued.to_excel(writer, index=False, sheet_name="Overvalued Risk List")
        sector_summary.to_excel(writer, index=False, sheet_name="Sector Summary")
        methodology.to_excel(writer, index=False, sheet_name="Methodology")

    _format_workbook(output_path)
    return output_path
