"""Every money input gets a value (0 when not on the return). Synthetic text only."""
import json

from app import return_import as ri
from app import return_to_scenario as rs

NAMES = ["inpTaxYear", "inpFilingStatus", "inpDateOfBirth", "inpSpouseDateOfBirth",
         "inpPriorYearEndIRABalance", "inpWagesAndTips", "inpTaxableInterest", "inpCapitalLossCarryover",
         "inpQualifiedBusinessIncome", "inpScheduleASALT", "inpAMTOtherPreferences",
         "inpTaxWithheld", "inpAdditionalTax"]

MAIN = """Form 1040 Department of the Treasury 2024
For the year Jan. 1-Dec. 31, 2024, or other tax year beginning , 2024, ending , 20
2b Taxable interest . . . . . 2b 1,200.
13 Qualified business income deduction from Form 8995 or Form 8995-A . 13 1,039.
25d Add lines 25a through 25c . . . . . . . . . . . 25d 7,313.
26 2024 estimated tax payments and amount applied from 2023 return . . 26 2,500.
"""


def _values(ex, overrides=None):
    data = json.loads(rs.to_scenario(ex, NAMES, "T", overrides))
    return {p["name"]: p["value"] for p in data["inputs"]}


def test_found_values_are_used_and_missing_money_is_zero():
    v = _values(ri.extract_pages([MAIN]))
    assert v["inpTaxableInterest"] == 1200
    assert v["inpQualifiedBusinessIncome"] == 1039
    assert v["inpTaxWithheld"] == 7313 and v["inpAdditionalTax"] == 2500
    for name in ("inpWagesAndTips", "inpCapitalLossCarryover", "inpScheduleASALT",
                 "inpAMTOtherPreferences", "inpPriorYearEndIRABalance"):
        assert v[name] == 0


def test_status_and_dates_are_not_zero_filled():
    v = _values(ri.extract_pages([MAIN]))
    assert v["inpFilingStatus"] is None
    assert v["inpDateOfBirth"] is None and v["inpSpouseDateOfBirth"] is None
    assert v["inpTaxYear"] == 2024


def test_blank_override_falls_back_to_zero():
    v = _values(ri.extract_pages([MAIN]), {"inpTaxableInterest": None})
    assert v["inpTaxableInterest"] == 0


def test_zero_filled_lists_only_inputs_missing_from_the_return():
    ex = ri.extract_pages([MAIN])
    missing = rs.zero_filled(ex, NAMES)
    assert "inpWagesAndTips" in missing and "inpTaxableInterest" not in missing
    assert "inpFilingStatus" not in missing
