"""data/processing/peer_normalizer.py — Cross-company normalisation for apples-to-apples comparison."""
from __future__ import annotations
from typing import List, Dict
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)


class PeerNormalizer:
    """Normalise financial ratios across companies for direct comparison."""

    def normalise_to_percentile(self, df: pd.DataFrame,
                                  metric_cols: List[str],
                                  invert_cols: List[str] = None) -> pd.DataFrame:
        """
        Convert absolute values to percentile ranks (0–100) within the peer group.
        invert_cols: metrics where lower is better (e.g. P/E, debt/equity).
        """
        invert_cols = invert_cols or []
        result = df.copy()
        for col in metric_cols:
            if col not in df.columns:
                continue
            series = df[col].dropna()
            if len(series) < 2:
                continue
            if col in invert_cols:
                result[f"{col}_pct"] = df[col].rank(ascending=False, pct=True) * 100
            else:
                result[f"{col}_pct"] = df[col].rank(ascending=True, pct=True) * 100
        return result

    def composite_quality_score(self, df: pd.DataFrame) -> pd.Series:
        """Weighted composite score across key quality metrics."""
        score_cols = {
            "roic_pct_pct":       0.25,
            "fcf_conversion_pct": 0.15,
            "ebitda_margin_pct_pct": 0.15,
            "debt_to_equity_pct": 0.10,   # already inverted
            "revenue_growth_pct": 0.20,
            "interest_coverage_pct": 0.15,
        }
        score = pd.Series(0.0, index=df.index)
        total_w = 0.0
        for col, w in score_cols.items():
            if col in df.columns:
                score += df[col].fillna(50) * w
                total_w += w
        if total_w > 0:
            score = score / total_w
        return score.round(1)
