"""Adjustments to income and nonrefundable credits in the engine."""
from datetime import date
from decimal import Decimal

import pytest

from app.calc.engine import compute
from app.models import FilerInputs


def make(year, **kw):
    base = dict(tax_year=year, filing_status="Jointly", dob=date(1970, 1, 1), spouse_dob=date(1970, 1, 1),
                wages_and_tips=Decimal(171044), taxable_interest=Decimal(5), qualified_dividends=Decimal(292),
                ordinary_dividends=Decimal(441), short_term_gain_loss=Decimal(462),
                long_term_capital_gains=Decimal(6285), tax_withheld=Decimal(17884))
    base.update(kw)
    return FilerInputs(**base)


def test_defaults_do_not_change_results(tables):
    year = tables.supported_years()[0]
    plain = compute(make(year), tables)
    explicit = compute(make(year, adjustments_to_income=Decimal(0), nonrefundable_credits=Decimal(0)), tables)
    assert plain.total_tax == explicit.total_tax and plain.agi == explicit.agi
    assert plain.adjustments == 0 and plain.credits_applied == 0


def test_adjustments_lower_agi_and_taxable_income(tables):
    year = tables.supported_years()[0]
    base = compute(make(year), tables)
    adjusted = compute(make(year, adjustments_to_income=Decimal(3000)), tables)
    assert base.agi - adjusted.agi == 3000
    assert base.adjusted_taxable_income - adjusted.adjusted_taxable_income == 3000
    assert adjusted.adjustments == 3000 and adjusted.total_tax < base.total_tax


def test_credits_reduce_total_tax_dollar_for_dollar(tables):
    year = tables.supported_years()[0]
    base = compute(make(year), tables)
    credited = compute(make(year, nonrefundable_credits=Decimal(4421)), tables)
    assert base.total_tax - credited.total_tax == 4421 and credited.credits_applied == 4421
    assert base.due_or_refund - credited.due_or_refund == 4421


def test_credits_cannot_exceed_tax_and_never_reduce_niit(tables):
    year = tables.supported_years()[0]
    big = compute(make(year, nonrefundable_credits=Decimal(10_000_000)), tables)
    assert big.credits_applied == big.regular_tax + big.amt_owed
    assert big.total_tax == big.niit
    assert any("Nonrefundable credits" in w for w in big.warnings)


def test_maxwell_2025_return_matches_the_printed_totals(tables):
    if 2025 not in tables.supported_years():
        pytest.skip("2025 tables are not loaded")
    result = compute(make(2025, adjustments_to_income=Decimal(3000), nonrefundable_credits=Decimal(4421)), tables)
    assert result.agi == 175237
    assert result.standard_deduction == 31500 and result.adjusted_taxable_income == 143737
    assert abs(result.regular_tax - Decimal(20990)) < 1
    assert abs(result.total_tax - Decimal(16569)) < 1
    assert abs(result.due_or_refund - Decimal(-1315)) < 1
