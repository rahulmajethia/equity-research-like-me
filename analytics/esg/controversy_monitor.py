"""analytics/esg/controversy_monitor.py — News NLP for ESG controversies."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
from utils.logger import get_logger

log = get_logger(__name__)

CONTROVERSY_KEYWORDS = {
    "environmental": ["pollution","spill","violation","fine","contamination","deforestation"],
    "social":        ["labour","child labor","harassment","strike","discrimination","fatality"],
    "governance":    ["fraud","bribery","corruption","accounting","misappropriation","lawsuit"],
    "regulatory":    ["SEBI order","penalty","show cause","raid","CBI","ED probe"],
}


@dataclass
class ControversyResult:
    ticker: str
    controversy_score: float   # 0–100
    controversies: List[dict] = field(default_factory=list)
    most_severe_category: str = "none"
    narrative: str = ""


class ControversyMonitor:

    def scan(self, ticker: str, news_texts: List[str]) -> ControversyResult:
        found = []
        for text in news_texts:
            tl = text.lower()
            for category, keywords in CONTROVERSY_KEYWORDS.items():
                matches = [kw for kw in keywords if kw in tl]
                if matches:
                    found.append({"category": category, "keywords": matches, "text": text[:200]})

        score = min(100, len(found) * 15)
        worst = found[0]["category"] if found else "none"

        return ControversyResult(
            ticker=ticker, controversy_score=round(score, 1),
            controversies=found[:5], most_severe_category=worst,
            narrative=(f"{'No material controversies found.' if not found else f'{len(found)} controversy signals detected. Category: {worst}.'}")
        )
