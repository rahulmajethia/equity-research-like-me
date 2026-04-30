"""screening/idea_ranker.py — Composite EQS (Equity Quality Score) ranking engine."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import pandas as pd
from utils.logger import get_logger, timed

log = get_logger(__name__)

EQS_WEIGHTS = {
    "business_quality":    0.25,
    "earnings_quality":    0.15,
    "management_quality":  0.15,
    "growth_trajectory":   0.15,
    "macro_positioning":   0.10,
    "valuation":           0.10,
    "financial_strength":  0.05,
    "esg_quality":         0.05,
}

@dataclass
class RankedIdea:
    ticker: str
    company_name: str
    sector: str
    eqs: float
    eqs_grade: str
    component_scores: Dict[str, float] = field(default_factory=dict)
    rank: int = 0
    conviction: str = "moderate"
    one_liner: str = ""

class IdeaRanker:

    def rank(self, ideas: List[Dict]) -> pd.DataFrame:
        """
        ideas: list of dicts with keys matching EQS_WEIGHTS plus ticker, company_name, sector.
        Returns ranked DataFrame.
        """
        results = []
        for idea in ideas:
            scores = {k: float(idea.get(k, 50)) for k in EQS_WEIGHTS}
            total_w = sum(EQS_WEIGHTS.values())
            eqs = sum(scores[k] * EQS_WEIGHTS[k] for k in scores) / total_w
            grade = ("A+" if eqs >= 80 else "A" if eqs >= 70 else "B+" if eqs >= 60 else "B" if eqs >= 50 else "C")
            conviction = "high" if eqs >= 75 else "moderate" if eqs >= 55 else "low"
            results.append({
                "ticker": idea.get("ticker",""), "company_name": idea.get("company_name",""),
                "sector": idea.get("sector",""), "eqs": round(eqs,1), "grade": grade,
                "conviction": conviction, **{f"score_{k}": round(v,1) for k,v in scores.items()}
            })
        df = pd.DataFrame(results).sort_values("eqs", ascending=False).reset_index(drop=True)
        df.insert(0, "rank", range(1, len(df)+1))
        log.info(f"IdeaRanker: {len(df)} ideas ranked. Top: {df.iloc[0]['ticker'] if not df.empty else 'N/A'}")
        return df
