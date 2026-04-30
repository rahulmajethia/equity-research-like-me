"""data/ingestion/fetch_news.py — RSS/scrape news for company + sector sentiment."""
from __future__ import annotations
import time, datetime as dt, re
from dataclasses import dataclass, field
from typing import List, Optional
import requests
from utils.logger import get_logger

log = get_logger(__name__)

NEWS_SOURCES = [
    {"name": "ET Markets",    "rss": "https://economictimes.indiatimes.com/markets/stocks/news/rssfeeds/2146842.cms"},
    {"name": "Mint Markets",  "rss": "https://www.livemint.com/rss/markets"},
    {"name": "MC News",       "rss": "https://www.moneycontrol.com/rss/business.xml"},
    {"name": "BS Markets",    "rss": "https://www.business-standard.com/rss/markets-106.rss"},
    {"name": "Reuters India", "rss": "https://feeds.reuters.com/reuters/INbusinessNews"},
]

POSITIVE_WORDS = ["beat","upgrade","outperform","record","strong","growth",
                   "win","order","approval","launch","expansion","profit","raise"]
NEGATIVE_WORDS = ["miss","downgrade","underperform","loss","cut","fraud","probe",
                   "recall","penalty","debt","default","delay","resign","exit"]


@dataclass
class NewsItem:
    source: str
    title: str
    url: str
    published: Optional[dt.date]
    sentiment_score: float   # -1 to +1
    relevance_score: float   # 0–1 to query company/sector
    keywords: List[str] = field(default_factory=list)


class NewsFetcher:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "EquityResearch/1.0"})

    def fetch(self, company_name: str,
               sector: Optional[str] = None,
               max_per_source: int = 20) -> List[NewsItem]:
        items = []
        for source in NEWS_SOURCES:
            try:
                import feedparser
                feed = feedparser.parse(source["rss"])
                for entry in feed.entries[:max_per_source]:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "")
                    text = title + " " + summary
                    relevance = self._relevance(text, company_name, sector)
                    if relevance < 0.2:
                        continue
                    items.append(NewsItem(
                        source=source["name"], title=title[:200],
                        url=entry.get("link", ""),
                        published=self._parse_date(entry),
                        sentiment_score=self._sentiment(text),
                        relevance_score=relevance,
                        keywords=self._extract_keywords(text),
                    ))
                time.sleep(0.2)
            except Exception as e:
                log.warning(f"News fetch failed for {source['name']}: {e}")
        return sorted(items, key=lambda x: x.relevance_score, reverse=True)

    def _relevance(self, text: str, company: str, sector: Optional[str]) -> float:
        text_lower = text.lower()
        score = 0.0
        for word in company.lower().split():
            if len(word) > 3 and word in text_lower:
                score += 0.5
        if sector and sector.lower() in text_lower:
            score += 0.2
        return min(1.0, score)

    def _sentiment(self, text: str) -> float:
        tl = text.lower()
        pos = sum(1 for w in POSITIVE_WORDS if w in tl)
        neg = sum(1 for w in NEGATIVE_WORDS if w in tl)
        total = pos + neg
        return round((pos - neg) / total, 2) if total else 0.0

    def _extract_keywords(self, text: str) -> List[str]:
        words = re.findall(r'\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\b', text)
        return list(set(words))[:8]

    def _parse_date(self, entry) -> Optional[dt.date]:
        try:
            import email.utils
            published = entry.get("published", "")
            if published:
                parsed = email.utils.parsedate_to_datetime(published)
                return parsed.date()
        except Exception:
            pass
        return None
