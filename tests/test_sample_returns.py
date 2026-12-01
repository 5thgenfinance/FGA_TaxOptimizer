"""Round-trip the synthetic sample returns through the PDF importer, and test the progress callback."""
import shutil

import pytest

from app import return_import as ri
from tests import sample_returns as sr


@pytest.mark.parametrize("case", sr.CASES, ids=[c["name"] for c in sr.CASES])
def test_sample_pdf_is_read_correctly(case, tmp_path):
    path = tmp_path / "r.pdf"
    sr.build_pdf(case, path)
    ex = ri.extract_pdf(path.read_bytes())
    assert (ex.form, ex.tax_year) == (case["form"], case["year"])
    for name, value in case["expected"].items():
        assert name in ex.fields, name
        assert ex.fields[name].value == value, name
    for name in case["absent"]:
        assert name not in ex.fields, name
    p = ex.printed
    assert p["agi"] == case["printed"]["agi"]
    assert p["taxable_income"] == case["printed"]["taxable_income"]
    assert p["total_tax"] == case["printed"]["total_tax"]
    assert not ex.used_ocr


def test_progress_callback_reports_pages_in_order(tmp_path):
    case = sr.CASES[1]
    path = tmp_path / "r.pdf"
    sr.build_pdf(case, path)
    calls = []
    ri.extract_pdf(path.read_bytes(), progress=lambda f, t: calls.append((f, t)))
    fractions = [f for f, _ in calls]
    assert fractions == sorted(fractions) and fractions[-1] == 1.0
    assert any("page 1 of 5" in t for _, t in calls)
    assert all(0 <= f <= 1 for f in fractions)


@pytest.mark.skipif(not (shutil.which("tesseract") and shutil.which("pdftoppm")), reason="OCR tools not installed")
def test_scanned_sample_goes_through_ocr(tmp_path):
    path = tmp_path / "s.pdf"
    sr.build_scanned_pdf(sr.CASES[0], path)
    ex = ri.extract_pdf(path.read_bytes())
    assert ex.used_ocr
    assert ex.printed.get("agi") == 90100
