"""monitoring/drift_detector.py — Fundamental deterioration detection for equity positions."""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class DriftSignal:
    ticker: str; drift_type: str; severity: int   # 1–5
    description: str; current: float; baseline: float
    detected: dt.date; action: str   # watch | review | exit

@dataclass
class DriftReport:
    ticker: str; as_of: dt.date
    signals: List[DriftSignal] = field(default_factory=list)
    overall_severity: int = 0; is_drifting: bool = False

class DriftDetector:

    def detect(self, ticker: str, financials_df: pd.DataFrame,
                baseline_df: Optional[pd.DataFrame] = None) -> DriftReport:
        signals = []
        if financials_df.empty: return DriftReport(ticker=ticker, as_of=dt.date.today())

        latest = financials_df.iloc[-1]
        baseline = baseline_df.iloc[-1] if baseline_df is not None and not baseline_df.empty else \
                    (financials_df.iloc[0] if len(financials_df) >= 4 else None)

        def chk(metric, threshold_pct, direction="down", sev=3):
            if baseline is None or metric not in latest.index or metric not in baseline.index: return
            curr = float(latest[metric]) if pd.notna(latest[metric]) else None
            base = float(baseline[metric]) if pd.notna(baseline[metric]) else None
            if curr is None or base is None or base == 0: return
            chg = (curr - base) / abs(base) * 100
            if (direction == "down" and chg < -threshold_pct) or \
               (direction == "up"   and chg >  threshold_pct):
                signals.append(DriftSignal(
                    ticker=ticker, drift_type=metric, severity=sev,
                    description=f"{metric}: {base:.1f}→{curr:.1f} ({chg:+.1f}%)",
                    current=curr, baseline=base, detected=dt.date.today(),
                    action="review" if sev >= 3 else "watch"))

        chk("roic_pct",       threshold_pct=5,  direction="down", sev=3)
        chk("ebitda_margin_pct", threshold_pct=3, direction="down", sev=3)
        chk("fcf_conversion", threshold_pct=15, direction="down", sev=4)
        chk("net_debt",       threshold_pct=50, direction="up",   sev=3)
        chk("revenue",        threshold_pct=10, direction="down", sev=4)

        overall = max((s.severity for s in signals), default=0)
        return DriftReport(ticker=ticker, as_of=dt.date.today(),
                            signals=signals, overall_severity=overall,
                            is_drifting=overall >= 3)
