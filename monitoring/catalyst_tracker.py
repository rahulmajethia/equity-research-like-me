"""monitoring/catalyst_tracker.py — Upcoming catalyst calendar: results, AGM, capex, product launches."""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class Catalyst:
    ticker: str
    event_type: str     # RESULTS | AGM | CAPEX | PRODUCT_LAUNCH | REGULATORY | ANALYST_DAY | CONCALL
    expected_date: Optional[dt.date]
    description: str
    impact: str         # HIGH | MEDIUM | LOW
    direction: str      # POSITIVE | NEUTRAL | NEGATIVE | BINARY
    days_away: Optional[int] = None

class CatalystTracker:

    def build_calendar(self, ticker: str, sector: str,
                        next_results_date: Optional[dt.date] = None,
                        custom_catalysts: Optional[List[dict]] = None) -> List[Catalyst]:
        today = dt.date.today()
        catalysts = []

        # Results
        if next_results_date:
            days = (next_results_date - today).days
            catalysts.append(Catalyst(
                ticker=ticker, event_type="RESULTS",
                expected_date=next_results_date,
                description=f"Quarterly earnings release — {next_results_date.strftime('%d %b %Y')}",
                impact="HIGH", direction="BINARY", days_away=days))

        # Sector-specific catalysts
        sector_events = {
            "IT":     [("DEAL_WIN","Large deal announcement — positive for revenue visibility","MEDIUM","POSITIVE"),
                        ("ANALYST_DAY","Annual analyst/investor day — guidance reset","MEDIUM","BINARY")],
            "PHARMA": [("FDA_OUTCOME","USFDA inspection outcome","HIGH","BINARY"),
                        ("PRODUCT_LAUNCH","New product launch in US/India market","MEDIUM","POSITIVE")],
            "BANKING":[("ASSET_QUALITY","Quarterly NPA/credit cost disclosure","HIGH","BINARY"),
                        ("RBI_POLICY","RBI monetary policy decision","MEDIUM","BINARY")],
            "AUTO":   [("MONTHLY_VOLUMES","Monthly wholesale volume data (1st of month)","MEDIUM","BINARY"),
                        ("EV_LAUNCH","New EV model launch","MEDIUM","POSITIVE")],
            "METALS": [("LME_MOVE","LME commodity price move >5%","HIGH","BINARY"),
                        ("CHINA_DATA","China PMI/demand data","MEDIUM","BINARY")],
        }
        for evt_type, desc, impact, direction in sector_events.get(sector.upper(), []):
            catalysts.append(Catalyst(
                ticker=ticker, event_type=evt_type,
                expected_date=None, description=desc,
                impact=impact, direction=direction))

        # Custom
        if custom_catalysts:
            for c in custom_catalysts:
                catalysts.append(Catalyst(ticker=ticker, **c))

        return sorted([c for c in catalysts if c.impact == "HIGH"] +
                       [c for c in catalysts if c.impact != "HIGH"],
                       key=lambda x: x.days_away or 999)
