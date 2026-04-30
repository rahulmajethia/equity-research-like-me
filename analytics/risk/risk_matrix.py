"""analytics/risk/risk_matrix.py — Systematic risk matrix: probability × impact scoring."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from utils.logger import get_logger

log = get_logger(__name__)

RISK_CATEGORIES = ["earnings","balance_sheet","regulatory","management","macro","competitive","esg"]


@dataclass
class Risk:
    category: str
    name: str
    probability: float      # 0–1
    impact: float           # 0–1
    risk_score: float       # probability × impact × 100
    severity: str           # LOW | MEDIUM | HIGH | CRITICAL
    mitigation: str = ""


@dataclass
class RiskMatrixResult:
    ticker: str
    risks: List[Risk] = field(default_factory=list)
    overall_risk_score: float = 0.0
    critical_risks: List[str] = field(default_factory=list)
    high_risks: List[str] = field(default_factory=list)
    narrative: str = ""


class RiskMatrix:

    def build(self, ticker: str, sector: str,
               earnings_miss_prob: float = 0.2,
               guidance_cut_prob: float = 0.15,
               debt_distress_prob: float = 0.05,
               management_change_prob: float = 0.1,
               regulatory_change_prob: float = 0.15,
               competitive_disruption_prob: float = 0.2,
               custom_risks: Optional[List[dict]] = None) -> RiskMatrixResult:

        base_risks = [
            {"cat":"earnings",   "name":"Earnings miss vs consensus",
             "p":earnings_miss_prob, "i":0.4,
             "mit":"Monitor estimate revisions monthly"},
            {"cat":"earnings",   "name":"Guidance cut",
             "p":guidance_cut_prob, "i":0.5,
             "mit":"Track concall tone and order book"},
            {"cat":"balance_sheet","name":"Debt distress / refinancing risk",
             "p":debt_distress_prob, "i":0.8,
             "mit":"Monitor debt maturity schedule and cash flow"},
            {"cat":"management", "name":"Key man / promoter departure",
             "p":management_change_prob, "i":0.6,
             "mit":"Succession planning depth, institutional processes"},
            {"cat":"regulatory", "name":"Adverse regulatory change",
             "p":regulatory_change_prob, "i":0.5,
             "mit":"Policy tracker, lobby exposure"},
            {"cat":"competitive","name":"Competitive disruption / market share loss",
             "p":competitive_disruption_prob, "i":0.5,
             "mit":"Monitor quarterly market share data"},
        ]

        if custom_risks:
            base_risks.extend(custom_risks)

        risks = []
        for r in base_risks:
            score = r["p"] * r.get("i", 0.5) * 100
            sev = ("CRITICAL" if score > 40 else "HIGH" if score > 25 else
                    "MEDIUM" if score > 12 else "LOW")
            risks.append(Risk(
                category=r["cat"], name=r["name"],
                probability=r["p"], impact=r.get("i", 0.5),
                risk_score=round(score, 1), severity=sev,
                mitigation=r.get("mit", ""),
            ))

        risks.sort(key=lambda x: x.risk_score, reverse=True)
        overall = sum(r.risk_score for r in risks) / len(risks) if risks else 0
        critical = [r.name for r in risks if r.severity == "CRITICAL"]
        high     = [r.name for r in risks if r.severity == "HIGH"]

        return RiskMatrixResult(
            ticker=ticker, risks=risks,
            overall_risk_score=round(overall, 1),
            critical_risks=critical, high_risks=high,
            narrative=(f"Risk profile: {'HIGH' if overall > 25 else 'MODERATE' if overall > 12 else 'LOW'}. "
                       + (f"Critical: {', '.join(critical)}." if critical else "No critical risks identified."))
        )
