"""Tests for the pure review helpers. The Streamlit panel itself is covered by the manual check."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS

from app import return_review as rr

INPUT_ROWS = [NS(Name="inpTaxableInterest", Label="Taxable interest"),
              NS(Name="inpWagesAndTips", Label="Wages and tips"),
              NS(Name="inpTaxWithheld", Label="Tax withheld")]


def _extraction():
    fields = {"inpTaxWithheld": NS(input="inpTaxWithheld", value=Decimal("7313"), line="25d", page=1, confidence=0.9),
              "inpTaxableInterest": NS(input="inpTaxableInterest", value=Decimal("1615"), line="2b", page=1,
                                        confidence=0.9)}
    return NS(fields=fields)


def test_rows_follow_input_map_order_and_labels():
    rows = rr.review_rows(_extraction(), INPUT_ROWS)
    assert [r["Name"] for r in rows] == ["inpTaxableInterest", "inpTaxWithheld"]
    assert rows[0]["Input"] == "Taxable interest" and rows[0]["Amount"] == 1615.0


def test_clean_amount():
    assert rr.clean_amount(1615.0) == 1615
    assert rr.clean_amount(10.456) == 10.46
    assert rr.clean_amount(float("nan")) is None
    assert rr.clean_amount(None) is None
    assert rr.clean_amount("x") is None
    assert rr.clean_amount(True) is None


def test_overrides_single_clears_spouse():
    rows = rr.review_rows(_extraction(), INPUT_ROWS)
    ov = rr.build_overrides(rows, "Single", date(1960, 5, 1), 250000.0, date(1962, 1, 1))
    assert ov["inpFilingStatus"] == "Single" and ov["inpSpouseDateOfBirth"] is None
    assert ov["inpDateOfBirth"] == "1960-05-01" and ov["inpPriorYearEndIRABalance"] == 250000
    assert ov["inpTaxWithheld"] == 7313


def test_overrides_jointly_keeps_spouse_and_user_edit():
    rows = rr.review_rows(_extraction(), INPUT_ROWS)
    rows[0]["Amount"] = 1700.0  # the user corrected a value in the table
    ov = rr.build_overrides(rows, "Jointly", date(1960, 5, 1), None, date(1962, 1, 1))
    assert ov["inpSpouseDateOfBirth"] == "1962-01-01"
    assert ov["inpTaxableInterest"] == 1700
    assert ov["inpPriorYearEndIRABalance"] == 0
