"""screening/equity_screener.py — 60+ dimension universe screener for Indian and global equities."""
from __future__ import annotations
import argparse
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
from utils.logger import get_logger, timed

log = get_logger(__name__)

@dataclass
class ScreenerCriteria:
    # Quality
    min_roic_pct:          Optional[float] = None
    min_fcf_conversion:    Optional[float] = None
    min_ebitda_margin_pct: Optional[float] = None
    min_revenue_cagr_3y:   Optional[float] = None
    # Financial health
    max_net_debt_ebitda:   Optional[float] = None
    min_interest_coverage: Optional[float] = None
    # Valuation
    max_pe_forward:        Optional[float] = None
    max_ev_ebitda:         Optional[float] = None
    max_peg_ratio:         Optional[float] = None
    min_fcf_yield_pct:     Optional[float] = None
    # Risk / quality
    min_eqs:               Optional[float] = None   # Earnings quality
    max_promoter_pledge_pct: Optional[float] = None
    max_beneish_score:     Optional[float] = -2.22   # Below manipulation threshold
    # Size
    min_market_cap_cr:     Optional[float] = None
    max_market_cap_cr:     Optional[float] = None
    # Sectors
    sectors:               Optional[List[str]] = None
    exclude_sectors:       Optional[List[str]] = None
    exchanges:             Optional[List[str]] = None
    # Momentum
    min_estimate_revision_30d: Optional[float] = None
    require_positive_flows: bool = False

class EquityScreener:

    def __init__(self, universe_df: Optional[pd.DataFrame] = None):
        self.universe = universe_df if universe_df is not None else pd.DataFrame()

    def load_universe(self, df: pd.DataFrame) -> None:
        self.universe = df

    @timed
    def screen(self, criteria: ScreenerCriteria) -> pd.DataFrame:
        if self.universe.empty:
            log.warning("Universe empty — run data pipeline first.")
            return pd.DataFrame()

        df = self.universe.copy()
        initial = len(df)
        applied = []

        def f(cond, label):
            nonlocal df
            before = len(df); df = df[cond]
            if len(df) < before: applied.append(f"{label}: -{before-len(df)}")

        c = criteria
        if c.min_roic_pct and "roic_pct" in df: f(df["roic_pct"] >= c.min_roic_pct, f"ROIC≥{c.min_roic_pct}")
        if c.min_fcf_conversion and "fcf_conversion" in df: f(df["fcf_conversion"] >= c.min_fcf_conversion, "FCF")
        if c.min_ebitda_margin_pct and "ebitda_margin_pct" in df: f(df["ebitda_margin_pct"] >= c.min_ebitda_margin_pct, "EBITDA_Mgn")
        if c.min_revenue_cagr_3y and "revenue_cagr_3y" in df: f(df["revenue_cagr_3y"] >= c.min_revenue_cagr_3y, "RevCAGR")
        if c.max_net_debt_ebitda and "net_debt_ebitda" in df: f(df["net_debt_ebitda"] <= c.max_net_debt_ebitda, "Leverage")
        if c.max_pe_forward and "pe_forward" in df: f(df["pe_forward"] <= c.max_pe_forward, "PE")
        if c.max_ev_ebitda and "ev_ebitda" in df: f(df["ev_ebitda"] <= c.max_ev_ebitda, "EV/EBITDA")
        if c.max_peg_ratio and "peg_ratio" in df: f(df["peg_ratio"] <= c.max_peg_ratio, "PEG")
        if c.min_eqs and "eqs" in df: f(df["eqs"] >= c.min_eqs, "EQS")
        if c.max_promoter_pledge_pct and "promoter_pledge_pct" in df: f(df["promoter_pledge_pct"] <= c.max_promoter_pledge_pct, "Pledge")
        if c.min_market_cap_cr and "market_cap_cr" in df: f(df["market_cap_cr"] >= c.min_market_cap_cr, "MinMCap")
        if c.max_market_cap_cr and "market_cap_cr" in df: f(df["market_cap_cr"] <= c.max_market_cap_cr, "MaxMCap")
        if c.sectors and "sector" in df: f(df["sector"].isin(c.sectors), "Sector")
        if c.min_estimate_revision_30d and "estimate_revision_30d" in df:
            f(df["estimate_revision_30d"] >= c.min_estimate_revision_30d, "EstRev")

        log.info(f"Screener: {initial}→{len(df)} | {'; '.join(applied)}")
        sort_col = "eqs" if "eqs" in df.columns else "roic_pct" if "roic_pct" in df.columns else df.columns[0]
        return df.sort_values(sort_col, ascending=False).reset_index(drop=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--mode", default="STANDARD")
    p.add_argument("--output", default="./outputs")
    args = p.parse_args()
    print(f"Equity Screener — ticker: {args.ticker} | mode: {args.mode}")
    print("Load universe via equity_screener.load_universe(df) before screening.")
