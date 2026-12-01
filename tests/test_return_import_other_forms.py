"""Lines on other forms attached to the return must not be read as Form 1040 lines. Synthetic text only."""
from app import return_import as ri

PAGE1 = """mroF 1040 Department of the Treasury Internal Revenue Service 2025
For the year Jan. 1-Dec. 31, 2025, or other tax year beginning , 2025, ending , 20
1a Total amount from Form(s) W-2, box 1 (see instructions) . . . . . . 1a 171,044.
1z Add lines 1a through 1h . . . . . . . . . . . . 1z 171,044.
2a Tax-exempt interest . . . 2a 0. b Taxable interest . . . . . 2b 5.
3a Qualified dividends . . . 3a 292. b Ordinary dividends . . . . . 3b 441.
6,747.
7a Capital gain or (loss). Attach Schedule D if required . . . . . . 7a
8 Additional income from Schedule 1, line 10 . . . . . . . . . . . . 8
9 Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a, and 8. This is your total income . . . 9 178,237.
10 Adjustments to income from Schedule 1, line 26 . . . . . . . . . . 10 3,000.
11a Subtract line 10 from line 9. This is your adjusted gross income . . . 11a 175,237.
"""

PAGE2 = """Form 1040 (2025) Page 2
11b Amount from line 11a (adjusted gross income) . . . . . . 11b 175,237.
12e Standard deduction or itemized deductions (from Schedule A) . . . 12e 31,500.
15 Subtract line 14 from line 11b. If zero or less, enter -0-. This is your taxable income . . 15 143,737.
24 Add lines 22 and 23. This is your total tax . . . 24 16,569.
25d Add lines 25a through 25c . . . . . . . 25d 17,884.
"""

FORM_8889 = """8889 Health Savings Accounts (HSAs) OMB No. 1545-0074
Form 2025 Attach to Form 1040, 1040-SR, or 1040-NR.
3 If you were, or were considered, an eligible individual with the same coverage, enter $4,300 . . . 3 8,550.
8 Add lines 6 and 7 . . . . . . . . . . . . . . . . . . . . . . . . . . . . 8 8,550.
"""

FORM_8812 = """SCHEDULE 8812 Credits for Qualifying Children OMB No. 1545-0074
(Form 1040) and Other Dependents 2025
1 Enter the amount from line 11a of your Form 1040, 1040-SR, or 1040-NR . . . . 1 175,237.
"""


def test_other_forms_are_not_main_pages():
    pages = [PAGE1, PAGE2, FORM_8889, FORM_8812]
    assert ri.main_page_indexes(pages) == [0, 1]


def test_form_8889_line_8_is_not_schedule_1_income():
    ex = ri.extract_pages([PAGE1, PAGE2, FORM_8889, FORM_8812])
    assert "inpAdditionalIncome" not in ex.fields
    assert ex.fields["inpWagesAndTips"].value == 171044
    assert ex.fields["inpTaxWithheld"].value == 17884
    assert ex.printed["agi"] == 175237
    assert ex.printed["taxable_income"] == 143737
    assert ex.printed["total_tax"] == 16569


def test_order_of_attached_forms_does_not_matter():
    ex = ri.extract_pages([PAGE1, FORM_8889, PAGE2])
    assert "inpAdditionalIncome" not in ex.fields
    assert ex.printed["agi"] == 175237
