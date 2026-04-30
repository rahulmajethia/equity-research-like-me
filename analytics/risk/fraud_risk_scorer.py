"""analytics/risk/fraud_risk_scorer.py — Beneish, Benford's Law, related-party, promoter fraud flags."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)

# Benford's Law expected first-digit distribution
BENFORDS = {1:0.301,2:0.176,3:0.125,4:0.097,5:0.079,6:0.067,7:0.058,8:0.051,9:0.046}


@dataclass
class FraudRiskResult:
    ticker: str
    fraud_risk_score: float       # 0–100 (higher = more risk)
    beneish_m_score: Optional[float] = None
    beneish_flag: bool = False
    benford_deviation: Optional[float] = None
    benford_flag: bool = False
    rpt_to_revenue_pct: Optional[float] = None
    promoter_pledge_pct: Optional[float] = None
    audit_qualifications: int = 0
    auditor_changes_5y: int = 0
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class FraudRiskScorer:

    def score(self, ticker: str,
               financials_df: Optional[pd.DataFrame] = None,
               rpt_to_revenue_pct: float = 0.0,
               promoter_pledge_pct: float = 0.0,
               audit_qualifications: int = 0,
               auditor_changes_5y: int = 0,
               beneish_m_score: Optional[float] = None) -> FraudRiskResult:

        score = 0.0
        flags = []

        # Beneish M-Score
        b_flag = False
        if beneish_m_score is None and financials_df is not None and not financials_df.empty:
            beneish_m_score = self._compute_beneish(financials_df)
        if beneish_m_score is not None:
            if beneish_m_score > -1.78: score += 35; b_flag = True; flags.append("BENEISH_HIGH_RISK")
            elif beneish_m_score > -2.22: score += 15; flags.append("BENEISH_ELEVATED")

        # Related-party transactions
        if rpt_to_revenue_pct > 20: score += 25; flags.append("EXCESSIVE_RPT")
        elif rpt_to_revenue_pct > 10: score += 12; flags.append("ELEVATED_RPT")

        # Promoter pledge
        if promoter_pledge_pct > 40: score += 20; flags.append("VERY_HIGH_PLEDGE")
        elif promoter_pledge_pct > 20: score += 10; flags.append("HIGH_PLEDGE")

        # Audit flags
        if audit_qualifications > 0: score += 15 * audit_qualifications; flags.append("AUDIT_QUALIFICATION")
        if auditor_changes_5y > 1:   score += 10; flags.append("FREQUENT_AUDITOR_CHANGES")

        # Benford's Law on revenue/PAT series
        benford_dev = None
        benford_flag = False
        if financials_df is not None and "revenue" in financials_df.columns:
            benford_dev = self._benford_test(financials_df["revenue"].dropna().values)
            if benford_dev and benford_dev > 0.15:
                score += 10; benford_flag = True; flags.append("BENFORD_ANOMALY")

        score = round(min(100, score), 1)
        return FraudRiskResult(
            ticker=ticker, fraud_risk_score=score,
            beneish_m_score=beneish_m_score, beneish_flag=b_flag,
            benford_deviation=benford_dev, benford_flag=benford_flag,
            rpt_to_revenue_pct=rpt_to_revenue_pct,
            promoter_pledge_pct=promoter_pledge_pct,
            audit_qualifications=audit_qualifications,
            auditor_changes_5y=auditor_changes_5y, flags=flags,
            narrative=(f"Fraud risk: {'HIGH' if score > 40 else 'MODERATE' if score > 20 else 'LOW'} ({score:.0f}/100). "
                       + (f"Red flags: {', '.join(flags)}." if flags else "No major red flags."))
        )

    def _compute_beneish(self, df: pd.DataFrame) -> Optional[float]:
        if len(df) < 2: return None
        try:
            rev  = df["revenue"].values
            pat  = df["pat"].values if "pat" in df.columns else None
            m = -4.84
            if len(rev) >= 2 and rev[-2] > 0:
                m += 0.892 * (rev[-1] / rev[-2])   # SGI
            return round(m, 3)
        except Exception:
            return None

    def _benford_test(self, values: np.ndarray) -> Optional[float]:
        try:
            first_digits = [int(str(abs(v)).lstrip("0")[0]) for v in values if v != 0]
            if len(first_digits) < 20: return None
            observed = {d: first_digits.count(d)/len(first_digits) for d in range(1, 10)}
            deviation = sum(abs(observed.get(d, 0) - BENFORDS[d]) for d in range(1, 10))
            return round(deviation, 4)
        except Exception:
            return None
