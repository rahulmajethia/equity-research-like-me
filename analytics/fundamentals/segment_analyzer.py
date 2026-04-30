"""analytics/fundamentals/segment_analyzer.py — Revenue/EBIT by segment, cross-subsidisation detection."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class SegmentResult:
    ticker: str
    period: str
    segments: List[Dict]        # [{name, revenue_pct, ebit_pct, margin_pct, growth_pct}]
    hhi_concentration: float    # Herfindahl index — higher = more concentrated
    cross_subsidy_flag: bool    # One segment propping up another?
    fastest_growing: Optional[str] = None
    most_profitable: Optional[str] = None
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class SegmentAnalyzer:

    def analyse(self, ticker: str, period: str,
                 segment_data: List[Dict]) -> SegmentResult:
        """
        segment_data: list of dicts with keys:
          name, revenue_cr, ebit_cr, revenue_prev_cr (optional)
        """
        if not segment_data:
            return SegmentResult(ticker=ticker, period=period, segments=[],
                                  hhi_concentration=0, cross_subsidy_flag=False,
                                  narrative="No segment data available.")

        total_rev  = sum(s.get("revenue_cr", 0) for s in segment_data) or 1
        total_ebit = sum(s.get("ebit_cr", 0)    for s in segment_data) or 1

        segments = []
        for s in segment_data:
            rev   = s.get("revenue_cr", 0)
            ebit  = s.get("ebit_cr", 0)
            rev_p = s.get("revenue_prev_cr")
            segments.append({
                "name":        s["name"],
                "revenue_pct": round(rev / total_rev * 100, 1),
                "ebit_pct":    round(ebit / total_ebit * 100, 1) if total_ebit else None,
                "margin_pct":  round(ebit / rev * 100, 1) if rev else None,
                "growth_pct":  round((rev/rev_p - 1)*100, 1) if rev_p and rev_p > 0 else None,
            })

        hhi = sum((s["revenue_pct"]/100)**2 for s in segments)

        # Cross-subsidy: high-revenue low-margin segment funding losses
        cross_sub = any(
            s["margin_pct"] is not None and s["margin_pct"] < 0
            and s["revenue_pct"] > 15
            for s in segments
        )

        flags = []
        if hhi > 0.6:  flags.append("HIGH_CONCENTRATION")
        if cross_sub:  flags.append("CROSS_SUBSIDISATION")

        fastest = max(segments, key=lambda x: x.get("growth_pct") or -999)["name"]
        most_profitable = max(segments, key=lambda x: x.get("margin_pct") or -999)["name"]

        return SegmentResult(
            ticker=ticker, period=period, segments=segments,
            hhi_concentration=round(hhi, 3), cross_subsidy_flag=cross_sub,
            fastest_growing=fastest, most_profitable=most_profitable,
            flags=flags,
            narrative=self._narrative(segments, flags, fastest, most_profitable),
        )

    def _narrative(self, segments, flags, fastest, most_profitable) -> str:
        n = len(segments)
        primary = segments[0]["name"] if segments else "unknown"
        return (f"{n}-segment business. Primary: {primary}. "
                f"Fastest growth: {fastest}. Most profitable: {most_profitable}. "
                + (f"Concerns: {', '.join(flags)}." if flags else ""))
