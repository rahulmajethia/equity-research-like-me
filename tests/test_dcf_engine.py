"""tests/test_dcf_engine.py"""
import sys, pytest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from analytics.valuation.dcf_engine import DCFEngine

@pytest.fixture
def engine(): return DCFEngine()

class TestDCF:
    def test_positive_base_gives_value(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=1000, shares_outstanding_cr=100,
                               wacc_pct=12, terminal_growth_pct=5, current_price=150)
        assert r.intrinsic_value_per_share > 0

    def test_upside_calculated(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=1000, shares_outstanding_cr=100,
                               wacc_pct=12, terminal_growth_pct=5, current_price=50)
        assert r.upside_pct is not None

    def test_undervalued_when_price_low(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=1000, shares_outstanding_cr=100,
                               wacc_pct=12, terminal_growth_pct=5, current_price=1)
        assert r.verdict == "UNDERVALUED"

    def test_overvalued_when_price_high(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=100, shares_outstanding_cr=1000,
                               wacc_pct=12, terminal_growth_pct=5, current_price=10000)
        assert r.verdict == "OVERVALUED"

    def test_sensitivity_table_generated(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=1000, shares_outstanding_cr=100,
                               wacc_pct=12, terminal_growth_pct=5)
        assert r.sensitivity_table is not None and not r.sensitivity_table.empty

    def test_ev_components_sum(self, engine):
        r = engine.calculate("TEST", base_fcf_cr=1000, shares_outstanding_cr=100, wacc_pct=12)
        assert abs(r.pv_explicit_cr + r.pv_terminal_cr - r.enterprise_value_cr) < 1

    def test_terminal_growth_lt_wacc(self, engine):
        """Should not crash when terminal growth nearly equals WACC."""
        r = engine.calculate("TEST", base_fcf_cr=500, shares_outstanding_cr=50,
                               wacc_pct=10, terminal_growth_pct=9.5)
        assert r.intrinsic_value_per_share >= 0
