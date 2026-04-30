"""tests/test_business_quality_scorer.py"""
import sys, pytest
import pandas as pd
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from analytics.fundamentals.business_quality_scorer import BusinessQualityScorer

@pytest.fixture
def good_financials():
    return pd.DataFrame([
        {"period":"FY22","revenue":10000,"ebitda":2500,"ebitda_margin_pct":25,"pat":1800,
         "operating_cashflow":2000,"capex":400,"total_assets":8000,"equity":5000,
         "net_debt":1000,"invested_capital":6000,"roic_pct":22,"fcf_conversion":1.11},
        {"period":"FY23","revenue":12000,"ebitda":3200,"ebitda_margin_pct":26.7,"pat":2300,
         "operating_cashflow":2600,"capex":450,"total_assets":9500,"equity":6200,
         "net_debt":900,"invested_capital":7100,"roic_pct":24,"fcf_conversion":1.13},
        {"period":"FY24","revenue":14000,"ebitda":3900,"ebitda_margin_pct":27.9,"pat":2800,
         "operating_cashflow":3200,"capex":500,"total_assets":11000,"equity":7500,
         "net_debt":800,"invested_capital":8300,"roic_pct":26,"fcf_conversion":1.14},
    ])

@pytest.fixture
def poor_financials():
    return pd.DataFrame([
        {"period":"FY22","revenue":5000,"ebitda":500,"ebitda_margin_pct":10,"pat":200,
         "operating_cashflow":120,"capex":600,"roic_pct":5,"fcf_conversion":0.60},
        {"period":"FY23","revenue":5200,"ebitda":450,"ebitda_margin_pct":8.7,"pat":150,
         "operating_cashflow":80,"capex":700,"roic_pct":4,"fcf_conversion":0.53},
    ])

class TestBQS:
    def test_good_bqs_high(self, good_financials):
        r = BusinessQualityScorer().score(good_financials, "GOOD", wacc_pct=11)
        assert r.bqs >= 70, f"Good company should score ≥70, got {r.bqs}"

    def test_poor_bqs_low(self, poor_financials):
        r = BusinessQualityScorer().score(poor_financials, "POOR", wacc_pct=11)
        assert r.bqs <= 55, f"Poor company should score ≤55, got {r.bqs}"

    def test_value_destroying_flag(self, poor_financials):
        r = BusinessQualityScorer().score(poor_financials, "POOR", wacc_pct=11)
        assert "VALUE_DESTROYING" in r.flags

    def test_no_bad_flags_good_co(self, good_financials):
        r = BusinessQualityScorer().score(good_financials, "GOOD", wacc_pct=11)
        assert "VALUE_DESTROYING" not in r.flags

    def test_bqs_in_range(self, good_financials, poor_financials):
        for df, name in [(good_financials,"good"),(poor_financials,"poor")]:
            r = BusinessQualityScorer().score(df, name)
            assert 0 <= r.bqs <= 100

    def test_empty_returns_zero(self):
        r = BusinessQualityScorer().score(pd.DataFrame(), "EMPTY")
        assert r.bqs == 0.0

    def test_history_populated(self, good_financials):
        r = BusinessQualityScorer().score(good_financials, "GOOD")
        assert len(r.bqs_history) > 0
