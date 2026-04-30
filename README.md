# Equity Research Like Me
### Institutional-Grade Single-Stock & Sector Research Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Fundamentals-first equity research for individual companies and sectors — the same theology as **mf-etf-research**, now applied to single stocks. Built as a Claude Skill: Claude reads `SKILL.md` and orchestrates a 22-step DD pipeline from data ingestion to PDF research note.

---

## Philosophy

> **A company's intrinsic value is the present value of future free cash flows. Everything else is noise.**

| Weight | Component | Why |
|--------|-----------|-----|
| 25% | Business Quality (ROIC, FCF, Moat) | Durable economics compound; poor economics erode |
| 15% | Earnings Quality (Beneish, accruals) | Fake earnings destroy wealth silently |
| 15% | Management Quality (ROCE, governance) | Capital allocators determine long-run outcomes |
| 15% | Growth Trajectory (forward EPS, PEG) | Leading, not lagging, indicator |
| 10% | Macro Positioning | Tailwinds accelerate, headwinds destroy even great businesses |
| 10% | Valuation | Only matters if quality is confirmed first |
| 5%  | Financial Strength | Balance sheet is an option on survival |
| 5%  | ESG | Governance failures are the #1 small/mid-cap risk |
| **0%** | **Trailing price performance** | **Explicitly excluded from EQS ranking** |

---

## What This Skill Can Do

- **Company deep dive** — 22-step institutional-grade DD on any listed company
- **Sector analysis** — Porter's Five Forces, sector cycle positioning, peer heatmap
- **Macro linkage** — quantified sensitivity to rates, FX, inflation, commodities, global factors
- **Valuation** — Multi-stage DCF, EV/EBITDA comps, SOTP, reverse DCF, DDM
- **Competitor comparison** — normalised side-by-side across 60+ metrics
- **Bull / Bear thesis** — structured thesis generation with catalysts and risk matrix
- **Earnings quality** — Beneish M-Score, accruals, CFO/NI, related-party analysis
- **FX & commodity exposure** — quantified P&L impact of currency and input cost moves
- **ESG screening** — BRSR compliance, controversy monitoring, governance scoring
- **Equity research notes** — structured 1-page to 25-page PDF research notes
- **Personalised style** — learns your writing voice, metric preferences, and sector expertise via `ME.md`

---

## Quick Start

```bash
git clone https://github.com/YOUR_ORG/equity-research-like-me.git
cd equity-research-like-me
bash setup.sh

# Configure secrets
cp config/config.template.yaml config/secrets.yaml
# Edit secrets.yaml with your API keys

# Personalize (optional but recommended)
cp config/ME.md.template config/ME.md
# Edit ME.md to teach the skill your writing style and preferences

# Validate config
python utils/secrets_validator.py

# Run a company analysis
python -m screening.equity_screener --ticker NSE:RELIANCE --mode DEEP_DIVE

# Launch dashboard
python reporting/dashboard.py
```

---

## Directory Structure

```
equity-research-like-me/
│
├── SKILL.md                          ← Claude orchestrator (start here)
├── ME.md                             ← Your personal style file (gitignored)
├── config/
│   ├── config.template.yaml          ← All parameters (committed)
│   ├── secrets.yaml                  ← Your keys (gitignored)
│   ├── sector_kpis.json              ← Sector-specific KPI definitions
│   ├── exchange_map.json             ← Exchange → country → currency mapping
│   └── ME.md.template                ← Personalization template
│
├── data/
│   ├── ingestion/                    ← 8 fetchers (company, financials, prices, macro...)
│   └── processing/                   ← Cleaners, ratio calculator, normalizer
│
├── analytics/
│   ├── fundamentals/                 ← BQS, Moat, EQS, MQI, GTS, capital structure...
│   ├── valuation/                    ← DCF, comps, SOTP, reverse DCF, DDM
│   ├── sector/                       ← Porter's Five Forces, peer comparator, cycle
│   ├── macro/                        ← Macro linkage, FX sensitivity, rates, inflation
│   ├── global/                       ← Commodity, DXY, FII/DII, supply chain, geopolitical
│   ├── risk/                         ← Risk matrix, downside scenarios, fraud scoring
│   ├── esg/                          ← ESG scoring, controversy, governance, BRSR
│   └── technicals/                   ← RSI, MACD, relative strength (entry timing only)
│
├── screening/
│   ├── equity_screener.py            ← 60+ dimension universe screener
│   ├── idea_ranker.py                ← EQS composite ranking
│   └── thesis_builder.py             ← Auto bull/base/bear thesis
│
├── monitoring/
│   ├── alert_engine.py               ← Earnings, insider, regulatory alerts
│   ├── catalyst_tracker.py           ← Upcoming catalyst calendar
│   ├── price_target_monitor.py       ← Broker PT drift alerts
│   └── drift_detector.py             ← Fundamental deterioration detection
│
├── nlp/
│   ├── concall_analyzer.py           ← Earnings call NLP
│   ├── news_sentiment_analyzer.py    ← News NLP
│   ├── annual_report_parser.py       ← Annual report MD&A NLP
│   └── broker_note_aggregator.py     ← Broker consensus NLP
│
├── reporting/
│   ├── report_builder.py             ← PDF research note generator
│   ├── equity_note_writer.py         ← Structured equity note (1-page to full DD)
│   ├── dashboard.py                  ← Interactive Dash terminal
│   └── presentation_builder.py       ← PowerPoint output
│
└── utils/
    ├── logger.py
    ├── date_utils.py
    ├── currency_converter.py
    ├── secrets_validator.py
    └── financial_normalizer.py
```

---

## Personalization — `ME.md`

```markdown
## My Writing Style
- Terse, data-driven; no fluff
- Lead with the punchline, support with data
- First-person when expressing conviction

## My Preferred Metrics
- ROIC over ROCE; FCF yield over EPS yield
- EV/EBITDA for cyclicals; P/FCF for compounders
- Always show PEG alongside forward P/E

## My Sector Expertise
- Deep: Indian IT, Pharma, FMCG, Private Banking
- Moderate: Auto, Cement, Metals
- Developing: New Energy, EV ecosystem

## My Risk Philosophy
- Quality bias: avoid businesses with ROIC < WACC
- Never buy a stock where I can't explain the moat in one sentence
```

---

## Glossary of Key Metrics

| Metric | Definition |
|--------|-----------|
| **EQS** | Equity Quality Score — composite ranking (0–100), see SKILL.md |
| **BQS** | Business Quality Score — ROIC, FCF, moat, margins |
| **ROIC** | Return on Invested Capital = NOPAT ÷ Invested Capital |
| **FCF Yield** | Free Cash Flow per share ÷ Price |
| **PEG** | Forward P/E ÷ Expected EPS Growth Rate |
| **MQI** | Management Quality Index — capital allocation discipline |
| **GTS** | Growth Trajectory Score — forward-looking |
| **ICSI** | Inflow Consistency in Stress (ported from MF skill) |
| **MPS** | Macro Positioning Score |
| **WACC** | Weighted Average Cost of Capital |
| **DCF** | Discounted Cash Flow — intrinsic value model |
| **SOTP** | Sum of Parts — for conglomerates |
| **EV/EBITDA** | Enterprise Value ÷ EBITDA — sector-neutral valuation |
| **Beneish M-Score** | Statistical earnings manipulation detector |
| **CCC** | Cash Conversion Cycle — working capital efficiency |

---

## Disclaimer

For research purposes only. Not financial advice. Consult a registered investment advisor.
