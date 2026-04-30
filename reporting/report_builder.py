"""
reporting/report_builder.py
PDF research note generator using ReportLab.
Supports: 1-pager factsheet, full equity note, sector report.
"""
from __future__ import annotations
import datetime as dt
from pathlib import Path
from typing import Optional
from utils.logger import get_logger

log = get_logger(__name__)


class ReportBuilder:

    def __init__(self, output_dir: str = "./outputs/reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def build_equity_note_pdf(self, note, filename: Optional[str] = None) -> Path:
        """Build PDF from EquityNote object."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                             Spacer, Table, TableStyle, HRFlowable)
            from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
        except ImportError:
            log.error("reportlab not installed. Run: pip install reportlab")
            return Path()

        fname = filename or f"{note.ticker}_{note.date.strftime('%Y%m%d')}_equity_note.pdf"
        path  = self.output_dir / fname

        W, H  = A4
        NAVY  = colors.HexColor("#0d1220")
        AMBER = colors.HexColor("#f59e0b")
        GRAY  = colors.HexColor("#475569")
        LIGHT = colors.HexColor("#f1f5f9")
        REC_COLOR = {"BUY": colors.HexColor("#16a34a"), "HOLD": colors.HexColor("#d97706"),
                      "SELL": colors.HexColor("#dc2626")}.get(note.recommendation, GRAY)

        def style(name, **kw):
            base = dict(fontName="Helvetica", fontSize=10, leading=15,
                        textColor=GRAY, spaceAfter=4)
            base.update(kw)
            return ParagraphStyle(name, **base)

        H1   = style("h1", fontName="Helvetica-Bold", fontSize=14, textColor=NAVY, spaceBefore=8)
        H2   = style("h2", fontName="Helvetica-Bold", fontSize=11, textColor=AMBER, spaceBefore=6)
        BODY = style("body", alignment=TA_JUSTIFY, leading=16)
        META = style("meta", fontSize=8, textColor=GRAY)
        NOTE_S = style("note", fontSize=7.5, textColor=GRAY, fontName="Helvetica-Oblique")

        story = []

        # Header band
        hdr = [[Paragraph(f"{note.company_name} ({note.ticker})",
                           style("ht", fontName="Helvetica-Bold", fontSize=16, textColor=colors.white)),
                Paragraph(note.recommendation,
                           style("rec", fontName="Helvetica-Bold", fontSize=13,
                                 textColor=colors.white, alignment=1)),
                Paragraph(f"PT: {'₹'+str(int(note.price_target)) if note.price_target else 'N/A'}"
                           + (f"\n{note.upside_pct:+.1f}% upside" if note.upside_pct else ""),
                           style("pt", fontSize=10, textColor=colors.white, alignment=2))]]
        ht = Table(hdr, colWidths=[100*mm, 30*mm, 48*mm])
        ht.setStyle(TableStyle([
            ("BACKGROUND", (0,0),(-1,-1), NAVY),
            ("BACKGROUND", (1,0),(1,0), REC_COLOR),
            ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8),
            ("LEFTPADDING",(0,0),(0,-1),10),("RIGHTPADDING",(-1,0),(-1,-1),10),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ]))
        story.append(ht)
        story.append(Spacer(1, 8))
        story.append(Paragraph(f"Date: {note.date} | Analyst: {note.analyst} | "
                                 f"Current Price: ₹{note.current_price:.2f}", META))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0"),
                                  spaceAfter=6, spaceBefore=4))

        for section in note.sections:
            story.append(Paragraph(section.title, H2))
            for para in section.content.split("\n\n"):
                if para.strip():
                    story.append(Paragraph(para.strip().replace("\n"," "), BODY))
            story.append(Spacer(1, 6))

        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0")))
        story.append(Paragraph(
            "DISCLAIMER: For research purposes only. Not financial advice. "
            "Consult a SEBI-registered investment advisor before investing.", NOTE_S))

        def header_footer(canvas, doc):
            canvas.saveState()
            canvas.setFillColor(NAVY)
            canvas.rect(0, H-10*mm, W, 10*mm, fill=1, stroke=0)
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica-Bold", 7)
            canvas.drawString(15*mm, H-6*mm, "EQUITY RESEARCH LIKE ME  ·  FUNDAMENTALS-FIRST")
            canvas.setFont("Helvetica", 7)
            canvas.drawRightString(W-15*mm, H-6*mm, note.date.strftime("%d %b %Y"))
            canvas.setFillColor(colors.HexColor("#f1f5f9"))
            canvas.rect(0,0,W,8*mm,fill=1,stroke=0)
            canvas.setFillColor(GRAY)
            canvas.setFont("Helvetica",6.5)
            canvas.drawString(15*mm, 3*mm, "Not financial advice. For research only.")
            canvas.drawRightString(W-15*mm, 3*mm, f"Page {doc.page}")
            canvas.restoreState()

        doc = SimpleDocTemplate(str(path), pagesize=A4,
                                 leftMargin=15*mm, rightMargin=15*mm,
                                 topMargin=15*mm, bottomMargin=12*mm)
        doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
        log.info(f"PDF built: {path}")
        return path

    def build_markdown(self, note, filename: Optional[str] = None) -> Path:
        from reporting.equity_note_writer import EquityNoteWriter
        md = EquityNoteWriter().to_markdown(note)
        fname = filename or f"{note.ticker}_{note.date.strftime('%Y%m%d')}.md"
        path  = self.output_dir / fname
        path.write_text(md)
        log.info(f"Markdown note saved: {path}")
        return path
