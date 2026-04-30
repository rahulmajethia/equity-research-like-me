---
name: equity-research-like-me
description: >
  Institutional-grade equity research platform for individual companies and sectors.
  Applies the same fundamentals-first philosophy as mf-etf-research but for single stocks,
  sector deep-dives, and cross-asset macro analysis. Use when the user asks to:
  analyse a company, research a sector, write an equity note, produce a DCF model,
  assess macro/micro factors affecting a business, compare competitors, screen for ideas,
  generate a bull/bear thesis, analyse currency/commodity exposure, or produce a PDF report.
  Trigger phrases: "analyse [company]", "research [sector]", "DCF for", "bull case",
  "bear case", "compare [co] vs [co]", "what macro factors affect [sector]",
  "currency impact on [company]", "earnings quality of", "sum-of-parts for",
  "write equity note", "research like me", "equity deep dive".
version: "1.0.0"
---

# Equity Research Like Me — Master Orchestrator

## Philosophy

> The same fundamentals-first discipline that powers mf-etf-research, now for single companies.
> A company's intrinsic value is the present value of future free cash flows.
> Everything else — price, sentiment, momentum — is noise around that signal.

**Hierarchy of evidence** (strongest → weakest):
1. Business model quality & moat durability
2. Capital allocation track record (ROIC vs WACC over 5+ years)
3. Earnings quality (cash-backed vs accrual-heavy profits)
4. Forward growth trajectory (TAM × share × pricing power)
5. Valuation (only meaningful if 1–4 are answered)
6. Macro / sector tailwinds and headwinds
7. Technical signals (entry timing only, never thesis-determining)

---

## Quick Dispatch Table

| User Intent | Pipeline | Key Modules |
|---|---|---|
| Full company deep dive | fetch → clean → fundamentals → valuation → macro → report | `fetch_company.py` → `business_quality_scorer.py` → `dcf_engine.py` → `macro_linkage_analyzer.py` |
| Sector analysis | sector_map → peer_fetch → sector_drivers → compare | `sector_classifier.py` → `peer_comparator.py` → `sector_driver_scorer.py` |
| Macro impact on company | macro_fetch → linkage → sensitivity → scenario | `macro_fetcher.py` → `macro_linkage_analyzer.py` → `scenario_simulator.py` |
| Bull / Bear thesis | fundamentals → catalyst_tracker → risk_matrix | `thesis_builder.py` → `catalyst_tracker.py` → `risk_matrix.py` |
| Earnings quality check | fetch financials → accruals → beneish → cfo_ni | `earnings_quality_analyzer.py` |
| DCF / Valuation | financials → dcf → sensitivity → comps | `dcf_engine.py` → `comparable_comps.py` → `sum_of_parts.py` |
| Commodity / FX exposure | revenue_geography → fx_sensitivity → commodity_linkage | `fx_exposure_analyzer.py` → `commodity_linkage.py` |
| ESG screening | esg_fetcher → controversy_monitor → sfdr | `esg_scorer.py` → `controversy_monitor.py` |
| Competitor comparison | fetch peers → normalize → rank → radar | `peer_comparator.py` → `competitive_positioning.py` |
| Write equity note / PDF | full pipeline → nlp → report_builder | `report_builder.py` → `equity_note_writer.py` |
| Screen for ideas | screen → rank → shortlist | `equity_screener.py` → `idea_ranker.py` |

---

## Universe Parameters

Resolve before every analysis:

```
exchange        : NSE | BSE | NYSE | NASDAQ | LSE | SGX | HKEX
ticker          : exchange:symbol  (e.g. NSE:RELIANCE, NYSE:AAPL)
sector          : FMCG | IT | BANKING | PHARMA | AUTO | ENERGY | INFRA | ...
country         : IN | US | EU | GB | SG | CN | ...
base_currency   : INR | USD | EUR | GBP | SGD
analysis_mode   : COMPANY | SECTOR | MACRO | COMPARISON
report_style    : BRIEF | STANDARD | DEEP_DIVE | INSTITUTIONAL
```

---

## Script Directory Map

### Data Pipeline (`data/`)
```
ingestion/
  fetch_company.py          ← Multi-source company data (Screener.in / Yahoo Finance / EDGAR / Bloomberg)
  fetch_financials.py       ← P&L, Balance Sheet, Cash Flow (quarterly + annual, 10Y)
  fetch_prices.py           ← Daily OHLCV, corporate actions, dividend history
  fetch_sector_data.py      ← Sector-level aggregates, peer lists, industry KPIs
  fetch_macro_data.py       ← FRED, RBI, World Bank, NSE indices, commodity prices
  fetch_global_factors.py   ← DXY, oil, gold, US10Y, VIX, global PMI, FII/DII flows
  fetch_concall.py          ← Earnings call transcripts (public filings)
  fetch_news.py             ← RSS NLP: ET, Mint, MC, Bloomberg, Reuters
  pipeline_orchestrator.sh  ← Full DAG with dependency resolution + retry

processing/
  financials_cleaner.py     ← Normalise P&L/BS/CF across reporting standards
  ratio_calculator.py       ← 60+ financial ratios, all periods, TTM calculation
  peer_normalizer.py        ← Cross-company normalisation for apples-to-apples comp
  data_validator.py         ← Schema, range, consistency checks

storage/
  cache_manager.py          ← Redis (hot) / Parquet (warm) / SQLite (cold)
```

### Analytics — Fundamentals (`analytics/fundamentals/`)
```
business_quality_scorer.py  ← ROIC, FCF, gross margin, asset intensity, TAM (PORTED from MF skill)
moat_analyzer.py            ← 5-dimension moat: pricing / switching / NE / cost / intangible
earnings_quality_analyzer.py← Beneish M-Score, accruals, CFO/NI (PORTED + extended)
management_quality_scorer.py← ROCE trend, buybacks, promoter pledge, guidance accuracy
growth_trajectory_analyzer.py← Forward EPS, PEG, estimate revisions, TAM penetration
capital_structure_analyzer.py← D/E, interest coverage, debt maturity profile, WACC
working_capital_analyzer.py  ← CCC, receivables quality, inventory turns, payables
segment_analyzer.py          ← Revenue/EBIT breakdown by segment, cross-subsidisation
concall_analyzer.py          ← NLP on earnings call: tone, guidance credibility, key themes
```

### Analytics — Valuation (`analytics/valuation/`)
```
dcf_engine.py               ← Multi-stage DCF: explicit + fade + terminal, WACC tree
comparable_comps.py         ← EV/EBITDA, P/E, P/B, EV/Sales vs peers, percentile ranks
sum_of_parts.py             ← SOTP for diversified conglomerates
reverse_dcf.py              ← "What growth is priced in?" — implied expectations model
dividend_discount_model.py  ← DDM for dividend-paying businesses (banks, utilities)
price_target_aggregator.py  ← Consensus PT, dispersion, bull/base/bear scenario PTs
```

### Analytics — Sector (`analytics/sector/`)
```
sector_classifier.py        ← GICS/NIC classification, peer group construction
sector_driver_scorer.py     ← Key sector KPIs, industry-specific metrics
peer_comparator.py          ← Side-by-side normalised comparison, rank within sector
competitive_positioning.py  ← Market share, pricing power, supply chain position
sector_cycle_detector.py    ← Where is this sector in its structural cycle?
sector_heatmap.py           ← Relative valuation heatmap across the sector
porter_five_forces.py       ← Systematic Porter's Five Forces scoring
```

### Analytics — Macro & Country (`analytics/macro/`)
```
macro_fetcher.py            ← FRED, RBI DBIE, NSE indices, PMI, CPI, rates (PORTED)
regime_detector.py          ← Growth/inflation/rates regime classifier (PORTED)
macro_linkage_analyzer.py   ← Company-specific macro sensitivity scoring
interest_rate_sensitivity.py← Duration, re-pricing risk, NIM sensitivity (banks/NBFCs)
fx_exposure_analyzer.py     ← Revenue/cost geography → FX P&L impact
inflation_pass_through.py   ← Input cost vs pricing power vs margin sensitivity
credit_cycle_analyzer.py    ← Credit availability, spreads, banking system health
```

### Analytics — Global Factors (`analytics/global/`)
```
commodity_linkage.py        ← Oil, steel, aluminium, agri: input/output price linkage
global_rates_analyzer.py    ← US Fed, ECB, BoE, BoJ: spillover to domestic markets
dxy_impact_analyzer.py      ← Dollar index → EM currency → earnings translation
fii_dii_flow_analyzer.py    ← Institutional flow patterns, sector rotation signals
supply_chain_risk_scorer.py ← Geographic concentration, single-source dependency
geopolitical_risk_scorer.py ← Tariff exposure, sanctions risk, regulatory risk
global_comp_benchmarker.py  ← Indian company vs global peers on same sector
scenario_simulator.py       ← Multi-factor macro shock scenarios (PORTED + extended)
```

### Analytics — Risk (`analytics/risk/`)
```
risk_matrix.py              ← Systematic risk matrix: probability × impact scoring
downside_scenario_builder.py← Bear case: what kills the thesis?
liquidity_risk_analyzer.py  ← Bid-ask spread, float, days-to-liquidate
insider_activity_monitor.py ← SAST disclosures, block deals, bulk deals
fraud_risk_scorer.py        ← Beneish + Benford's Law + related-party analysis
regulatory_risk_tracker.py  ← Sector-specific regulatory change monitoring
```

### Analytics — ESG (`analytics/esg/`)
```
esg_scorer.py               ← E/S/G pillar scoring, BRSR compliance (India)
controversy_monitor.py      ← News NLP: ESG controversies, legal/regulatory issues
carbon_footprint_analyzer.py← Scope 1/2/3 emissions, TCFD alignment
governance_quality_scorer.py← Board independence, related-party transactions, audit quality
```

### Analytics — Technicals (`analytics/technicals/`)
```
technical_analyzer.py       ← RSI, MACD, Bollinger, moving averages (entry timing only)
volume_analyzer.py          ← OBV, volume profile, institutional accumulation signals
support_resistance.py       ← Key S/R levels, breakout/breakdown signals
relative_strength.py        ← Stock vs sector vs index relative performance
```

### Orchestration
```
screening/
  equity_screener.py        ← Multi-factor universe screener (60+ dimensions)
  idea_ranker.py            ← Composite EQS (Equity Quality Score) ranking
  thesis_builder.py         ← Auto-generates bull/base/bear thesis from data

monitoring/
  alert_engine.py           ← Earnings, guidance, regulatory, insider alerts (PORTED)
  catalyst_tracker.py       ← Upcoming catalysts: results, AGM, capex, product launches
  price_target_monitor.py   ← Broker PT changes, consensus drift alerts
  drift_detector.py         ← Fundamental deterioration detection (PORTED)

nlp/
  concall_analyzer.py       ← Earnings call NLP: confidence, guidance quality
  news_sentiment_analyzer.py← RSS/scrape news: sentiment, controversy flags
  annual_report_parser.py   ← Annual report NLP: MD&A quality, auditor flags
  broker_note_aggregator.py ← Broker note NLP: consensus, conviction, revision

reporting/
  report_builder.py         ← Modular PDF/Excel report generator
  equity_note_writer.py     ← Structured equity research note (1-pager / deep dive)
  dashboard.py              ← Dash interactive terminal
  presentation_builder.py   ← PowerPoint output for institutional presentations

utils/
  logger.py                 ← JSON structured logging + audit trail (PORTED)
  date_utils.py             ← Business days, ex-dates, results calendar (PORTED)
  currency_converter.py     ← Multi-currency FX (PORTED)
  secrets_validator.py      ← Config validation (PORTED)
  financial_normalizer.py   ← Cross-GAAP normalisation (Ind-AS / IFRS / US-GAAP)
```

---

## EQS — Equity Quality Score (Composite Ranking)

```
EQS = weighted composite of:

  Business Quality (BQS)    × 0.25   ← ROIC, FCF, moat, margins
  Earnings Quality (EarnQS) × 0.15   ← Beneish, accruals, CFO/NI
  Management Quality (MQI)  × 0.15   ← Capital allocation, governance
  Growth Trajectory (GTS)   × 0.15   ← Forward EPS, PEG, TAM penetration
  Macro Positioning (MPS)   × 0.10   ← Sector cycle, macro tailwinds
  Valuation Attractiveness  × 0.10   ← DCF discount, comps percentile
  Financial Strength (FS)   × 0.05   ← Balance sheet, interest coverage
  ESG Quality               × 0.05   ← Governance, controversy-free

Trailing price performance: 0% weight (explicitly excluded from EQS)
```

---

## DD_PIPELINE (Full Due Diligence — 22 Steps)

```python
pipeline = [
    "fetch_company",              #  1. Identity, sector, peers
    "fetch_financials",           #  2. 10Y P&L, BS, CF (quarterly + annual)
    "fetch_prices",               #  3. Price history, corporate actions
    "fetch_macro_data",           #  4. Country macro series
    "fetch_global_factors",       #  5. Commodities, FX, global rates
    "financials_cleaner",         #  6. Normalise reporting standards
    "ratio_calculator",           #  7. 60+ ratios, TTM
    "business_quality_scorer",    #  8. BQS: ROIC, FCF, margins
    "moat_analyzer",              #  9. 5-dimension moat scoring
    "earnings_quality_analyzer",  # 10. Beneish, accruals, cash backing
    "management_quality_scorer",  # 11. Capital allocation, governance
    "growth_trajectory_analyzer", # 12. Forward EPS, PEG, TAM
    "capital_structure_analyzer", # 13. WACC, debt maturity, coverage
    "working_capital_analyzer",   # 14. CCC, receivables, inventory
    "segment_analyzer",           # 15. Revenue/EBIT by segment
    "dcf_engine",                 # 16. Multi-stage DCF, sensitivity
    "comparable_comps",           # 17. EV/EBITDA, P/E vs peers
    "macro_linkage_analyzer",     # 18. Macro sensitivity scoring
    "fx_exposure_analyzer",       # 19. FX impact quantification
    "commodity_linkage",          # 20. Input/output price sensitivity
    "risk_matrix",                # 21. Probability × impact risk map
    "scenario_simulator",         # 22. Bull/base/bear scenarios
    # → thesis_builder → report_builder (PDF output)
]
```

---

## Trigger Examples

```
"Deep dive on Reliance Industries"
→ full DD pipeline for NSE:RELIANCE

"Compare Infosys vs TCS vs Wipro"
→ peer_comparator(tickers=[NSE:INFY, NSE:TCS, NSE:WIPRO])

"What macro factors affect Indian pharma?"
→ sector_driver_scorer(sector=PHARMA, country=IN) + macro_linkage_analyzer

"Bull and bear case for Zomato"
→ thesis_builder(ticker=NSE:ZOMATO, mode=BULL_BEAR)

"How does a strong dollar affect IT sector margins?"
→ fx_exposure_analyzer(sector=IT, currency=USD) + dxy_impact_analyzer

"DCF for HDFC Bank with sensitivity table"
→ dcf_engine(ticker=NSE:HDFCBANK, output=PDF_WITH_SENSITIVITY)

"Commodity exposure of Hindalco"
→ commodity_linkage(ticker=NSE:HINDALCO, commodities=[aluminium, coal, caustic_soda])

"Earnings quality red flags in Adani Enterprises"
→ earnings_quality_analyzer(ticker=NSE:ADANIENT) + fraud_risk_scorer

"Sector deep dive: Indian EV ecosystem"
→ sector_driver_scorer + competitive_positioning + supply_chain_risk_scorer

"Write a 2-page equity note on Asian Paints"
→ full DD pipeline → equity_note_writer(format=TWO_PAGE, style=institutional)

"How are global interest rates affecting NBFC stocks?"
→ global_rates_analyzer + credit_cycle_analyzer + peer_comparator(sector=NBFC)
```

---

## Extending the Skill

1. **Add a new data source** → subclass `BaseCompanyFetcher` in `data/ingestion/fetch_company.py`
2. **Add a new valuation model** → drop `.py` in `analytics/valuation/`, register in `config.template.yaml`
3. **Add a new country** → add section in `config.template.yaml` under `exchanges:` and implement adapter
4. **Add a sector model** → drop `.py` in `analytics/sector/`, add sector-specific KPIs to `config/sector_kpis.json`
5. **Customise EQS weights** → edit `ranking:` in `config/secrets.yaml`

---

## ME.md — Personalization Layer

The `ME.md` file (user-provided, gitignored) teaches the skill to write like a specific analyst:

- Writing style: first-person vs neutral, terse vs narrative
- Preferred metrics: which ratios you prioritise
- Template preferences: 1-pager vs full note
- Sector expertise: sectors where your edge is deepest
- Risk philosophy: growth vs value, cyclicals comfort level

See `ME.md.template` for the format.
