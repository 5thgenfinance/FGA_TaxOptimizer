"""IRA distribution recognition (line 4b). Synthetic text only: no real taxpayer data."""
from app import return_import as ri

MAIN = """Form 1040 Department of the Treasury 2024
For the year Jan. 1-Dec. 31, 2024, or other tax year beginning , 2024, ending , 20
4a IRA distributions . . . 4a 60,000. b Taxable amount . . . . . 4b 57,620.
c Check if (see instructions):
1 Rollover 2 QCD 3
5a Pensions and annuities 5a b Taxable amount . . 5b
"""


def test_ira_taxable_amount_goes_to_the_ira_input():
    ex = ri.extract_pages([MAIN])
    found = ex.fields["inpIRAConversion"]
    assert found.value == 57620 and found.line == "4b"
    assert "RMD" in found.note


def test_no_stale_no_input_warning_for_ira():
    ex = ri.extract_pages([MAIN])
    assert not any("IRA distributions" in w for w in ex.warnings)


def test_blank_4b_is_not_filled():
    ex = ri.extract_pages([MAIN.replace("4b 57,620.", "4b")])
    assert "inpIRAConversion" not in ex.fields
