"""tests/test_macro_linkage.py"""
import sys, pytest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from analytics.macro.macro_linkage_analyzer import MacroLinkageAnalyzer
from analytics.global.commodity_linkage import CommodityLinkageAnalyzer
from analytics.macro.fx_exposure_analyzer import FXExposureAnalyzer

class TestMacroLinkage:
    def test_it_sector_usd_sensitivity(self):
        r = MacroLinkageAnalyzer().analyse("INFY","IT",revenue_usd_pct=60)
        usd = next((s for s in r.sensitivities if s.variable=="usd_inr"), None)
        assert usd is not None
        assert usd.revenue_impact_pct > 0, "USD-heavy IT: INR depreciation should help revenue"

    def test_fmcg_crude_sensitivity(self):
        r = MacroLinkageAnalyzer().analyse("HUL","FMCG")
        assert any(s.ebitda_impact_pct < 0 for s in r.sensitivities), "Rising crude hurts FMCG margin"

    def test_positioning_score_in_range(self):
        r = MacroLinkageAnalyzer().analyse("RELI","ENERGY")
        assert 0 <= r.macro_positioning_score <= 100

    def test_metals_commodity_exposure(self):
        r = CommodityLinkageAnalyzer().analyse("TATASTEEL","METALS",is_producer=True)
        assert r.net_beneficiary is True
        assert len(r.exposures) > 0

    def test_fx_usd_inr(self):
        r = FXExposureAnalyzer().analyse("INFY","INR",revenue_geography={"USD":60,"INR":40})
        assert r.net_usd_exposure_pct == 60
        assert r.pat_impact_per_1pct_usd_inr > 0

    def test_fx_no_exposure(self):
        r = FXExposureAnalyzer().analyse("HUL","INR",revenue_geography={"INR":100})
        assert r.net_usd_exposure_pct == 0

    def test_narrative_populated(self):
        r = MacroLinkageAnalyzer().analyse("TCS","IT")
        assert len(r.narrative) > 10
