"""analytics/global/dxy_impact_analyzer.py — Dollar index impact on sectors and earnings translation."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional, List
from utils.logger import get_logger

log = get_logger(__name__)

# Sector sensitivity to DXY move (per 1% DXY rise)
DXY_SECTOR_SENSITIVITY: Dict[str, float] = {
    "IT":        +0.8,   # USD revenues → INR translation gain
    "PHARMA":    +0.5,
    "METALS":    -0.6,   # Commodity prices fall in USD
    "ENERGY":    -0.4,
    "FMCG":      -0.2,   # Import costs rise
    "AUTO":      -0.3,
    "BANKING":   -0.3,   # FII outflows
    "CEMENT":    -0.1,
}


@dataclass
class DXYImpactResult:
    dxy_current: Optional[float]
    dxy_ytd_change_pct: Optional[float]
    inr_ytd_change_pct: Optional[float]
    sector: str
    pat_impact_ytd_pct: float
    verdict: str                    # tailwind | headwind | neutral
    sectors_benefiting: List[str] = field(default_factory=list)
    sectors_hurt: List[str] = field(default_factory=list)
    narrative: str = ""


class DXYImpactAnalyzer:

    def analyse(self, sector: str,
                 dxy_ytd_change_pct: float = 0.0,
                 inr_ytd_change_pct: float = 0.0,
                 revenue_usd_pct: float = 0.0,
                 dxy_current: Optional[float] = None) -> DXYImpactResult:

        sensitivity = DXY_SECTOR_SENSITIVITY.get(sector.upper(), 0.0)
        # Override with actual USD revenue exposure
        if revenue_usd_pct > 0:
            sensitivity = revenue_usd_pct / 100 * 1.2

        pat_impact = sensitivity * dxy_ytd_change_pct

        if pat_impact > 2:     verdict = "tailwind"
        elif pat_impact < -2:  verdict = "headwind"
        else:                  verdict = "neutral"

        benefiting = [s for s, v in DXY_SECTOR_SENSITIVITY.items() if v > 0]
        hurt       = [s for s, v in DXY_SECTOR_SENSITIVITY.items() if v < 0]

        narrative = (
            f"DXY YTD: {dxy_ytd_change_pct:+.1f}%. INR YTD: {inr_ytd_change_pct:+.1f}%. "
            f"{sector} PAT impact YTD: {pat_impact:+.1f}% ({verdict}). "
            f"{'USD revenue provides natural hedge.' if revenue_usd_pct > 30 else 'Limited natural hedge.'}"
        )

        return DXYImpactResult(
            dxy_current=dxy_current, dxy_ytd_change_pct=dxy_ytd_change_pct,
            inr_ytd_change_pct=inr_ytd_change_pct, sector=sector,
            pat_impact_ytd_pct=round(pat_impact, 2), verdict=verdict,
            sectors_benefiting=benefiting, sectors_hurt=hurt,
            narrative=narrative,
        )
