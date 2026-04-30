"""
analytics/valuation/dcf_engine.py
Multi-stage DCF: explicit forecast + fade + terminal value.
Supports single-stage, two-stage, and three-stage models.
Outputs intrinsic value, margin of safety, and full sensitivity table.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict
import pandas as pd
import numpy as np
from utils.logger import get_logger, timed

log = get_logger(__name__)


@dataclass
class DCFResult:
    ticker: str
    intrinsic_value_per_share: float
    current_price: Optional[float]
    margin_of_safety_pct: Optional[float]    # (IV - Price) / IV * 100
    upside_pct: Optional[float]              # (IV - Price) / Price * 100
    verdict: str                              # UNDERVALUED | FAIR | OVERVALUED
    # Inputs
    base_fcf: float
    wacc_pct: float
    terminal_growth_pct: float
    explicit_growth_rates: List[float]
    # Breakdown
    pv_explicit_cr: float = 0.0
    pv_terminal_cr: float = 0.0
    terminal_value_cr: float = 0.0
    enterprise_value_cr: float = 0.0
    equity_value_cr: float = 0.0
    # Sensitivity
    sensitivity_table: Optional[pd.DataFrame] = None
    flags: List[str] = field(default_factory=list)
    narrative: str = ""


class DCFEngine:

    @timed
    def calculate(self, ticker: str,
                   base_fcf_cr: float,
                   shares_outstanding_cr: float,
                   wacc_pct: float = 12.0,
                   terminal_growth_pct: float = 5.0,
                   explicit_years: int = 10,
                   fade_years: int = 5,
                   stage1_growth_pct: Optional[float] = None,
                   stage2_growth_pct: Optional[float] = None,
                   net_debt_cr: float = 0.0,
                   current_price: Optional[float] = None,
                   margin_of_safety_pct: float = 20.0) -> DCFResult:
        """
        Three-stage DCF:
          Stage 1: explicit_years at stage1_growth_pct
          Stage 2: fade_years fading from stage1 to terminal growth
          Terminal: Gordon Growth Model

        All values in Crores (for Indian companies) or Millions (US).
        """
        if base_fcf_cr <= 0:
            log.warning(f"Negative base FCF for {ticker} — DCF unreliable")

        g1 = (stage1_growth_pct or 15.0) / 100
        g2 = terminal_growth_pct / 100
        wacc = wacc_pct / 100

        if wacc <= g2:
            g2 = wacc - 0.01   # terminal growth must be < WACC
            log.warning(f"Terminal growth ≥ WACC for {ticker}, capped at {g2*100:.1f}%")

        # Stage 1: explicit
        fcf = base_fcf_cr
        pv_explicit = 0.0
        growth_rates = []
        for yr in range(1, explicit_years + 1):
            fcf *= (1 + g1)
            pv  = fcf / (1 + wacc) ** yr
            pv_explicit += pv
            growth_rates.append(round(g1 * 100, 1))

        # Stage 2: fade from g1 to g2 linearly
        fcf_s2 = fcf
        pv_fade = 0.0
        for yr in range(1, fade_years + 1):
            g_fade = g1 + (g2 - g1) * yr / fade_years
            fcf_s2 *= (1 + g_fade)
            pv = fcf_s2 / (1 + wacc) ** (explicit_years + yr)
            pv_fade += pv
            growth_rates.append(round(g_fade * 100, 1))

        # Terminal value
        tv = fcf_s2 * (1 + g2) / (wacc - g2)
        pv_tv = tv / (1 + wacc) ** (explicit_years + fade_years)

        ev = pv_explicit + pv_fade + pv_tv
        eq_val = ev - net_debt_cr
        iv_per_share = eq_val / shares_outstanding_cr if shares_outstanding_cr > 0 else 0

        mos = ((iv_per_share - current_price) / iv_per_share * 100
               if current_price and iv_per_share > 0 else None)
        upside = ((iv_per_share - current_price) / current_price * 100
                   if current_price and current_price > 0 else None)

        if upside is None:    verdict = "UNKNOWN"
        elif upside > margin_of_safety_pct: verdict = "UNDERVALUED"
        elif upside > -10:    verdict = "FAIR"
        else:                 verdict = "OVERVALUED"

        # Sensitivity: WACC ± 1%, Terminal growth ± 1%
        sens = self._sensitivity(base_fcf_cr, g1, g2, wacc, explicit_years, fade_years,
                                  net_debt_cr, shares_outstanding_cr)

        flags = []
        if base_fcf_cr <= 0: flags.append("NEGATIVE_BASE_FCF")
        if g1 > 0.35:        flags.append("AGGRESSIVE_GROWTH_ASSUMPTION")

        return DCFResult(
            ticker=ticker, intrinsic_value_per_share=round(iv_per_share, 2),
            current_price=current_price,
            margin_of_safety_pct=round(mos, 1) if mos else None,
            upside_pct=round(upside, 1) if upside else None,
            verdict=verdict, base_fcf=base_fcf_cr, wacc_pct=wacc_pct,
            terminal_growth_pct=terminal_growth_pct,
            explicit_growth_rates=growth_rates,
            pv_explicit_cr=round(pv_explicit + pv_fade, 1),
            pv_terminal_cr=round(pv_tv, 1),
            terminal_value_cr=round(tv, 1),
            enterprise_value_cr=round(ev, 1),
            equity_value_cr=round(eq_val, 1),
            sensitivity_table=sens, flags=flags,
            narrative=self._narrative(verdict, upside, mos, flags),
        )

    def _sensitivity(self, base_fcf, g1, g2_base, wacc_base,
                      exp_yrs, fade_yrs, nd, shares) -> pd.DataFrame:
        """2D sensitivity: WACC vs terminal growth."""
        wacc_range = [wacc_base - 0.02, wacc_base - 0.01, wacc_base,
                       wacc_base + 0.01, wacc_base + 0.02]
        tg_range   = [g2_base - 0.01, g2_base, g2_base + 0.01]
        rows = []
        for tg in tg_range:
            row = {}
            for wc in wacc_range:
                if wc <= tg: row[f"{wc*100:.0f}%"] = "N/A"; continue
                tv_s  = base_fcf * (1+g1)**exp_yrs * (1+tg) / (wc - tg)
                pv_tv = tv_s / (1+wc)**(exp_yrs + fade_yrs)
                pv_ex = sum(base_fcf*(1+g1)**yr / (1+wc)**yr for yr in range(1, exp_yrs+1))
                iv = (pv_ex + pv_tv - nd) / shares if shares else 0
                row[f"WACC {wc*100:.0f}%"] = round(iv, 0)
            row["Terminal g"] = f"{tg*100:.0f}%"
            rows.append(row)
        return pd.DataFrame(rows).set_index("Terminal g") if rows else pd.DataFrame()

    def _narrative(self, verdict, upside, mos, flags) -> str:
        u_str = f"{upside:+.1f}%" if upside else "N/A"
        m_str = f"{mos:.1f}%" if mos else "N/A"
        base = f"DCF verdict: {verdict}. Upside: {u_str}. Margin of safety: {m_str}."
        if flags: base += f" Flags: {', '.join(flags)}."
        return base
