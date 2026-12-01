"""Tests for return recognition and conversion. Synthetic text only: no real taxpayer data."""
import json
from datetime import datetime
from decimal import Decimal

import pytest

from app import return_import as ri
from app import return_to_scenario as rs

NAMES = ["inpTaxYear", "inpFilingStatus", "inpWagesAndTips", "inpTaxableInterest",
         "inpLongTermCapitalGains", "inpTaxWithheld"]

P1_2024 = """Form 1040 Department of the Treasury 2024
For the year Jan. 1-Dec. 31, 2024, or other tax year beginning , 2024, ending , 20
1a Total amount from Form(s) W-2, box 1 (see instructions) . . . . 1a 85,000.
1z Add lines 1a through 1h . . . . . . . . . . . . . . 1z 85,000.
2a Tax-exempt interest . . . 2a b Taxable interest . . . . . 2b 1,200.
3a Qualified dividends . . . 3a 500. b Ordinary dividends . . . . . 3b 900.
c Check if your child's dividends are included in:
1 Line 3a 2 Line 3b
4a IRA distributions . . . 4a b Taxable amount . . . . . 4b
7 Capital gain or (loss). Attach Schedule D if required . . . . . 7 3,000.
8 Additional income from Schedule 1, line 10 . . . . . . 8
9 Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7, and 8. This is your total income . . 9 90,100.
11 Subtract line 10 from line 9. This is your adjusted gross income . . 11 90,100.
12 Standard deduction or itemized deductions (from Schedule A) . . . 12 14,600.
15 Subtract line 14 from line 11. This is your taxable income . . 15 75,500.
24 Add lines 22 and 23. This is your total tax . . . . 24 10,000.
25d Add lines 25a through 25c . . . . . . . . . . . 25d 12,000.
26 2024 estimated tax payments and amount applied from 2023 return . . 26
33 Add lines 25d, 26, and 32. These are your total payments . . 33 12,000.
34 If line 33 is more than line 24, subtract line 24 from line 33. 34 2,000.
"""

SCHED_D = """SCHEDULE D Capital Gains and Losses
7 Net short-term capital gain or (loss). Combine lines 1a through 6 in column (h). If you have any
long-term capital gains or losses, go to Part II below . . . . 7 -500.
15 Net long-term capital gain or (loss). Combine lines 8a through 14 in column (h).
on the back . . . . . . . . . . . . . . . . . . . . 15 3,500.
"""


def test_parse_amount_variants():
    assert ri.parse_amount("1,615.") == Decimal("1615")
    assert ri.parse_amount("(2,000)") == Decimal("-2000")
    assert ri.parse_amount("-500") == Decimal("-500")
    assert ri.parse_amount("abc") is None


def test_detect_form_and_year():
    assert ri.detect_form([P1_2024]) == ("1040", 2024)
    sr = P1_2024.replace("Form 1040", "Form 1040-SR")
    assert ri.detect_form([sr])[0] == "1040-SR"


def test_rejects_1040a_and_unknown():
    with pytest.raises(ri.ReturnImportError):
        ri.detect_form(["Form 1040-A 2017 Dec. 31, 2017"])
    with pytest.raises(ri.ReturnImportError):
        ri.detect_form(["Some other document"])


def test_extract_main_lines_and_checkbox_not_confused():
    ex = ri.extract_pages([P1_2024, SCHED_D])
    f = ex.fields
    assert f["inpWagesAndTips"].value == 85000
    assert f["inpTaxableInterest"].value == 1200
    assert f["inpQualifiedDividends"].value == 500
    assert f["inpOrdinaryDividends"].value == 900
    assert f["inpTaxWithheld"].value == 12000
    assert "inpAdditionalTax" not in f
    assert f["inpShortTermCapitalGainLoss"].value == -500
    assert f["inpLongTermCapitalGains"].value == 3500
    assert ex.printed["agi"] == 90100
    assert ex.printed["total_tax"] == 10000


def test_capital_gain_falls_back_to_form_total_with_warning():
    ex = ri.extract_pages([P1_2024])
    assert ex.fields["inpLongTermCapitalGains"].value == 3000
    assert any("Schedule D" in w for w in ex.warnings)


def test_2025_numbering_uses_7a_and_11b():
    p = P1_2024.replace("2024", "2025").replace("7 Capital", "7a Capital").replace(
        ". 7 3,000.", ". 7a 3,000.").replace(". 11 90,100.", ". 11b 90,100.")
    ex = ri.extract_pages([p])
    assert ex.tax_year == 2025
    assert ex.fields["inpLongTermCapitalGains"].value == 3000
    assert ex.printed["agi"] == 90100


def test_every_map_is_wellformed_and_names_known():
    for year in ri.available_years():
        m = ri.load_map(year)
        assert m["taxYear"] == year
        assert {"total_income", "agi", "taxable_income", "total_tax"} <= set(m["printed"])
        for spec in m["fields"]:
            assert spec["input"].startswith("inp")
            if spec["mode"] == "row_start":
                assert spec["row_regex"] and spec.get("page_contains")


def test_unsupported_year_message():
    with pytest.raises(ri.ReturnImportError):
        ri.load_map(1999)


def test_scenario_json_matches_app_schema():
    ex = ri.extract_pages([P1_2024, SCHED_D])
    text = rs.to_scenario(ex, NAMES, "Test", overrides={"inpFilingStatus": "Single"},
                          now=datetime(2026, 11, 30, 12, 0))
    data = json.loads(text)
    assert data["schemaVersion"] == "1.0"
    assert [p["name"] for p in data["inputs"]] == NAMES
    vals = {p["name"]: p["value"] for p in data["inputs"]}
    assert vals["inpTaxYear"] == 2024 and vals["inpFilingStatus"] == "Single"
    assert vals["inpWagesAndTips"] == 85000
    assert data["lastUpdated"] == "2026-11-30T12:00:00"


def test_test_case_has_expected_results_from_printed_lines():
    ex = ri.extract_pages([P1_2024, SCHED_D])
    case = json.loads(rs.to_test_case(ex, NAMES, "Case"))
    exp = case["expectedResults"]
    assert exp["agi"] == 90100 and exp["total_tax"] == 10000
    assert exp["due_or_refund"] == -2000


def test_redact_masks_ssn():
    assert "123-45-6789" not in ri.redact("SSN 123-45-6789 and 123 45 6789")
