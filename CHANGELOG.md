# Changelog

This project uses Semantic Versioning (MAJOR.MINOR.PATCH). Before 1.0.0, MINOR releases added features, tax years or calculation changes, and PATCH releases fixed bugs or changed text. Version 1.0.0 was declared on 2026-11-17 after the manual checks in PROJECT_PLAN.md section 8 passed and the owner signed off. From 1.0.0, MAJOR releases change inputs or results in a way that breaks saved scenario files, MINOR releases add features or tax years, and PATCH releases fix bugs or change text.

The Excel workbook keeps its own scheme (YYYY.MAJOR.MINOR, currently 2026.3.0). The application records which workbook version its calculations were built from in `app/version.py`.

Versions 0.0.1 to 0.4.0 are labels applied afterwards to the phases in PROJECT_PLAN.md; their dates are the dates the phases were committed.

## [Unreleased]
Nothing yet.

## [1.1.0] - 2026-12-01
Adds tax year 2025, import from a filed Form 1040 or 1040-SR, two new inputs, and a header-band layout. Saved scenario files from 1.0.0 still load: the new inputs are optional and a blank means zero, so results for existing scenarios do not change.

### Added
- Tax year 2025 is now selectable. The 2025 ordinary brackets, long-term gains thresholds and standard deduction were already loaded; this adds the missing 2025 rows for AMT (`tblAMT`), the net investment income tax (`tblNIIT`) and the constants (`tblParameters`). Sources: IRS Rev. Proc. 2024-40 and the 2025 Form 6251 instructions for the AMT exemption (88,100 single, 137,000 joint, 68,500 separate), its 25% phase-out starting at 626,350 and 1,252,700 (ending at 978,750 and 1,800,700; 900,350 separate), and the 28% AMT breakpoint (239,100; 119,550 separate); the age 65 additions of 2,000 (single) and 1,600 (joint and separate); and the One Big Beautiful Bill Act for the 2025 SALT cap of 40,000 (20,000 separate) and the 6,000 senior deduction. NIIT thresholds and Social Security base amounts are unchanged.
- Import from a filed return. Upload a Form 1040 or 1040-SR PDF for tax year 2023, 2024 or 2025 (1040-A is not supported). The app reads the lines it needs from the PDF text, optionally by OCR for scanned pages, and shows a progress bar while it reads. A review table ('Printed on the return (for comparison)') lists the figures the return shows (total income, AGI, standard or itemized deduction, taxable income, total tax, payments, refund or amount owed) so you can compare them with the app's result. Pages that are not a Form 1040, such as Form 8889, are rejected rather than read as line items. Filing status, dates of birth and the prior year-end IRA balance are not on a return; the panel shows them as 'Not on the return', leaves the dates empty, and asks you to enter them before the import is applied.
- OCR is optional: install `requirements-ocr.txt` (Python packages) plus the Tesseract and Poppler programs. Without them, text-based PDFs still import. `pdfplumber` is now part of the `app` and `dev` extras.
- Two new inputs: 'Adjustments to income (Schedule 1)' and 'Nonrefundable credits (Form 1040 line 21)'. Adjustments (for example an HSA deduction) lower AGI and so also enter the Social Security worksheet. Credits reduce regular tax plus AMT, but not the net investment income tax, and never below zero. Both are in `data/tblInputMap.csv`, the tooltips, the user guide, the scenario JSON, and the 2023, 2024 and 2025 import maps.
- Header band buttons. The four views (Results, What-if, Tables, Status), 'Download PDF report' and 'Download Excel Version' are six equal-width bronze-outline buttons in the navy header band. The showing view is filled bronze. Only the showing view is drawn, and the What-if sliders and checkboxes keep their settings while another view is showing.
- `app/whatif_ui.py`: the layout of the What-if curves and sliders, with its pixel settings in one place.
- `tests/test_2025_tables.py`: tax at every 2025 bracket top for single and joint, the 2025 gains thresholds, AMT exemption phase-out and breakpoint, NIIT thresholds, senior standard deductions, and a calculation of the owner's filed 2025 return (regular tax within 1.50 of the 7,500 on line 16).
- Tests for the return import and its sample returns, the new inputs (including a check against the owner's 2025 return), the header buttons and view switching, the header PDF button, and the What-if layout settings.
- A shared-password sign-in (`app/auth_gate.py`), ported from the FGA forecaster. It is off unless `app_password` is set in the app's secrets, so `test` and local runs open normally. Set the secret only on the deployed app.

### Changed
- The PDF button moved from the Results view to the header band. The PDF is built once per set of inputs and cached, so moving a What-if slider does not rebuild it. If the inputs cannot be calculated the button is not shown.
- The tabs became header buttons (see Added).
- What-if: each lever's two curves and its slider now fill the column (they were 60% wide) and share one width. The slider's track is offset to match the plot area, so the handle sits under the dotted marker at the same position on both curves. The 'Tax on next $' curve now has the dotted marker too, is 20 px taller (130 px), and its axis includes negative rates, so the dip where extra deductions save tax is visible. The slider's left end is 28 px right of the chart's left edge so it sits under the $0 label.
- The table tests now expect supported years 2025, 2026 and 2027 and nine AMT and NIIT rows. The unsupported-year test uses 2024.

### Fixed
- The importer read the 8,550 on Form 8889 as Form 1040 line 8. It now accepts only Form 1040 pages.
- Imported returns no longer start with a placeholder date of birth (1960-01-01), which had added age and senior deductions and understated tax. The dates stay empty until you enter them.
- Sample tax figures in the return-import test fixtures were corrected. The sample returns are test fixtures only; they are not IRS-fileable forms.

### Release checks
- Owner check on the owner's filed 2025 joint return, after entering both dates of birth: AGI 175,237, standard deduction 31,500, taxable income 143,737, total tax 16,569 and refund 1,315 matched the return.
- Still to run on the `test` branch before merging to `main`: `python -m pytest` and `python scripts/validate_tables.py`. Earlier test runs for the return import were in a sandbox only.

### Known limits
- The 2025 SALT cap is the flat 40,000. The phase-down above 500,000 of income is not modeled, as for the other years.
- Credits are one combined input. Individual credits (such as the foreign tax credit, 170 on the owner's 2025 return) are not modeled separately, and refundable credits are not handled.
- The import reads Form 1040 and 1040-SR only. Schedules and other forms are not read, and it does not replace entering Schedule A detail.
- The workbook template has no cells for the two new inputs. Excel upload leaves them blank, and the xlwings script skips them.
- The Filing status, dates of birth and prior year-end IRA balance always come from you.

## [1.0.0] - 2026-11-17
First release for deployment. The calculations, screens and documents are unchanged from 0.5.0 apart from the additions below. Deployment steps are in `docs/DEPLOYMENT.md`.

### Added
- A 'Download Excel Version' button at the right end of the header band. It serves `TaxRetirementOptimizer.xlsx` from the repository, so the downloaded file always matches the repository copy.
- What-if tax curves: above each slider, a chart of total tax across that lever's range (the other sliders held where you set them) with a second line for the tax on the next dollar, and your setting marked. Planning notes under each chart: the no-tax zone for long-term gains, the cost of short-term gains, the deductions needed before itemizing beats the standard deduction (with the saving beyond it), and how much IRA income fits under a chosen marginal rate (10% to 37%). Each lever has its own 'Show curve and notes' checkbox; a hidden lever skips its calculation. The sliders and their curves are 60% of the column width.
- What-if tab: sliders to add or remove long-term capital gains and short-term capital gains, add Schedule A deductions, and add an IRA distribution (taxed as ordinary income like a Roth conversion). It compares the current result with the adjusted one: total tax, amount due, effective rate, tax on the change, and a table of 14 measures. The sliders change a copy of the inputs only.
- Results: two new figures under the headline rows. 'Additional LTCG at 0%' is the long-term capital gains you could still realize in the 0% bracket (the 0% ceiling less taxable ordinary income and the gains already in it). 'Left before Schedule A' is how much more Schedule A deductions fit before itemizing beats the standard deduction. Each has a tooltip.
- Six 2026 cross-check scenarios (single wage earner; joint itemizer with dividends and gains; joint retirees with Social Security and a Roth conversion; single filer age 75 with an RMD, Social Security and gains; single high earner with net investment income tax; joint filers realizing gains in the 0% bracket), each with expected results worked out independently of the app.
- `docs/DEPLOYMENT.md`: release checklist, hosting settings, access control options, and known limits for the hosted app.

### Fixed
- A What-if test failed because it read a session key that is not available in the test harness. It now reads the named session keys.

### Release checks
- The manual checks in PROJECT_PLAN.md section 8 passed (owner sign-off, 2026-11-17).
- The six cross-check scenarios agreed with the app's results (owner report).

### Known limits carried into 1.0.0
- Filing status Separate is not supported for ordinary tax, long-term gains or the standard deduction.
- There is no tax-exempt interest input.
- The 2027 SALT cap (40,804; 20,402 separate) is derived, not read from an IRS document.
- State tax, IRMAA and ACA subsidy cliffs are not modeled.
- The app has no sign-in of its own; see `docs/DEPLOYMENT.md` for access control.

## [0.5.0] - 2026-11-17
### Added
- Brand layout from the FGA forecaster: navy sidebar with light-blue category panels, sticky navy header band with the shield, Playfair Display headings, Source Sans 3 body text, and a disclosure footer.
- Upload an Excel template (.xlsx or .xlsm) to convert it to scenario JSON and fill the forms. No copy of Excel is needed.
- Old named ranges are recognised through `excel/input_name_aliases.csv` (18 old names). Lookup order: current name, old names, fixed cell address.
- A tooltip on every input, from `app/input_help.py`. Tests fail if an input has none.
- Application version, shown in the footer and on the Status tab, with the Excel workbook version the calculations were built from.
- Documentation: user guide, architecture guide, updated specification, README.

### Changed
- Inputs moved from a tab to collapsible category panels in the sidebar (Filer, Retirement, Investments, Other income, Deductions, AMT, Payments).
- The xlwings export converts each cell value by type, lists unusable cells, and writes the title and timestamp into the workbook only after the JSON file is saved.

### Removed
- The Saved scenarios controls (Save, Load, Delete). Use Export scenario (JSON) to keep a scenario. The `scenario_store` module is still in the code but unused.

## [0.4.0] - 2026-11-16
### Added
- PDF report; saved scenarios in a local folder.

## [0.3.0] - 2026-11-16
### Added
- 2027 tax tables, the 2026 37% bracket, RMD ages 72 and 101 to 120, stacked AMT capital gains, RMD counted in Social Security provisional income.

## [0.2.0] - 2026-11-16
### Added
- Inputs form, results page, scenario JSON import and export, xlwings script.

## [0.1.0] - 2026-11-16
### Added
- Calculation modules and engine; legacy mode reproduces the saved workbook to the cent (golden test).

## [0.0.1] - 2026-11-16
### Added
- Repository skeleton, CSV tables with loader and validator, CI, Streamlit skeleton.
