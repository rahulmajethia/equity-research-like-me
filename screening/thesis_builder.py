"""screening/thesis_builder.py — Auto-generate bull/base/bear thesis from analytics outputs."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class Thesis:
    ticker: str
    mode: str                    # BULL | BASE | BEAR
    price_target: Optional[float]
    upside_pct: Optional[float]
    time_horizon: str            # 12M | 18M | 24M
    key_arguments: List[str] = field(default_factory=list)
    key_risks: List[str] = field(default_factory=list)
    key_catalysts: List[str] = field(default_factory=list)
    probability_pct: float = 33.3
    one_liner: str = ""

@dataclass
class ThesisSet:
    ticker: str
    current_price: float
    bull: Thesis = None
    base: Thesis = None
    bear: Thesis = None
    recommendation: str = "HOLD"
    conviction: str = "moderate"
    narrative: str = ""

class ThesisBuilder:

    def build(self, ticker: str, current_price: float,
               bqs_result=None, eqs_result=None, mqi_result=None,
               gts_result=None, dcf_result=None, comps_result=None,
               risk_result=None, macro_result=None,
               sector: str = "", me_profile: Optional[Dict] = None) -> ThesisSet:

        # Extract key data safely
        def safe(obj, attr, default=None):
            return getattr(obj, attr, default) if obj else default

        bqs       = safe(bqs_result, "bqs", 50)
        eqs       = safe(eqs_result, "eqs", 50)
        mqi       = safe(mqi_result, "mqi", 50)
        gts       = safe(gts_result, "gts", 50)
        iv        = safe(dcf_result, "intrinsic_value_per_share")
        dcf_up    = safe(dcf_result, "upside_pct")
        comp_up   = safe(comps_result, "premium_to_peer_pct")
        flags_r   = safe(risk_result, "critical_risks", [])
        est_rev   = safe(gts_result, "estimate_revision_30d_pct", 0)
        moat_narr = safe(bqs_result, "flags", [])

        # Bull thesis
        bull_args = []
        if bqs >= 70:    bull_args.append(f"High-quality business (BQS {bqs:.0f}): durable economics with ROIC well above cost of capital")
        if eqs >= 70:    bull_args.append(f"Earnings fully cash-backed (EQS {eqs:.0f}): no accruals inflation risk")
        if gts >= 70:    bull_args.append(f"Strong forward momentum (GTS {gts:.0f}): analyst estimate upgrades signal earnings beats ahead")
        if est_rev and est_rev > 3: bull_args.append(f"Estimate revisions +{est_rev:.1f}%: analysts raising numbers — typically 3–6 month lead indicator")
        if dcf_up and dcf_up > 20:  bull_args.append(f"DCF undervaluation: {dcf_up:.0f}% upside to intrinsic value")
        if not bull_args: bull_args.append("Business quality supports premium valuation with execution upside")

        bull_pt = round(current_price * 1.35, 0) if not iv else round(iv, 0)
        bull_up = round((bull_pt - current_price) / current_price * 100, 1)

        # Base thesis
        base_args = [f"Quality business in a growing sector; re-rates as earnings compound",
                      f"Management has proven capital allocation track record (MQI {mqi:.0f})",
                      "Valuation reasonable relative to growth; no significant downside risk"]
        base_pt = round(current_price * 1.15, 0)
        base_up = 15.0

        # Bear thesis
        bear_args = []
        if flags_r:      bear_args.append(f"Critical risk: {flags_r[0]}")
        if bqs < 55:     bear_args.append(f"Business quality weak (BQS {bqs:.0f}): ROIC near cost of capital limits compounding")
        if eqs < 50:     bear_args.append(f"Earnings quality concerns (EQS {eqs:.0f}): profits may not be fully cash-backed")
        if est_rev and est_rev < -3: bear_args.append(f"Estimate cuts {est_rev:.1f}%: analysts reducing forecasts — earnings disappointment ahead")
        if not bear_args: bear_args.append("Valuation already reflects optimistic scenario; limited margin of safety")
        bear_pt = round(current_price * 0.80, 0)
        bear_dn = -20.0

        rec = ("BUY" if (bqs + gts) / 2 >= 68 and (dcf_up or 0) > 10
               else "SELL" if bqs < 45 and eqs < 45
               else "HOLD")
        conviction = "high" if abs((bqs + gts) / 2 - 50) > 20 else "moderate"

        one_liner = (f"{'High-quality compounder' if bqs >= 70 else 'Moderate quality business'} "
                     f"with {'strong' if gts >= 70 else 'moderate'} growth trajectory; "
                     f"{'undervalued' if (dcf_up or 0) > 15 else 'fairly valued'}. "
                     f"Recommendation: {rec}.")

        return ThesisSet(
            ticker=ticker, current_price=current_price,
            bull=Thesis(ticker, "BULL", bull_pt, bull_up, "18M", bull_args[:4],
                         flags_r[:2], ["Earnings beat","Deal win","Rating upgrade"], 30.0,
                         f"Bull: {bull_up:+.0f}% — quality re-rating + earnings beats"),
            base=Thesis(ticker, "BASE", base_pt, base_up, "12M", base_args, [], [], 45.0,
                         f"Base: +15% — steady compounding at current multiples"),
            bear=Thesis(ticker, "BEAR", bear_pt, bear_dn, "12M", bear_args[:3],
                         flags_r, [], 25.0,
                         f"Bear: {bear_dn:.0f}% — execution failure or macro headwind"),
            recommendation=rec, conviction=conviction, narrative=one_liner)
