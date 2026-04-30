"""analytics/sector/sector_driver_scorer.py — Key sector KPIs, structural drivers, headwinds."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import json
from pathlib import Path
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class SectorDriverResult:
    sector: str
    structural_tailwinds: List[str] = field(default_factory=list)
    structural_headwinds: List[str] = field(default_factory=list)
    current_cycle_position: str = "mid"    # early | mid | late | turning
    sector_score: float = 50.0             # 0–100 current attractiveness
    key_kpis: Dict[str, str] = field(default_factory=dict)
    top_catalysts: List[str] = field(default_factory=list)
    top_risks: List[str] = field(default_factory=list)
    narrative: str = ""


SECTOR_DRIVERS: Dict[str, Dict] = {
    "IT": {
        "tailwinds": ["AI/ML spending acceleration","Cloud migration","Digital transformation capex",
                       "INR depreciation benefits","GCC expansion in India"],
        "headwinds": ["US macro slowdown → IT budget cuts","Visa restrictions","AI replacing low-end work",
                       "Attrition pressure on margins"],
        "cycle": "secular",
        "kpis": {"Revenue growth YoY":">15%","EBIT margin":">20%","Attrition rate":"<15%",
                  "Deal TCV wins":"monitor quarterly","Utilisation rate":">83%"},
        "catalysts": ["Large deal announcements","AI partnership wins","Guidance upgrade"],
        "risks": ["US recession","Client-specific issues","Currency headwind"],
    },
    "PHARMA": {
        "tailwinds": ["US generics market stabilising","India domestic formulations growth",
                       "CDMO/CMO opportunity","Biosimilars pipeline"],
        "headwinds": ["US FDA import alerts","API price erosion","China competition in generics",
                       "Price controls in India"],
        "cycle": "secular",
        "kpis": {"US generic price erosion":"monitor","ANDA approvals":"quarterly",
                  "R&D to sales ratio":">8%","Gross margin":">60%"},
        "catalysts": ["USFDA resolution","New product launches","Para-IV wins"],
        "risks": ["FDA import alert","Patent cliff","Pricing pressure"],
    },
    "BANKING": {
        "tailwinds": ["Credit growth 12-14%","NIM expansion in rate hike cycle",
                       "Digital banking reducing costs","Financial inclusion push"],
        "headwinds": ["Rising NPAs in unsecured","Deposit competition","Fintech disruption"],
        "cycle": "early",
        "kpis": {"Credit growth":">14%","NIM":">3.5%","GNPA ratio":"<3%","RoA":">1.5%","CASA ratio":">40%"},
        "catalysts": ["Rate cuts → NIM pressure ease","Asset quality improvement","Credit cycle upturn"],
        "risks": ["NPA spike","Regulatory tightening","Deposit war"],
    },
    "FMCG": {
        "tailwinds": ["Rural demand recovery","Premiumisation trend","Modern trade expansion",
                       "D2C channel growth"],
        "headwinds": ["Input cost inflation (palm oil, wheat)","Competitive intensity","Slow volume growth"],
        "cycle": "counter",
        "kpis": {"Volume growth":">5%","Gross margin":">45%","Ad spend to sales":"8-12%",
                  "Rural-urban mix":"monitor"},
        "catalysts": ["Good monsoon","Input cost deflation","Rural income rise"],
        "risks": ["Prolonged rural slowdown","Commodity spike","Private label competition"],
    },
    "AUTO": {
        "tailwinds": ["PV replacement demand","EV transition","Export market development",
                       "PLI scheme benefits","Premiumisation"],
        "headwinds": ["High interest rates dampening demand","Steel/aluminium cost","EV disruption risk"],
        "cycle": "early",
        "kpis": {"Monthly wholesale volumes":"NSE/SIAM data","Market share":"quarterly",
                  "EBITDA/vehicle":"segment-specific","EV mix":"monitor"},
        "catalysts": ["Rate cuts","New model launches","EV policy clarity"],
        "risks": ["Fuel price spike","Rate hikes","China EV competition"],
    },
    "METALS": {
        "tailwinds": ["Infrastructure capex cycle","China demand recovery","PLI for specialty steel",
                       "Defence and railways demand"],
        "headwinds": ["China oversupply","Coking coal prices","Carbon tax risk","Cyclical downturn"],
        "cycle": "late",
        "kpis": {"LME prices":"daily","EBITDA/tonne":"quarterly","Net debt/EBITDA":"<2x",
                  "Coking coal cost":"monitor"},
        "catalysts": ["China stimulus","Global infrastructure push","Supply cuts"],
        "risks": ["China dumping","Coal price spike","Global recession"],
    },
}


class SectorDriverScorer:

    def score(self, sector: str,
               current_kpi_values: Optional[Dict[str, float]] = None,
               macro_regime: str = "normal") -> SectorDriverResult:

        data = SECTOR_DRIVERS.get(sector.upper(), {})
        if not data:
            return SectorDriverResult(sector=sector,
                narrative=f"Sector drivers not defined for {sector}. Add to SECTOR_DRIVERS.")

        # Base score by cycle position
        base = {"secular": 65, "early": 60, "counter": 55, "late": 40}.get(data["cycle"], 55)

        # Macro adjustment
        if macro_regime == "rate_hike":
            adj = {"BANKING": 10, "IT": -5, "AUTO": -10, "REALTY": -15}.get(sector.upper(), 0)
        elif macro_regime == "recession":
            adj = {"FMCG": 10, "PHARMA": 8, "IT": -15, "METALS": -20}.get(sector.upper(), -5)
        else:
            adj = 0

        score = min(100, max(0, base + adj))

        return SectorDriverResult(
            sector=sector,
            structural_tailwinds=data.get("tailwinds", []),
            structural_headwinds=data.get("headwinds", []),
            current_cycle_position=data.get("cycle", "mid"),
            sector_score=round(score, 1),
            key_kpis=data.get("kpis", {}),
            top_catalysts=data.get("catalysts", []),
            top_risks=data.get("risks", []),
            narrative=(f"{sector} sector score: {score:.0f}/100. "
                       f"Cycle: {data.get('cycle','unknown')}. "
                       f"Key tailwind: {data['tailwinds'][0] if data.get('tailwinds') else 'N/A'}. "
                       f"Key risk: {data['risks'][0] if data.get('risks') else 'N/A'}.")
        )
