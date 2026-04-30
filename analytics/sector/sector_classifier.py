"""analytics/sector/sector_classifier.py — GICS/NIC classification, peer group construction."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict
import json
from pathlib import Path
from utils.logger import get_logger

log = get_logger(__name__)

SECTOR_MAP = {
    "IT": ["Infosys","TCS","Wipro","HCL Tech","Tech Mahindra","Mphasis","LTIMindtree","Persistent","Coforge"],
    "PHARMA": ["Sun Pharma","Dr Reddy","Cipla","Lupin","Divi's Lab","Alkem","Torrent Pharma","Alembic"],
    "BANKING": ["HDFC Bank","ICICI Bank","Kotak Bank","Axis Bank","SBI","IndusInd","Federal Bank","RBL"],
    "FMCG": ["HUL","Nestle","Dabur","Marico","Colgate","Godrej Consumer","Emami","Britannia"],
    "AUTO": ["Maruti","M&M","Bajaj Auto","Hero Moto","TVS Motor","Tata Motors","Eicher Motors"],
    "METALS": ["Tata Steel","Hindalco","JSW Steel","SAIL","Vedanta","NMDC","JSPL"],
    "ENERGY": ["Reliance","ONGC","BPCL","IOC","HPCL","Adani Green","Tata Power"],
    "CEMENT": ["UltraTech","Ambuja","ACC","Shree Cement","Dalmia Bharat","JK Cement"],
    "PHARMA_CDMO": ["Divi's Lab","Syngene","Suven","Laurus Labs","Piramal Pharma"],
    "NBFC": ["Bajaj Finance","Chola Finance","Muthoot","Shriram Finance","L&T Finance"],
    "INFRA": ["L&T","Siemens","ABB","Thermax","Cummins","KEC International","Kalpataru"],
    "PAINTS": ["Asian Paints","Berger Paints","Kansai Nerolac","Indigo Paints"],
    "SPECIALTY_CHEM": ["SRF","Navin Fluorine","Aarti Industries","Vinati Organics","PI Industries"],
    "RETAIL": ["DMart","Trent","V-Mart","Shoppers Stop","Metro Brands"],
    "MEDIA": ["Zee Entertainment","Sun TV","Network18","PVR Inox"],
}


@dataclass
class SectorClassification:
    ticker: str
    primary_sector: str
    sub_sector: Optional[str] = None
    gics_code: Optional[str] = None
    peer_tickers: List[str] = field(default_factory=list)
    market_cap_category: str = "large"   # large | mid | small | micro
    cycle_category: str = "secular"      # secular | early | late | counter
    narrative: str = ""


CYCLE_MAP = {
    "IT": "secular", "PHARMA": "secular", "FMCG": "counter",
    "BANKING": "early", "AUTO": "early", "CEMENT": "early",
    "INFRA": "early", "METALS": "late", "ENERGY": "late",
    "SPECIALTY_CHEM": "secular", "NBFC": "early", "RETAIL": "secular",
}


class SectorClassifier:

    def classify(self, ticker: str, company_name: str,
                  market_cap_cr: float = 0,
                  manual_sector: Optional[str] = None) -> SectorClassification:

        sector = manual_sector or self._infer_sector(company_name)
        peers  = [t for t in SECTOR_MAP.get(sector, []) if t != company_name][:8]
        cycle  = CYCLE_MAP.get(sector, "secular")
        cap_cat = ("large" if market_cap_cr > 20000 else
                   "mid"   if market_cap_cr > 5000  else
                   "small" if market_cap_cr > 500   else "micro")

        return SectorClassification(
            ticker=ticker, primary_sector=sector,
            peer_tickers=peers, market_cap_category=cap_cat,
            cycle_category=cycle,
            narrative=f"{ticker} classified as {sector} ({cap_cat}-cap, {cycle} growth). Peers: {', '.join(peers[:4])}.",
        )

    def _infer_sector(self, name: str) -> str:
        name_lower = name.lower()
        keywords = {
            "IT":      ["tech","software","infosy","wipro","hcl","tcs","mphasis"],
            "PHARMA":  ["pharma","drug","lab","medic","cipla","lupin","alkem"],
            "BANKING": ["bank","financial","hdfc","icici","kotak","axis"],
            "FMCG":    ["consumer","hul","nestle","dabur","marico","colgate"],
            "AUTO":    ["motor","auto","maruti","bajaj","hero","tata motor"],
            "METALS":  ["steel","metal","alumin","copper","zinc","hindalco","tata steel"],
            "ENERGY":  ["energy","oil","gas","petro","reliance","ongc","bpcl"],
            "CEMENT":  ["cement","ultratech","ambuja","shree","dalmia"],
        }
        for sector, kws in keywords.items():
            if any(kw in name_lower for kw in kws):
                return sector
        return "DIVERSIFIED"
