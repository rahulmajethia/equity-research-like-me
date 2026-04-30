"""nlp/annual_report_parser.py — Annual report MD&A NLP: quality signals, auditor flags."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)

AUDITOR_FLAGS = ["emphasis of matter","qualification","going concern","material uncertainty",
                  "except for","subject to","unable to obtain"]
STRATEGY_TERMS = ["expand","invest","launch","acquire","partner","divest","restructure"]
RISK_TERMS     = ["competition","regulatory","commodity","concentration","litigation","cyber"]

@dataclass
class AnnualReportAnalysis:
    ticker: str; year: str
    mda_quality_score: float          # 0–100
    auditor_flags: List[str] = field(default_factory=list)
    has_going_concern: bool = False
    strategy_themes: List[str] = field(default_factory=list)
    disclosed_risks: List[str] = field(default_factory=list)
    boilerplate_ratio: float = 0.0    # 0–1 (high = low quality disclosure)
    word_count: int = 0
    narrative: str = ""

class AnnualReportParser:

    def analyse(self, text: str, ticker: str, year: str) -> AnnualReportAnalysis:
        if not text.strip():
            return AnnualReportAnalysis(ticker=ticker, year=year, mda_quality_score=0,
                                         narrative="No text provided.")
        tl = text.lower()
        audit_flags = [f for f in AUDITOR_FLAGS if f in tl]
        going_concern = "going concern" in tl
        strategy = [t for t in STRATEGY_TERMS if t in tl]
        risks = [t for t in RISK_TERMS if t in tl]

        # Quality: penalise boilerplate phrases
        boilerplate_phrases = ["as mentioned earlier","as stated above","refer to note",
                                "as per accounting standards"]
        bp_count = sum(tl.count(p) for p in boilerplate_phrases)
        words = len(text.split())
        bp_ratio = min(1.0, bp_count / max(words / 100, 1))

        score = 70.0
        score -= len(audit_flags) * 15
        if going_concern: score -= 30
        score += min(15, len(strategy) * 3)
        score += min(10, len(risks) * 2)
        score -= bp_ratio * 20
        score = round(max(0, min(100, score)), 1)

        return AnnualReportAnalysis(
            ticker=ticker, year=year, mda_quality_score=score,
            auditor_flags=audit_flags, has_going_concern=going_concern,
            strategy_themes=strategy[:5], disclosed_risks=risks[:5],
            boilerplate_ratio=round(bp_ratio, 3), word_count=words,
            narrative=(f"MD&A quality: {score:.0f}/100. "
                       + (f"AUDITOR FLAGS: {', '.join(audit_flags)}. " if audit_flags else "")
                       + (f"Going concern noted! " if going_concern else "")
                       + f"Strategy themes: {', '.join(strategy[:3])}. "
                       + f"Risk disclosures: {', '.join(risks[:3])}."))
