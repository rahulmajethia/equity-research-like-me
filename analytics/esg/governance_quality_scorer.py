"""analytics/esg/governance_quality_scorer.py — Board, audit, ownership, related-party governance."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class GovernanceResult:
    ticker: str
    governance_score: float    # 0–100
    board_score: float
    audit_score: float
    ownership_score: float
    disclosure_score: float
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class GovernanceQualityScorer:

    def score(self, ticker: str,
               board_size: int = 8,
               independent_directors_pct: float = 50.0,
               women_directors_pct: float = 15.0,
               ceo_chairman_same: bool = False,
               audit_committee_independent: bool = True,
               auditor_tenure_years: int = 5,
               big4_auditor: bool = True,
               promoter_holding_pct: float = 50.0,
               promoter_pledge_pct: float = 0.0,
               related_party_pct: float = 5.0,
               annual_report_quality: float = 70.0,
               agm_within_6months: bool = True) -> GovernanceResult:

        flags = []

        # Board
        board = 55.0
        if independent_directors_pct >= 60: board += 15
        elif independent_directors_pct < 33: board -= 20; flags.append("LOW_BOARD_INDEPENDENCE")
        if women_directors_pct >= 30: board += 8
        elif women_directors_pct < 15: board -= 8
        if ceo_chairman_same: board -= 10; flags.append("CEO_CHAIRMAN_COMBINED")
        board = min(100, max(0, board))

        # Audit
        audit = 60.0
        if audit_committee_independent: audit += 15
        else: audit -= 20; flags.append("AUDIT_COMMITTEE_NOT_INDEPENDENT")
        if big4_auditor: audit += 10
        if auditor_tenure_years > 10: audit -= 8; flags.append("LONG_AUDITOR_TENURE")
        audit = min(100, max(0, audit))

        # Ownership
        own = 55.0
        if promoter_pledge_pct == 0:   own += 15
        elif promoter_pledge_pct > 30: own -= 25; flags.append("VERY_HIGH_PLEDGE")
        elif promoter_pledge_pct > 10: own -= 12; flags.append("HIGH_PLEDGE")
        if related_party_pct > 15:     own -= 15; flags.append("EXCESSIVE_RPT")
        elif related_party_pct > 7:    own -= 8
        elif related_party_pct < 3:    own += 8
        own = min(100, max(0, own))

        # Disclosure
        disc = annual_report_quality * 0.7 + (70 if agm_within_6months else 40) * 0.3
        disc = min(100, max(0, disc))

        total = board*0.35 + audit*0.25 + own*0.25 + disc*0.15

        return GovernanceResult(
            ticker=ticker, governance_score=round(total,1),
            board_score=round(board,1), audit_score=round(audit,1),
            ownership_score=round(own,1), disclosure_score=round(disc,1),
            flags=flags,
            narrative=(f"Governance: {total:.0f}/100. "
                       f"Board {board:.0f} | Audit {audit:.0f} | Ownership {own:.0f}. "
                       + (f"Issues: {', '.join(flags)}." if flags else "Clean governance profile."))
        )
