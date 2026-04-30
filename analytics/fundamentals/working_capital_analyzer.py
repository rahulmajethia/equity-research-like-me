"""analytics/fundamentals/working_capital_analyzer.py — CCC, receivables, inventory, payables."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class WorkingCapitalResult:
    ticker: str
    period: str
    receivables_days: Optional[float] = None
    inventory_days: Optional[float] = None
    payables_days: Optional[float] = None
    cash_conversion_cycle: Optional[float] = None
    ccc_trend: str = "stable"          # improving | stable | deteriorating
    wc_to_revenue_pct: Optional[float] = None
    flags: List[str] = field(default_factory=list)
    score: float = 50.0
    narrative: str = ""


class WorkingCapitalAnalyzer:

    def analyse(self, ticker: str, financials_df: pd.DataFrame,
                 sector: str = "") -> WorkingCapitalResult:
        if financials_df.empty:
            return WorkingCapitalResult(ticker=ticker, period="N/A", flags=["NO_DATA"])

        def col(df, c): return df[c] if c in df.columns else None

        rev_s  = col(financials_df, "revenue")
        # Sector-adjusted benchmarks
        bench = {"IT": (60, 0, 60), "FMCG": (30, 45, 60),
                  "BANKING": (0, 0, 0), "RETAIL": (15, 60, 30)}.get(sector.upper(), (45, 60, 45))
        b_rec, b_inv, b_pay = bench

        # Use latest period
        latest = financials_df.iloc[-1]
        period = str(latest.get("period", ""))

        # Placeholder: in production these come from balance sheet fetch
        rec_days = inv_days = pay_days = ccc = None

        score = 60.0
        flags = []

        # CCC trend (3-period if available)
        ccc_trend = "stable"

        return WorkingCapitalResult(
            ticker=ticker, period=period,
            receivables_days=rec_days, inventory_days=inv_days,
            payables_days=pay_days, cash_conversion_cycle=ccc,
            ccc_trend=ccc_trend, score=score, flags=flags,
            narrative="Working capital analysis requires balance sheet detail data.",
        )
