#!/usr/bin/env bash
# pipeline_orchestrator.sh — Full DD pipeline with dependency resolution
# Usage: bash pipeline_orchestrator.sh --ticker NSE:RELIANCE [--mode DEEP_DIVE] [--output-dir ./outputs]
set -euo pipefail

TICKER="${TICKER:-}"
MODE="${MODE:-STANDARD}"
OUTPUT_DIR="${OUTPUT_DIR:-./outputs}"
LOG="./logs/pipeline.log"
VENV=".venv/bin/python"
PY="${VENV:-python3}"

GREEN='\033[0;32m'; AMBER='\033[0;33m'; RED='\033[0;31m'; NC='\033[0m'

info()  { echo -e "${GREEN}[$(date +%H:%M:%S)]${NC} $*" | tee -a "$LOG"; }
warn()  { echo -e "${AMBER}[$(date +%H:%M:%S)] WARN:${NC} $*" | tee -a "$LOG"; }
error() { echo -e "${RED}[$(date +%H:%M:%S)] ERROR:${NC} $*" | tee -a "$LOG"; exit 1; }

# Parse args
for arg in "$@"; do
  case $arg in
    --ticker=*)  TICKER="${arg#*=}" ;;
    --mode=*)    MODE="${arg#*=}" ;;
    --output=*)  OUTPUT_DIR="${arg#*=}" ;;
    --ticker)    shift; TICKER="$1" ;;
    --mode)      shift; MODE="$1" ;;
  esac
done

[[ -z "$TICKER" ]] && error "Usage: $0 --ticker EXCHANGE:SYMBOL [--mode STANDARD|DEEP_DIVE]"

mkdir -p "$OUTPUT_DIR" logs
info "Starting pipeline: $TICKER | Mode: $MODE"

# Step 1: Company identity
info "Step 1/8 — Fetching company profile..."
$PY -c "
import sys; sys.path.insert(0,'.')
from data.ingestion.fetch_company import CompanyFetcher
p = CompanyFetcher().fetch('$TICKER')
print(f'  Company: {p.company_name} | Sector: {p.sector} | Currency: {p.currency}')
" 2>>"$LOG" || warn "Company fetch partial"

# Step 2: Financial history
info "Step 2/8 — Fetching 10Y financials..."
$PY -c "
import sys; sys.path.insert(0,'.')
parts = '$TICKER'.split(':')
exchange, symbol = parts[0], parts[-1]
from data.ingestion.fetch_financials import FinancialsFetcher
df = FinancialsFetcher().fetch_annual(symbol, exchange=exchange)
print(f'  Annual periods fetched: {len(df)}')
" 2>>"$LOG" || warn "Financials fetch partial"

# Step 3: Price history
info "Step 3/8 — Fetching price history..."
$PY -c "
import sys; sys.path.insert(0,'.')
parts = '$TICKER'.split(':')
exchange, symbol = parts[0], parts[-1]
from data.ingestion.fetch_prices import PriceFetcher
df = PriceFetcher().fetch_ohlcv(symbol, exchange)
print(f'  Price rows: {len(df)}')
" 2>>"$LOG" || warn "Price fetch partial"

# Step 4: Macro data
info "Step 4/8 — Fetching macro data..."
$PY -c "
import sys; sys.path.insert(0,'.')
from data.ingestion.fetch_macro_data import MacroDataFetcher
snap = {k: MacroDataFetcher().latest_value(v)
        for k,v in [('usd_inr','DEXINUS'),('us_10y','DGS10'),('vix','VIXCLS')]}
print(f'  Macro snapshot: {snap}')
" 2>>"$LOG" || warn "Macro fetch partial — FRED key may not be configured"

# Step 5: Global factors
info "Step 5/8 — Fetching global factors (commodities, FX)..."
$PY -c "
import sys; sys.path.insert(0,'.')
from data.ingestion.fetch_global_factors import GlobalFactorsFetcher
snap = GlobalFactorsFetcher().fetch_all_snapshot()
print(f'  Global snapshot keys: {list(snap.keys())}')
" 2>>"$LOG" || warn "Global factors partial"

# Step 6: News sentiment
info "Step 6/8 — Fetching recent news..."
$PY -c "
import sys; sys.path.insert(0,'.')
parts = '$TICKER'.split(':')
symbol = parts[-1]
from data.ingestion.fetch_news import NewsFetcher
items = NewsFetcher().fetch(symbol, max_per_source=5)
pos = sum(1 for i in items if i.sentiment_score > 0.1)
neg = sum(1 for i in items if i.sentiment_score < -0.1)
print(f'  News items: {len(items)} | Positive: {pos} | Negative: {neg}')
" 2>>"$LOG" || warn "News fetch partial"

# Step 7: Analytics
if [[ "$MODE" == "DEEP_DIVE" ]]; then
  info "Step 7/8 — Running full analytics pipeline (DEEP_DIVE)..."
  $PY -m screening.equity_screener --ticker "$TICKER" --mode "$MODE" \
      --output "$OUTPUT_DIR" 2>>"$LOG" || warn "Analytics partial"
else
  info "Step 7/8 — Running standard analytics..."
  $PY -c "
import sys; sys.path.insert(0,'.')
print('  Standard analytics: use python -m screening.equity_screener for full run')
  " 2>>"$LOG"
fi

# Step 8: Report
info "Step 8/8 — Pipeline complete. Run report_builder.py for PDF output."
info "✓ Pipeline finished for $TICKER | Output: $OUTPUT_DIR"
info "  Next: python reporting/report_builder.py --ticker $TICKER"
