"""analytics/esg/esg_scorer.py — ESG pillar scoring, BRSR compliance (India)."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class ESGResult:
    ticker: str
    e_score: float          # 0–100
    s_score: float
    g_score: float
    esg_total: float
    brsr_compliant: Optional[bool] = None
    sfdr_article: Optional[str] = None   # 6 | 8 | 9
    controversy_score: float = 0.0       # 0 = no controversy, 100 = severe
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class ESGScorer:

    def score(self, ticker: str,
               # Environmental
               carbon_intensity: Optional[float] = None,   # tCO2/Cr revenue
               water_intensity: Optional[float] = None,
               renewable_energy_pct: Optional[float] = None,
               has_net_zero_target: bool = False,
               # Social
               employee_turnover_pct: Optional[float] = None,
               safety_incidents: Optional[int] = None,
               csr_to_pat_pct: Optional[float] = None,
               gender_diversity_pct: Optional[float] = None,
               # Governance
               board_independence_pct: Optional[float] = None,
               audit_committee_independence: bool = True,
               related_party_pct: Optional[float] = None,
               promoter_pledge_pct: float = 0.0,
               brsr_filed: bool = False,
               sector: str = "") -> ESGResult:

        # E Score
        e = 50.0
        if carbon_intensity is not None:
            e += (-20 if carbon_intensity > 100 else -10 if carbon_intensity > 50 else 10 if carbon_intensity < 10 else 0)
        if renewable_energy_pct:
            e += min(20, renewable_energy_pct * 0.3)
        if has_net_zero_target: e += 10
        e = min(100, max(0, e))

        # S Score
        s = 55.0
        if employee_turnover_pct:
            s += (-15 if employee_turnover_pct > 30 else -5 if employee_turnover_pct > 20 else 8 if employee_turnover_pct < 10 else 0)
        if safety_incidents == 0: s += 10
        elif safety_incidents and safety_incidents > 5: s -= 15
        if gender_diversity_pct:
            s += (10 if gender_diversity_pct >= 30 else 5 if gender_diversity_pct >= 20 else -5 if gender_diversity_pct < 10 else 0)
        s = min(100, max(0, s))

        # G Score
        g = 55.0
        if board_independence_pct:
            g += (15 if board_independence_pct >= 60 else 8 if board_independence_pct >= 50 else -10 if board_independence_pct < 33 else 0)
        if not audit_committee_independence: g -= 15
        if related_party_pct:
            g += (-15 if related_party_pct > 20 else -8 if related_party_pct > 10 else 5 if related_party_pct < 5 else 0)
        if promoter_pledge_pct > 30: g -= 20
        elif promoter_pledge_pct > 10: g -= 10
        if brsr_filed: g += 8
        g = min(100, max(0, g))

        total = e * 0.3 + s * 0.3 + g * 0.4

        # BRSR (India mandatory for top 1000 companies)
        brsr = True if brsr_filed else None

        # SFDR (for EU-focused investors)
        sfdr = "9" if total >= 75 else "8" if total >= 55 else "6"

        flags = []
        if g < 40: flags.append("WEAK_GOVERNANCE")
        if promoter_pledge_pct > 20: flags.append("HIGH_PLEDGE_ESG")
        if carbon_intensity and carbon_intensity > 100: flags.append("HIGH_CARBON")

        return ESGResult(
            ticker=ticker, e_score=round(e,1), s_score=round(s,1), g_score=round(g,1),
            esg_total=round(total,1), brsr_compliant=brsr, sfdr_article=sfdr,
            flags=flags,
            narrative=(f"ESG: E={e:.0f}/S={s:.0f}/G={g:.0f} → Total {total:.0f}/100. "
                       f"SFDR Article {sfdr}. "
                       + (f"Concerns: {', '.join(flags)}." if flags else ""))
        )
