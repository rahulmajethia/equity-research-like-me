"""analytics/esg/carbon_footprint_analyzer.py — Scope 1/2/3 emissions, TCFD alignment, WACI."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)

# Sector average carbon intensities (tCO2e / ₹Cr revenue) — India context
SECTOR_INTENSITY: dict = {
    "METALS":  250, "CEMENT": 180, "ENERGY": 200, "CHEMICALS": 120,
    "AUTO": 45, "PHARMA": 30, "FMCG": 25, "IT": 8, "BANKING": 5, "RETAIL": 15,
}


@dataclass
class CarbonResult:
    ticker: str
    scope1_tco2e: Optional[float] = None
    scope2_tco2e: Optional[float] = None
    scope3_tco2e: Optional[float] = None
    total_emissions_tco2e: Optional[float] = None
    carbon_intensity: Optional[float] = None     # tCO2e / ₹Cr revenue
    sector_avg_intensity: Optional[float] = None
    vs_sector_pct: Optional[float] = None        # % above/below sector avg
    waci: Optional[float] = None                 # Weighted Avg Carbon Intensity
    net_zero_target_year: Optional[int] = None
    renewable_energy_pct: float = 0.0
    tcfd_aligned: bool = False
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class CarbonFootprintAnalyzer:

    def analyse(self, ticker: str, sector: str,
                 revenue_cr: float,
                 scope1: Optional[float] = None,
                 scope2: Optional[float] = None,
                 scope3: Optional[float] = None,
                 renewable_pct: float = 0.0,
                 net_zero_year: Optional[int] = None,
                 tcfd_aligned: bool = False) -> CarbonResult:

        total = (scope1 or 0) + (scope2 or 0) + (scope3 or 0)
        intensity = total / revenue_cr if revenue_cr and total else None

        sector_avg = SECTOR_INTENSITY.get(sector.upper())
        vs_sector = ((intensity - sector_avg) / sector_avg * 100
                      if intensity and sector_avg else None)

        flags = []
        if vs_sector and vs_sector > 50: flags.append("HIGH_CARBON_INTENSITY")
        if not tcfd_aligned: flags.append("NOT_TCFD_ALIGNED")
        if renewable_pct < 20: flags.append("LOW_RENEWABLE_ENERGY")
        if net_zero_year and net_zero_year > 2050: flags.append("LATE_NET_ZERO_COMMITMENT")

        narrative = (
            f"Carbon intensity: {intensity:.0f} tCO2e/₹Cr" if intensity else "Carbon data not disclosed."
        )
        if sector_avg and vs_sector is not None:
            narrative += f" ({vs_sector:+.0f}% vs sector avg {sector_avg})."
        if net_zero_year:
            narrative += f" Net zero target: {net_zero_year}."

        return CarbonResult(
            ticker=ticker, scope1_tco2e=scope1, scope2_tco2e=scope2, scope3_tco2e=scope3,
            total_emissions_tco2e=total if total else None,
            carbon_intensity=round(intensity,2) if intensity else None,
            sector_avg_intensity=sector_avg,
            vs_sector_pct=round(vs_sector,1) if vs_sector else None,
            net_zero_target_year=net_zero_year,
            renewable_energy_pct=renewable_pct, tcfd_aligned=tcfd_aligned,
            flags=flags, narrative=narrative,
        )
