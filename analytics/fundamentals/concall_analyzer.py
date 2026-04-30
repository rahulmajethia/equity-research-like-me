"""analytics/fundamentals/concall_analyzer.py — Earnings call NLP: guidance quality, management tone."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)

BULLISH  = ["confident","strong","growth","outperform","record","expand","win",
             "increase","optimistic","momentum","accelerate","invest","opportunity"]
BEARISH  = ["cautious","headwind","challenge","uncertain","pressure","slow",
             "decline","defer","delay","reduce","concern","volatile","impact"]
HEDGES   = ["may","might","could","possibly","if","subject to","dependent on"]
CERTAIN  = ["will","expect","committed","confident","clear","definite"]
GUIDANCE_RAISE = ["raise","upgrade","increase.*guidance","revised.*upward","higher.*guidance"]
GUIDANCE_CUT   = ["reduce.*guidance","lower.*guidance","revised.*downward","cut.*guidance","withdraw"]


@dataclass
class ConCallAnalysis:
    ticker: str
    quarter: str
    sentiment_score: float          # -1 to +1
    sentiment_label: str            # Bullish | Neutral | Bearish
    confidence_score: float         # 0–100 (language certainty)
    guidance_direction: str         # raised | maintained | cut | withdrawn | none
    key_themes: List[str] = field(default_factory=list)
    forward_statements: List[str] = field(default_factory=list)
    management_quality_signal: float = 50.0   # 0–100
    word_count: int = 0
    vs_prior_quarter: Optional[str] = None
    flags: List[str] = field(default_factory=list)


class ConCallAnalyzer:

    def analyse(self, text: str, ticker: str, quarter: str,
                 prior: Optional[ConCallAnalysis] = None) -> ConCallAnalysis:
        if not text.strip():
            return ConCallAnalysis(ticker=ticker, quarter=quarter,
                                    sentiment_score=0, sentiment_label="Neutral",
                                    confidence_score=50, guidance_direction="none",
                                    flags=["NO_TEXT"])
        tl = text.lower()
        # Sentiment
        bull = sum(1 for w in BULLISH if w in tl)
        bear = sum(1 for w in BEARISH if w in tl)
        total = bull + bear
        sentiment = round((bull - bear) / total, 3) if total else 0.0
        label = "Bullish" if sentiment > 0.15 else ("Bearish" if sentiment < -0.15 else "Neutral")

        # Confidence
        high = sum(1 for p in CERTAIN if p in tl)
        low  = sum(1 for p in HEDGES  if p in tl)
        conf = round(high / (high + low) * 100, 1) if (high + low) else 50.0

        # Guidance direction
        guidance = "none"
        if any(re.search(p, tl) for p in GUIDANCE_RAISE): guidance = "raised"
        elif any(re.search(p, tl) for p in GUIDANCE_CUT): guidance = "cut"
        elif "maintain" in tl or "reiterate" in tl:       guidance = "maintained"

        # Forward statements
        sentences = re.split(r'[.!?]', text)
        fwd_markers = ["expect","target","will achieve","guidance","outlook","aim","project"]
        fwd = [s.strip() for s in sentences
               if any(m in s.lower() for m in fwd_markers) and len(s.strip()) > 20][:5]

        # Key themes (sectors/topics mentioned)
        theme_map = {"AI": ["artificial intelligence","ai","machine learning"],
                     "EV": ["electric vehicle","ev","battery"],
                     "CAPEX": ["capital expenditure","capex","invest"],
                     "MARGIN": ["margin","profitability","cost"],
                     "EXPORTS": ["export","global","international"]}
        themes = [t for t, kws in theme_map.items() if any(k in tl for k in kws)]

        # MQ signal: raises guidance + high confidence = positive signal
        mq = 50.0
        if guidance == "raised":    mq += 20
        elif guidance == "cut":     mq -= 20
        mq += (conf - 50) * 0.3
        mq = min(100, max(0, mq))

        vs_prior = None
        if prior:
            delta = sentiment - prior.sentiment_score
            vs_prior = ("More bullish" if delta > 0.2 else "More cautious" if delta < -0.2 else "Unchanged")

        flags = []
        if guidance == "cut":                flags.append("GUIDANCE_CUT")
        if conf < 30:                        flags.append("LOW_MANAGEMENT_CONFIDENCE")
        if "resign" in tl or "step down" in tl: flags.append("MANAGEMENT_CHANGE_SIGNAL")

        return ConCallAnalysis(
            ticker=ticker, quarter=quarter,
            sentiment_score=sentiment, sentiment_label=label,
            confidence_score=conf, guidance_direction=guidance,
            key_themes=themes, forward_statements=fwd,
            management_quality_signal=mq, word_count=len(text.split()),
            vs_prior_quarter=vs_prior, flags=flags,
        )
