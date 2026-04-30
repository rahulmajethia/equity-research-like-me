"""analytics/sector/sector_cycle_detector.py — Where is this sector in its structural cycle?"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class CycleResult:
    sector: str
    cycle_phase: str            # early_upturn | mid_cycle | late_cycle | downturn | trough
    conviction: float           # 0–1
    months_in_phase: Optional[int] = None
    phase_duration_typical_months: int = 18
    next_phase: str = "mid_cycle"
    recommended_action: str = "hold"   # accumulate | hold | trim | avoid
    narrative: str = ""


CYCLE_SIGNALS: dict = {
    "IT": {
        "early_upturn":  ["US GDP reaccelerating", "Tech hiring picking up", "Deal pipeline improving"],
        "mid_cycle":     ["Strong deal TCV", "Margin expansion", "Broad-based growth"],
        "late_cycle":    ["Valuation stretched", "Deal momentum slowing", "Attrition rising"],
        "downturn":      ["Client budget cuts", "Deal deferrals", "Margin compression"],
    },
    "BANKING": {
        "early_upturn":  ["Credit growth recovering", "NPA cycle bottoming", "NIM expanding"],
        "mid_cycle":     ["Strong credit growth", "Asset quality stable", "ROA >1.5%"],
        "late_cycle":    ["Unsecured NPA rising", "Deposit war intensifying"],
        "downturn":      ["Credit contraction", "NPA spike", "Capital raise needed"],
    },
    "METALS": {
        "early_upturn":  ["China stimulus", "Inventory destocking over", "Prices recovering"],
        "mid_cycle":     ["Strong demand", "High utilisation", "Price momentum"],
        "late_cycle":    ["Supply additions", "China oversupply", "Price plateau"],
        "downturn":      ["Demand destruction", "Price collapse", "Overcapacity"],
    },
}


class SectorCycleDetector:

    def detect(self, sector: str,
                revenue_growth_pct: Optional[float] = None,
                margin_trend: str = "stable",
                valuation_vs_history: str = "fair",  # cheap | fair | expensive
                leading_indicators: Optional[List[str]] = None) -> CycleResult:

        # Simple rule-based detection
        if revenue_growth_pct is None:
            phase = "mid_cycle"; conviction = 0.4
        elif revenue_growth_pct > 20 and margin_trend == "expanding":
            phase = "mid_cycle"; conviction = 0.7
        elif revenue_growth_pct > 10 and valuation_vs_history == "cheap":
            phase = "early_upturn"; conviction = 0.65
        elif revenue_growth_pct < 0 or margin_trend == "contracting":
            phase = "downturn"; conviction = 0.75
        elif revenue_growth_pct < 5 and valuation_vs_history == "expensive":
            phase = "late_cycle"; conviction = 0.6
        else:
            phase = "mid_cycle"; conviction = 0.5

        next_phase_map = {
            "trough": "early_upturn", "early_upturn": "mid_cycle",
            "mid_cycle": "late_cycle", "late_cycle": "downturn", "downturn": "trough",
        }
        action_map = {
            "trough": "accumulate", "early_upturn": "accumulate",
            "mid_cycle": "hold", "late_cycle": "trim", "downturn": "avoid",
        }

        signals = CYCLE_SIGNALS.get(sector.upper(), {}).get(phase, [])

        return CycleResult(
            sector=sector, cycle_phase=phase, conviction=round(conviction, 2),
            phase_duration_typical_months=18,
            next_phase=next_phase_map.get(phase, "mid_cycle"),
            recommended_action=action_map.get(phase, "hold"),
            narrative=(f"{sector} cycle: {phase.replace('_',' ').title()} "
                       f"(conviction {conviction:.0%}). "
                       f"Action: {action_map.get(phase,'hold').upper()}. "
                       + (f"Signals: {'; '.join(signals[:2])}." if signals else ""))
        )
