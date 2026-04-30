"""
reporting/equity_note_writer.py
Structured equity research note generator.
Reads ME.md profile to personalise writing style.
Outputs: 1-pager | standard (3-5pp) | deep-dive (15-25pp)
"""
from __future__ import annotations
import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, Dict, List
from pathlib import Path
import yaml
from utils.logger import get_logger

log = get_logger(__name__)


def _load_me_profile() -> Dict:
    for p in ["config/ME.md","config/ME.md.template"]:
        if Path(p).exists():
            try:
                with open(p) as f:
                    content = f.read()
                return {"style": "terse", "raw": content}
            except Exception:
                pass
    return {"style": "standard"}


@dataclass
class EquityNoteSection:
    title: str
    content: str
    data: Optional[Dict] = None


@dataclass
class EquityNote:
    ticker: str
    company_name: str
    recommendation: str
    price_target: Optional[float]
    current_price: float
    upside_pct: Optional[float]
    date: dt.date
    analyst: str
    sections: List[EquityNoteSection] = field(default_factory=list)
    one_liner: str = ""
    style: str = "standard"


class EquityNoteWriter:

    def __init__(self):
        self.me = _load_me_profile()
        self.style = self.me.get("style", "standard")

    def write(self, ticker: str, company_name: str, sector: str,
               recommendation: str, price_target: Optional[float],
               current_price: float,
               bqs_result=None, eqs_result=None, mqi_result=None,
               gts_result=None, dcf_result=None, comps_result=None,
               risk_result=None, macro_result=None,
               thesis_set=None, moat_result=None,
               note_style: str = "STANDARD") -> EquityNote:

        def safe(obj, attr, default="N/A"):
            v = getattr(obj, attr, default) if obj else default
            return v if v is not None else default

        upside = ((price_target - current_price) / current_price * 100
                   if price_target and current_price else None)

        # Section 1: Investment Summary
        one_liner = safe(thesis_set, "narrative", f"{recommendation} | {company_name}")
        summary_content = self._write_summary(
            company_name, sector, recommendation, price_target, current_price, upside, one_liner,
            bqs=safe(bqs_result,"bqs","-"), gts=safe(gts_result,"gts","-"),
            eqs=safe(eqs_result,"eqs","-"), mqi=safe(mqi_result,"mqi","-"))

        sections = [EquityNoteSection("Investment Summary", summary_content)]

        # Section 2: Business Quality
        bqs_content = self._write_bqs(bqs_result, moat_result, sector)
        sections.append(EquityNoteSection("Business Quality & Moat", bqs_content,
                                           data={"bqs": safe(bqs_result,"bqs"), "moat": safe(moat_result,"moat_width")}))

        # Section 3: Financial Analysis
        fin_content = self._write_financials(bqs_result, eqs_result, mqi_result, gts_result)
        sections.append(EquityNoteSection("Financial Analysis", fin_content))

        # Section 4: Valuation
        val_content = self._write_valuation(dcf_result, comps_result, price_target, current_price)
        sections.append(EquityNoteSection("Valuation", val_content))

        # Section 5: Macro & Risks
        risk_content = self._write_risks(macro_result, risk_result)
        sections.append(EquityNoteSection("Macro Linkage & Key Risks", risk_content))

        # Section 6: Bull/Base/Bear
        if thesis_set:
            thesis_content = self._write_thesis(thesis_set)
            sections.append(EquityNoteSection("Bull / Base / Bear Scenarios", thesis_content))

        analyst = self.me.get("analyst_name", "Equity Research Like Me")

        return EquityNote(
            ticker=ticker, company_name=company_name,
            recommendation=recommendation, price_target=price_target,
            current_price=current_price, upside_pct=round(upside,1) if upside else None,
            date=dt.date.today(), analyst=analyst,
            sections=sections, one_liner=one_liner, style=note_style)

    def _write_summary(self, name, sector, rec, pt, price, upside, one_liner, **scores) -> str:
        pt_str = f"₹{pt:.0f}" if pt else "N/A"
        up_str = f"{upside:+.1f}%" if upside else "N/A"
        return (f"Recommendation: {rec} | Price Target: {pt_str} ({up_str} upside) | "
                f"Sector: {sector}\n\n"
                f"{one_liner}\n\n"
                f"Scorecard: BQS {scores.get('bqs','N/A')}/100 · "
                f"GTS {scores.get('gts','N/A')}/100 · "
                f"EQS {scores.get('eqs','N/A')}/100 · "
                f"MQI {scores.get('mqi','N/A')}/100")

    def _write_bqs(self, bqs, moat, sector) -> str:
        if not bqs: return "Business quality data unavailable."
        roic  = getattr(bqs, "roic_pct",  None)
        wacc  = getattr(bqs, "wacc_pct",  11.0)
        spread= getattr(bqs, "roic_spread", None)
        fcf   = getattr(bqs, "fcf_conversion", None)
        flags = getattr(bqs, "flags", [])
        moat_w= getattr(moat, "moat_width", "Unknown") if moat else "Unknown"
        moat_s= getattr(moat, "moat_score", None) if moat else None

        return (f"BQS: {bqs.bqs:.0f}/100. ROIC: {roic:.1f}% vs WACC {wacc:.1f}% "
                f"(spread: {spread:+.1f}pp). " if roic and spread else f"BQS: {bqs.bqs:.0f}/100. ") + \
               (f"FCF conversion: {fcf:.2f}x. " if fcf else "") + \
               (f"Competitive moat: {moat_w}" + (f" ({moat_s:.1f}/10)." if moat_s else ".") if moat else "") + \
               (f"\n\nFlags: {', '.join(flags)}." if flags else "\n\nNo major quality flags.")

    def _write_financials(self, bqs, eqs, mqi, gts) -> str:
        parts = []
        if eqs: parts.append(f"Earnings quality (EQS): {eqs.eqs:.0f}/100. {eqs.narrative}")
        if mqi: parts.append(f"Management quality (MQI): {mqi.mqi:.0f}/100. {mqi.narrative}")
        if gts: parts.append(f"Growth trajectory (GTS): {gts.gts:.0f}/100. {gts.narrative}")
        return "\n\n".join(parts) if parts else "Financial data unavailable."

    def _write_valuation(self, dcf, comps, pt, price) -> str:
        parts = []
        if dcf:  parts.append(dcf.narrative)
        if comps: parts.append(comps.narrative)
        if not parts: parts.append(f"Price target: ₹{pt:.0f}. Current: ₹{price:.0f}." if pt else "Valuation data unavailable.")
        return "\n\n".join(parts)

    def _write_risks(self, macro, risk) -> str:
        parts = []
        if macro: parts.append(macro.narrative if hasattr(macro,"narrative") else str(macro))
        if risk:  parts.append(risk.narrative if hasattr(risk,"narrative") else str(risk))
        return "\n\n".join(parts) if parts else "Risk assessment data unavailable."

    def _write_thesis(self, ts) -> str:
        lines = [f"Recommendation: {ts.recommendation} | Conviction: {ts.conviction}"]
        if ts.bull:
            lines.append(f"\nBull ({ts.bull.probability_pct:.0f}%): {ts.bull.one_liner}")
            for arg in ts.bull.key_arguments[:3]: lines.append(f"  + {arg}")
        if ts.base:
            lines.append(f"\nBase ({ts.base.probability_pct:.0f}%): {ts.base.one_liner}")
        if ts.bear:
            lines.append(f"\nBear ({ts.bear.probability_pct:.0f}%): {ts.bear.one_liner}")
            for arg in ts.bear.key_arguments[:2]: lines.append(f"  – {arg}")
        return "\n".join(lines)

    def to_markdown(self, note: EquityNote) -> str:
        lines = [
            f"# {note.company_name} ({note.ticker})",
            f"**{note.recommendation}** | PT: {'₹'+str(int(note.price_target)) if note.price_target else 'N/A'} "
            f"({note.upside_pct:+.1f}% upside)" if note.upside_pct else "",
            f"*{note.date} | {note.analyst}*", "", "---", ""
        ]
        for section in note.sections:
            lines.append(f"## {section.title}")
            lines.append(section.content)
            lines.append("")
        lines.append("---")
        lines.append("*For research purposes only. Not financial advice.*")
        return "\n".join(lines)
