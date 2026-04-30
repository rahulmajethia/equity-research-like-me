"""analytics/global/geopolitical_risk_scorer.py — Tariff, sanctions, regulatory risk scoring."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class GeopoliticalRiskResult:
    ticker: str
    overall_risk_score: float       # 0–100 (higher = more risk)
    tariff_risk_score: float
    sanctions_risk_score: float
    regulatory_risk_score: float
    key_jurisdictions: List[str]
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class GeopoliticalRiskScorer:

    def score(self, ticker: str,
               revenue_us_pct: float = 0.0,
               revenue_china_pct: float = 0.0,
               revenue_russia_pct: float = 0.0,
               revenue_middle_east_pct: float = 0.0,
               sector: str = "",
               is_defense: bool = False,
               is_strategic_sector: bool = False) -> GeopoliticalRiskResult:

        flags = []
        tariff_risk = 0.0
        sanctions_risk = 0.0
        reg_risk = 20.0  # base

        # Tariff risk
        if revenue_us_pct > 30 and sector.upper() in ("METALS","PHARMA","CHEMICALS"):
            tariff_risk += 30; flags.append("US_TARIFF_EXPOSURE")
        if revenue_china_pct > 20:
            tariff_risk += 20; flags.append("CHINA_REVENUE_RISK")

        # Sanctions risk
        if revenue_russia_pct > 5:
            sanctions_risk += 40; flags.append("RUSSIA_SANCTIONS_RISK")

        # Regulatory
        if is_strategic_sector:  reg_risk += 20; flags.append("STRATEGIC_SECTOR_OVERSIGHT")
        if is_defense:           reg_risk += 15

        overall = (tariff_risk * 0.4 + sanctions_risk * 0.3 + reg_risk * 0.3)

        jurisdictions = []
        if revenue_us_pct > 10:    jurisdictions.append("US")
        if revenue_china_pct > 5:  jurisdictions.append("China")
        if revenue_russia_pct > 2: jurisdictions.append("Russia")
        if revenue_middle_east_pct > 5: jurisdictions.append("Middle East")

        return GeopoliticalRiskResult(
            ticker=ticker, overall_risk_score=round(min(100, overall), 1),
            tariff_risk_score=round(tariff_risk, 1),
            sanctions_risk_score=round(sanctions_risk, 1),
            regulatory_risk_score=round(reg_risk, 1),
            key_jurisdictions=jurisdictions, flags=flags,
            narrative=(f"Geopolitical risk: {'HIGH' if overall > 50 else 'MODERATE' if overall > 25 else 'LOW'}. "
                       f"Key jurisdictions: {', '.join(jurisdictions) or 'Domestic'}. "
                       + (f"Flags: {', '.join(flags)}." if flags else ""))
        )
