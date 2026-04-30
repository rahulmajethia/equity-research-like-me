#!/usr/bin/env bash
# setup.sh — Equity Research Like Me Environment Bootstrap
set -euo pipefail
GREEN='\033[0;32m'; AMBER='\033[0;33m'; RED='\033[0;31m'; NC='\033[0m'
info() { echo -e "${GREEN}[INFO]${NC} $*"; }
warn() { echo -e "${AMBER}[WARN]${NC} $*"; }

# Python check
PY_VER=$(python3 --version 2>&1 | awk '{print $2}')
PY_MIN=$(echo "$PY_VER" | cut -d. -f2)
[[ ${PY_MIN} -lt 10 ]] && { echo -e "${RED}Python 3.10+ required${NC}"; exit 1; }
info "Python $PY_VER ✓"

# Venv
[[ ! -d ".venv" ]] && python3 -m venv .venv && info "Created .venv"
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
info "Dependencies installed ✓"

# NLTK
python3 -c "
import nltk
for c in ['punkt','stopwords','vader_lexicon']:
    nltk.download(c, quiet=True)
" 2>/dev/null || warn "NLTK data partial"

# Dirs
mkdir -p data/cache/parquet/{financials,prices,macro,sector} outputs/reports logs
info "Directories created ✓"

# Config
if [[ ! -f "config/secrets.yaml" ]]; then
  cp config/config.template.yaml config/secrets.yaml
  echo ""
  echo -e "  ${AMBER}┌──────────────────────────────────────────────────────┐${NC}"
  echo -e "  ${AMBER}│  ACTION: Edit config/secrets.yaml with your API keys │${NC}"
  echo -e "  ${AMBER}│  At minimum: SEC_EDGAR_USER_AGENT (free)             │${NC}"
  echo -e "  ${AMBER}│  And optionally: FRED_API_KEY (free signup)          │${NC}"
  echo -e "  ${AMBER}└──────────────────────────────────────────────────────┘${NC}"
fi

# ME.md
if [[ ! -f "config/ME.md" ]]; then
  cp config/ME.md.template config/ME.md
  warn "config/ME.md created — edit it to personalise your research style"
fi

# Smoke test
python3 - << 'PYEOF'
import importlib, sys
mods = [
    "utils.logger","utils.financial_normalizer",
    "data.ingestion.fetch_company","data.ingestion.fetch_financials",
    "analytics.fundamentals.business_quality_scorer",
    "analytics.fundamentals.moat_analyzer",
    "analytics.fundamentals.earnings_quality_analyzer",
    "analytics.valuation.dcf_engine",
    "analytics.sector.sector_driver_scorer",
    "analytics.macro.macro_linkage_analyzer",
    "analytics.global.commodity_linkage",
    "analytics.risk.risk_matrix",
    "analytics.esg.esg_scorer",
    "screening.thesis_builder",
    "monitoring.alert_engine",
]
failed = []
for m in mods:
    try: importlib.import_module(m); print(f"  ✓  {m}")
    except ImportError as e: print(f"  ✗  {m}: {e}"); failed.append(m)
if failed: print(f"\n{len(failed)} import(s) failed."); sys.exit(1)
print(f"\n✓ All {len(mods)} core modules import successfully")
PYEOF

echo ""
info "Setup complete! Next steps:"
echo "  1. Edit config/secrets.yaml (add API keys)"
echo "  2. Edit config/ME.md (personalise your research style)"
echo "  3. Validate: python utils/secrets_validator.py"
echo "  4. Run pipeline: bash data/ingestion/pipeline_orchestrator.sh --ticker NSE:RELIANCE"
echo "  5. Dashboard: python reporting/dashboard.py  →  http://localhost:8051"
echo "  6. Tests: pytest tests/ -v"
