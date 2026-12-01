# FGA Tax Optimizer

Fifth Generation Advisers' federal tax and retirement estimator, a Streamlit web app converted from the `TaxRetirementOptimizer.xlsx` workbook. Current version: **1.1.0** (see `CHANGELOG.md`).

It estimates one year's federal income tax: required minimum distribution, taxable Social Security, AGI, standard or itemized deduction, ordinary and capital-gains tax, net investment income tax, alternative minimum tax, nonrefundable credits, and the amount due or refunded. It is a planning estimate, not tax, legal or investment advice.

## What it does
- **Tax years 2025, 2026 and 2027**, from CSV tables in `data/` that can be updated each year without changing code.
- **Several ways to enter a scenario:** type the inputs in the sidebar, import a scenario JSON file, upload the Excel template, or upload a filed Form 1040 or 1040-SR PDF (tax years 2023 to 2025). A return import shows the figures printed on the return next to the app's result; filing status, dates of birth and the prior year-end IRA balance are not on a return and are entered by you.
- **Four views, chosen with buttons in the navy header band:** Results, What-if, Tables and Status. The header also holds 'Download PDF report' and 'Download Excel Version'.
- **What-if:** sliders for long-term gains, short-term gains, Schedule A deductions and an IRA distribution, each over a curve of total tax and of the tax on the next dollar, with planning notes.
- **PDF report** for client work, and scenario export to JSON.

## Documents
| Document | For |
|---|---|
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Advisers using the app: entering inputs, importing a return, Excel template or JSON, reading results, PDF report |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Developers: code layout, data flow, how to add an input or a tax year, testing, releases |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Release checklist, hosting settings, access control |
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | The specification and project plan: scope, tables, calculation order, known defects, open questions |
| [TaxRetirementOptimizer-Specification.md](TaxRetirementOptimizer-Specification.md) | As-built specification of the Excel workbook the app was converted from |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each version |

## Run it locally
```
python -m venv .venv
.venv/Scripts/activate            # Windows PowerShell; on macOS/Linux: source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
python scripts/validate_tables.py
python -m streamlit run streamlit_app.py
```
The project targets Python 3.11 or newer (Streamlit Community Cloud is set to 3.12).

### Reading scanned returns (optional)
Text-based return PDFs need nothing extra. To read scanned pages, install the Python packages with `python -m pip install -r requirements-ocr.txt` (or `-e '.[ocr]'`) and the Tesseract and Poppler programs on the machine. Without them the app still imports text-based PDFs.

## Branches
`main` is what Streamlit Community Cloud deploys. Work happens on `test` and reaches `main` through a pull request that the owner merges.
