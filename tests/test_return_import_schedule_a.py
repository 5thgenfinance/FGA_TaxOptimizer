"""Schedule A recognition. Synthetic text only: no real taxpayer data."""
from app import return_import as ri

MAIN = """Form 1040 Department of the Treasury 2024
For the year Jan. 1-Dec. 31, 2024, or other tax year beginning , 2024, ending , 20
1z Add lines 1a through 1h . . . . . . . . . . . . . . 1z 85,000.
11 Subtract line 10 from line 9. This is your adjusted gross income . . 11 85,000.
"""

SCHED_A = """SCHEDULE A Itemized Deductions OMB No. 1545-0074
(Form 1040)
Attach to Form 1040 or 1040-SR. 2024
5 State and local taxes (SALT).
c State and local personal property taxes . . . . . . . . 5c 51.
d Add lines 5a through 5c . . . . . . . . . . . . . 5d 12,300.
e Enter the smaller of line 5d or $10,000 ($5,000 if married filing
separately). . . . . . . . . . . . . . . . . . . 5e 10,000.
11 Gifts by cash or check. If you made any gift of $250 or more,
see instructions . . . . . . . . . . . . . . . . 11 9,000.
17 Add the amounts in the far right column for lines 4 through 16. Also, enter this amount
on Form 1040 or 1040-SR, line 12 . . . . . . . . . . . . . . . . . 17 19,000.
"""


def test_schedule_a_total_and_salt_are_read():
    ex = ri.extract_pages([MAIN, SCHED_A])
    assert ex.fields["inpScheduleADeductions"].value == 19000
    assert ex.fields["inpScheduleADeductions"].line == "17"
    assert ex.fields["inpScheduleADeductions"].page == 2
    assert ex.fields["inpScheduleASALT"].value == 12300


def test_without_schedule_a_the_inputs_are_left_blank():
    ex = ri.extract_pages([MAIN])
    assert "inpScheduleADeductions" not in ex.fields
    assert "inpScheduleASALT" not in ex.fields


def test_schedule_a_page_is_not_used_as_the_form_page():
    ex = ri.extract_pages([MAIN, SCHED_A])
    assert ex.fields["inpWagesAndTips"].value == 85000
    assert ex.printed["agi"] == 85000
