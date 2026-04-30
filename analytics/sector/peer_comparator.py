"""analytics/sector/peer_comparator.py — Side-by-side normalised peer comparison."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import pandas as pd
import numpy as np
from utils.logger import get_logger, timed

log = get_logger(__name__)


@dataclass
class PeerComparisonResult:
    subject_ticker: str
    sector: str
    peer_count: int
    ranking: Dict[str, int] = field(default_factory=dict)  # metric -> rank (1=best)
    overall_rank: int = 1
    composite_score: float = 50.0
    peer_table: Optional[pd.DataFrame] = None
    narrative: str = ""


class PeerComparator:

    QUALITY_METRICS = {
        "roic_pct":         ("higher", 0.25),
        "fcf_conversion":   ("higher", 0.15),
        "ebitda_margin_pct":("higher", 0.15),
        "revenue_growth_pct":("higher",0.20),
        "net_debt_to_ebitda":("lower", 0.10),
        "ev_ebitda":        ("lower",  0.10),
        "pe_forward":       ("lower",  0.05),
    }

    @timed
    def compare(self, subject_ticker: str, sector: str,
                 all_companies: List[Dict]) -> PeerComparisonResult:
        """
        all_companies: list of dicts, first element = subject.
        Each dict: {ticker, roic_pct, fcf_conversion, ebitda_margin_pct,
                    revenue_growth_pct, net_debt_to_ebitda, ev_ebitda, pe_forward}
        """
        if not all_companies:
            return PeerComparisonResult(subject_ticker=subject_ticker, sector=sector,
                                         peer_count=0, narrative="No peer data.")

        df = pd.DataFrame(all_companies).set_index("ticker")
        rankings = {}
        scores   = pd.Series(0.0, index=df.index)

        for metric, (direction, weight) in self.QUALITY_METRICS.items():
            if metric not in df.columns: continue
            col = df[metric].dropna()
            if col.empty: continue
            ascending = (direction == "lower")
            ranked = col.rank(ascending=ascending, method="min")
            pct_score = (len(col) - ranked + 1) / len(col) * 100
            scores = scores.add(pct_score * weight, fill_value=0)
            if subject_ticker in ranked.index:
                rankings[metric] = int(ranked[subject_ticker])

        scores_norm = scores / scores.max() * 100 if scores.max() > 0 else scores
        sorted_scores = scores_norm.sort_values(ascending=False)
        overall_rank = int(sorted_scores.index.get_loc(subject_ticker) + 1) if subject_ticker in sorted_scores.index else len(all_companies)
        composite = float(scores_norm.get(subject_ticker, 50))

        return PeerComparisonResult(
            subject_ticker=subject_ticker, sector=sector,
            peer_count=len(all_companies) - 1,
            ranking=rankings, overall_rank=overall_rank,
            composite_score=round(composite, 1),
            peer_table=df.reset_index(),
            narrative=(f"{subject_ticker} ranks #{overall_rank} of {len(all_companies)} in {sector}. "
                       f"Composite quality score: {composite:.0f}/100.")
        )
