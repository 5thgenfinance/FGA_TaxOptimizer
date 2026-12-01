# Edits to apply to PROJECT_PLAN.md for version 1.1.0

The plan file was too long to be rewritten in one piece, so these edits were not applied automatically. Apply them in PROJECT_PLAN.md, then delete this file. The first edit is required: `tests/test_version.py` fails until the plan contains the version number 1.1.0.

## 1. Header (top of the file)
Replace the two lines that start with `Application version:` and `Last updated:` with:

```
Application version: 1.1.0 (see CHANGELOG.md)
Last updated: 2026-12-01 (1.1.0 is on branch `test`, pending merge to `main`; 1.0.0 is the deployed release)
```

## 2. Section 0 and section 9: add two phase rows
Add these rows to the phase tables in section 0 and section 9. Section 0 already marks phases 0 to 5 done or committed; the 'proposed' row 6 in section 9 becomes row 8.

```
| 6 | Release 1.0.0: What-if sliders and curves, 'Download Excel Version', 2026 cross-check scenarios, deployment guide | Done; released 2026-11-17 |
| 7 | Release 1.1.0: tax year 2025; import from a filed Form 1040 or 1040-SR (2023-2025, optional OCR); Schedule 1 adjustments and nonrefundable credits inputs; header-band buttons and PDF button; What-if layout | Done on `test`; pending the full test run and merge to `main` |
| 8 (proposed) | Separate status; tax-exempt interest input; QBI clarification; credits by type; durable storage only if wanted | Needs the decisions in section 11 |
```

## 3. Section 4: supported years
Replace the 'Supported years' line with:

```
**Supported years:** 2025, 2026 and 2027. The 2025 AMT, NIIT and parameter rows were added in 1.1.0 from Rev. Proc. 2024-40, the 2025 Form 6251 instructions and the One Big Beautiful Bill Act (SALT cap 40,000; senior deduction 6,000). Import maps cover Form 1040 and 1040-SR for 2023, 2024 and 2025.
```

## 4. Section 5.1: calculation order
In step 4 (AGI), add: 'less the Schedule 1 adjustments to income (`inpAdjustmentsToIncome`)'. Add after step 10: 'Nonrefundable credits (Form 1040 line 21) reduce regular tax plus AMT, not NIIT, and never below zero.'

## 5. Section 6: layout and tabs
Replace the 'Header band' and 'Main area' bullets and the 'Tabs' heading with:

```
- **Header band:** sticky, full width, navy with a bronze rule; the shield, product name and tagline, then six equal-width bronze-outline buttons: Results, What-if, Tables, Status (the showing view is filled), 'Download PDF report' and 'Download Excel Version'. Only the showing view is drawn; the What-if settings are kept while another view shows.
- **Main area:** an editable report title ('Add a client name'), the tax year and last-updated date, then the showing view.

**Views**
- **Results:** two rows of headline metrics, 'Additional LTCG at 0%' and 'Left before Schedule A', engine warnings, expandable result sections and the ordinary and LTCG bracket tables.
- **What-if:** for each of four levers, a total-tax curve and a tax-on-the-next-dollar curve over the slider's range, sharing one width with the slider so the handle sits under the dotted marker; planning notes; a comparison table. Layout settings are in `app/whatif_ui.py`.
```

Also add a bullet to the sidebar description: 'Return import: upload a Form 1040 or 1040-SR PDF; the panel shows the figures printed on the return, and requires filing status, both dates of birth and the prior year-end IRA balance, which a return does not contain.'

## 6. Section 6: PDF report
Add: 'The Download PDF report button is in the header band. The PDF is built once per set of inputs and cached.'

## 7. Section 7: known defects
No change to the table. Add below it: 'Credits: the Form 1040 line 21 input is a single amount. Refundable credits and credit-by-credit rules are not modeled.'

## 8. Section 8: testing
Add to 'Other tests': `test_2025_tables.py` (2025 tables and the owner's filed return), return-import tests and sample returns, `test_adjustments_credits.py`, `test_nav.py`, `test_header_pdf.py`, `test_whatif_ui.py`.

Add to 'Manual checks still to do': 'Upload a filed 2025 Form 1040, enter both dates of birth, and confirm the app's total tax and refund match the return.'

## 9. Section 11: open questions
Add: '11. Return import: which forms beyond 1040 and 1040-SR (Schedule 1, Schedule A, Form 8889) should be read? 12. Credits: should the line 21 total be split into individual credits?' Update item 10 to read 'Version 1.0.0 was declared on 2026-11-17.'
