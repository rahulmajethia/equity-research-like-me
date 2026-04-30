"""data/processing/data_validator.py — Schema, range, consistency checks for financial data."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
import pandas as pd
from utils.logger import get_logger

log = get_logger(__name__)

@dataclass
class ValidationResult:
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

class DataValidator:

    def validate_financials(self, df: pd.DataFrame) -> ValidationResult:
        r = ValidationResult(passed=True)
        if df.empty:
            r.passed = False; r.errors.append("Empty financials DataFrame")
            return r
        if "revenue" not in df.columns:
            r.passed = False; r.errors.append("Missing revenue column")
        else:
            neg = (df["revenue"].dropna() < 0).sum()
            if neg: r.errors.append(f"{neg} negative revenue rows")
        if "roic_pct" in df.columns:
            extreme = (df["roic_pct"].dropna().abs() > 200).sum()
            if extreme: r.warnings.append(f"{extreme} extreme ROIC values (>200%)")
        if "ebitda_margin_pct" in df.columns:
            impossible = (df["ebitda_margin_pct"].dropna() > 90).sum()
            if impossible: r.warnings.append(f"{impossible} implausible EBITDA margins (>90%)")
        if len(df) < 3:
            r.warnings.append("Fewer than 3 periods — trend analysis unreliable")
        return r

    def validate_prices(self, df: pd.DataFrame) -> ValidationResult:
        r = ValidationResult(passed=True)
        if df.empty:
            r.passed = False; r.errors.append("Empty price DataFrame")
            return r
        if "close" not in df.columns:
            r.passed = False; r.errors.append("Missing close column")
            return r
        neg = (df["close"] <= 0).sum()
        if neg: r.errors.append(f"{neg} non-positive close prices"); r.passed = False
        returns = df["close"].pct_change().dropna()
        extreme = (returns.abs() > 0.5).sum()
        if extreme: r.warnings.append(f"{extreme} daily returns >50% (check for splits/errors)")
        return r
