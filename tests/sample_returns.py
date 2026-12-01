"""Synthetic Form 1040 / 1040-SR sample returns for testing the importer. All people and amounts are fictitious.

Tax figures are computed with tests/sample_tax.py (federal regular tax, IRS Rev. Procs. for 2023-2025), and
tests/test_sample_tax_accuracy.py re-derives every printed total from the components. They are still text
mock-ups, not the official IRS forms, and must never be filed.

    python tests/sample_returns.py OUTPUT_DIR     # writes PDFs and matching expected JSON
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

FAKE_SSN = "000-00-0000"


def _a(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return f"{value:,}."


def _row(text: str, label: str, value) -> str:
    return f"{text} {label} {_a(value)}".rstrip()


def main_pages(c: dict) -> list[list[str]]:
    y, form = c["year"], c["form"]
    new = c["numbering"] == "2025"
    head = [f"Form {form} Department of the Treasury Internal Revenue Service {y}",
            f"For the year Jan. 1-Dec. 31, {y}, or other tax year beginning , {y}, ending , 20",
            "Your first name and middle initial Last name Your social security number",
            f"Sample Taxpayer {FAKE_SSN}", "Filing Status Check only one box."]
    p = c["amounts"]
    cg_label = "7a" if new else "7"
    agi_rows = ([_row("11a Subtract line 10 from line 9. This is your adjusted gross income . . .", "11a", p["agi"]),
                 _row("11b Amount from line 11a (adjusted gross income) . . . . . . .", "11b", p["agi"])]
                if new else
                [_row("11 Subtract line 10 from line 9. This is your adjusted gross income . .", "11", p["agi"])])
    line14 = p["ded"] + (p.get("qbi") or 0) + (p.get("senior") or 0)
    ded_rows = ([_row("12e Standard deduction or itemized deductions (from Schedule A) . . .", "12e", p["ded"]),
                 _row("13a Qualified business income deduction from Form 8995 or Form 8995-A .", "13a", p.get("qbi")),
                 _row("13b Additional deductions from Schedule 1-A, line 38 . . . . . .", "13b", p.get("senior")),
                 _row("14 Add lines 12e, 13a, and 13b . . . . . . . . . . . . .", "14", line14),
                 _row("15 Subtract line 14 from line 11b. If zero or less, enter -0-. This is your taxable income . .", "15", p["taxable"])]
                if new else
                [_row("12 Standard deduction or itemized deductions (from Schedule A) . . .", "12", p["ded"]),
                 _row("13 Qualified business income deduction from Form 8995 or Form 8995-A .", "13", p.get("qbi")),
                 _row("14 Add lines 12 and 13 . . . . . . . . . . . . . . .", "14", line14),
                 _row("15 Subtract line 14 from line 11. If zero or less, enter -0-. This is your taxable income . .", "15", p["taxable"])])
    body = [f"Form {form} ({y}) Page 2",
            _row("1a Total amount from Form(s) W-2, box 1 (see instructions) . . . .", "1a", p.get("wages")),
            _row("1z Add lines 1a through 1h . . . . . . . . . . . . . . .", "1z", p.get("wages")),
            f"2a Tax-exempt interest . . . 2a {_a(p.get('te'))} b Taxable interest . . . . . 2b {_a(p.get('int'))}".rstrip(),
            f"3a Qualified dividends . . . 3a {_a(p.get('qd'))} b Ordinary dividends . . . . . 3b {_a(p.get('od'))}".rstrip(),
            "c Check if your child's dividends are included in:", "1 Line 3a 2 Line 3b",
            f"4a IRA distributions . . . 4a {_a(p.get('ira_g'))} b Taxable amount . . . . . 4b {_a(p.get('ira_t'))}".rstrip(),
            "c Check if (see instructions):", "1 Rollover 2 QCD 3",
            f"5a Pensions and annuities 5a {_a(p.get('pen_g'))} b Taxable amount . . 5b {_a(p.get('pen_t'))}".rstrip(),
            f"6a Social security benefits 6a {_a(p.get('ss_g'))} b Taxable amount . . 6b {_a(p.get('ss_t'))}".rstrip(),
            _row(f"{cg_label} Capital gain or (loss). Attach Schedule D if required . . . . .", cg_label, p.get("cg")),
            _row("8 Additional income from Schedule 1, line 10 . . . . . . . . .", "8", p.get("ai")),
            _row("9 Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7, and 8. This is your total income . .", "9", p["total_income"]),
            "10 Adjustments to income from Schedule 1, line 26 . . . . . . . . 10",
            *agi_rows, *ded_rows,
            _row("24 Add lines 22 and 23. This is your total tax . . . . . . . .", "24", p["tax"])]
    pay = [f"Form {form} ({y}) Page 3",
           _row("25a Form(s) W-2 . . . . . . . . . . . . . . . . .", "25a", p.get("wh_w2")),
           _row("25b Form(s) 1099 . . . . . . . . . . . . . . . .", "25b", p.get("wh_1099")),
           _row("25d Add lines 25a through 25c . . . . . . . . . . . . .", "25d", p.get("wh")),
           _row(f"26 {y} estimated tax payments and amount applied from {y - 1} return . .", "26", p.get("est")),
           _row("33 Add lines 25d, 26, and 32. These are your total payments . .", "33", p["pay"]),
           _row("34 If line 33 is more than line 24, subtract line 24 from line 33. Amount you overpaid .", "34", p.get("over")),
           _row("37 Subtract line 33 from line 24. This is the amount you owe . .", "37", p.get("owe"))]
    return [head, body, pay]


def schedule_d_page(c: dict) -> list[str]:
    s = c["sched_d"]
    return ["SCHEDULE D Capital Gains and Losses", f"(Form 1040) {c['year']} Attach to Form 1040 or 1040-SR.",
            "7 Net short-term capital gain or (loss). Combine lines 1a through 6 in column (h). If you have any",
            f"long-term capital gains or losses, go to Part II below. Otherwise, go to Part III on the back . . . . 7 {_a(s['st'])}".rstrip(),
            "15 Net long-term capital gain or (loss). Combine lines 8a through 14 in column (h). Then, go to Part III",
            f"on the back . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 15 {_a(s['lt'])}".rstrip(),
            f"16 Combine lines 7 and 15 and enter the result . . . . . . . . . . . . . . 16 {_a(s['total'])}".rstrip()]


def salt_cap(c: dict) -> int:
    return 40000 if c["numbering"] == "2025" else 10000


def schedule_a_page(c: dict) -> list[str]:
    s = c["sched_a"]
    cap = f"${salt_cap(c):,}"
    return ["SCHEDULE A Itemized Deductions OMB No. 1545-0074", f"(Form 1040) Attach to Form 1040 or 1040-SR. {c['year']}",
            f"1 Medical and dental expenses (see instructions) . . . . . 1 {_a(s.get('med'))}".rstrip(),
            "5 State and local taxes (SALT).",
            f"c State and local personal property taxes . . . . . . . . 5c {_a(s.get('prop'))}".rstrip(),
            f"d Add lines 5a through 5c . . . . . . . . . . . . . 5d {_a(s['salt'])}".rstrip(),
            f"e Enter the smaller of line 5d or {cap} ($5,000 if married filing",
            f"separately). . . . . . . . . . . . . . . . . . . 5e {_a(min(s['salt'], salt_cap(c)))}",
            f"8e Add lines 8a through 8c . . . . . . . . . . . . . 8e {_a(s.get('mort'))}".rstrip(),
            f"11 Gifts by cash or check. If you made any gift of $250 or more, see instructions . . . . . 11 {_a(s.get('gifts'))}".rstrip(),
            "17 Add the amounts in the far right column for lines 4 through 16. Also, enter this amount",
            f"on Form 1040 or 1040-SR, line 12 . . . . . . . . . . . . . . . . . 17 {_a(s['total'])}"]


def page_lines(c: dict) -> list[list[str]]:
    pages = main_pages(c)
    if c.get("sched_d"):
        pages.append(schedule_d_page(c))
    if c.get("sched_a"):
        pages.append(schedule_a_page(c))
    return pages


def build_pdf(c: dict, path) -> None:
    pdf = canvas.Canvas(str(path), pagesize=letter)
    for lines in page_lines(c):
        pdf.setFont("Courier", 6.6)
        y = 760
        for line in lines:
            pdf.drawString(30, y, line)
            y -= 10
        pdf.showPage()
    pdf.save()


def build_scanned_pdf(c: dict, path) -> None:
    """Image-only PDF (no text layer), to exercise OCR."""
    import io
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader

    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    pdf = canvas.Canvas(str(path), pagesize=letter)
    for lines in page_lines(c):
        img = Image.new("L", (2000, 2600), 255)
        draw = ImageDraw.Draw(img)
        for n, line in enumerate(lines):
            draw.text((60, 60 + n * 34), line, fill=0, font=font)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        buf.seek(0)
        pdf.drawImage(ImageReader(buf), 0, 0, width=612, height=792)
        pdf.showPage()
    pdf.save()


CASES = [
    {"name": "sample_1_2024_1040_single_wages", "year": 2024, "form": "1040", "numbering": "2024",
     "status": "single", "aged": 0,
     "amounts": {"wages": 85000, "int": 1200, "qd": 500, "od": 900, "cg": 3000, "total_income": 90100, "agi": 90100,
                 "ded": 14600, "taxable": 75500, "tax": 11424, "wh": 12000, "wh_w2": 12000, "pay": 12000, "over": 576},
     "sched_d": {"st": "(500)", "lt": 3500, "total": 3000},
     "expected": {"inpWagesAndTips": 85000, "inpTaxableInterest": 1200, "inpQualifiedDividends": 500,
                  "inpOrdinaryDividends": 900, "inpShortTermCapitalGainLoss": -500, "inpLongTermCapitalGains": 3500,
                  "inpTaxWithheld": 12000},
     "absent": ["inpScheduleADeductions", "inpIRAConversion", "inpAdditionalTax"],
     "printed": {"agi": 90100, "taxable_income": 75500, "total_tax": 11424}},
    {"name": "sample_2_2024_1040sr_mfj_retirees_itemizing", "year": 2024, "form": "1040-SR", "numbering": "2024",
     "status": "mfj", "aged": 2,
     "amounts": {"int": 2000, "qd": 3000, "od": 4000, "ira_g": 40000, "ira_t": 40000, "ss_g": 36000, "ss_t": 30600,
                 "cg": 12000, "total_income": 88600, "agi": 88600, "ded": 36000, "taxable": 52600, "tax": 4051,
                 "wh": 5000, "wh_1099": 5000, "est": 4000, "pay": 9000, "over": 4949},
     "sched_d": {"st": 0, "lt": 12000, "total": 12000},
     "sched_a": {"med": 0, "salt": 12300, "mort": 6000, "gifts": 20000, "total": 36000},
     "expected": {"inpTaxableInterest": 2000, "inpQualifiedDividends": 3000, "inpOrdinaryDividends": 4000,
                  "inpIRAConversion": 40000, "inpSocialSecurityBenefits": 36000, "inpShortTermCapitalGainLoss": 0,
                  "inpLongTermCapitalGains": 12000, "inpScheduleADeductions": 36000, "inpScheduleASALT": 12300,
                  "inpTaxWithheld": 5000, "inpAdditionalTax": 4000},
     "absent": ["inpWagesAndTips", "inpQualifiedBusinessIncome"],
     "printed": {"agi": 88600, "taxable_income": 52600, "total_tax": 4051}},
    {"name": "sample_3_2023_1040_single_wages_reit_dividends_qbi", "year": 2023, "form": "1040", "numbering": "2023",
     "status": "single", "aged": 0, "reit_dividends": 12500,
     "amounts": {"wages": 120000, "int": 300, "od": 12500, "ai": 3000, "total_income": 135800, "agi": 135800,
                 "ded": 13850, "qbi": 2500, "taxable": 119450, "tax": 22068, "wh": 22000, "wh_w2": 22000, "est": 3000,
                 "pay": 25000, "over": 2932},
     "expected": {"inpWagesAndTips": 120000, "inpTaxableInterest": 300, "inpOrdinaryDividends": 12500,
                  "inpAdditionalIncome": 3000, "inpQualifiedBusinessIncome": 2500, "inpTaxWithheld": 22000,
                  "inpAdditionalTax": 3000},
     "absent": ["inpScheduleADeductions", "inpShortTermCapitalGainLoss", "inpLongTermCapitalGains",
                "inpQualifiedDividends"],
     "printed": {"agi": 135800, "taxable_income": 119450, "total_tax": 22068}},
    {"name": "sample_4_2025_1040sr_loss_and_itemized", "year": 2025, "form": "1040-SR", "numbering": "2025",
     "status": "single", "aged": 1,
     "amounts": {"int": 1500, "qd": 2000, "od": 3000, "ira_g": 20000, "ira_t": 20000, "ss_g": 24000, "ss_t": 13425,
                 "cg": 8000, "total_income": 45925, "agi": 45925, "ded": 19000, "senior": 6000, "taxable": 20925,
                 "tax": 1093, "wh": 3000, "wh_1099": 3000, "pay": 3000, "over": 1907},
     "sched_d": {"st": "(2,000)", "lt": 10000, "total": 8000},
     "sched_a": {"salt": 4000, "mort": 3000, "gifts": 12000, "total": 19000},
     "expected": {"inpTaxableInterest": 1500, "inpIRAConversion": 20000, "inpSocialSecurityBenefits": 24000,
                  "inpShortTermCapitalGainLoss": -2000, "inpLongTermCapitalGains": 10000,
                  "inpScheduleADeductions": 19000, "inpScheduleASALT": 4000, "inpTaxWithheld": 3000},
     "absent": ["inpQualifiedBusinessIncome", "inpAdditionalTax"],
     "printed": {"agi": 45925, "taxable_income": 20925, "total_tax": 1093}},
]


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        build_pdf(case, out / f"{case['name']}.pdf")
        (out / f"{case['name']}.expected.json").write_text(
            json.dumps({"inputs": case["expected"], "absent": case["absent"], "printed": case["printed"]}, indent=2) + "\n")
    build_scanned_pdf(CASES[0], out / "sample_5_2024_1040_scanned_image_only.pdf")
    print(f"Wrote {len(CASES) + 1} PDFs to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sample_returns")
