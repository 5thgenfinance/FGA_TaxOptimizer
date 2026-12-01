"""Recognize a Form 1040 / 1040-SR (tax years with a map in data/maps) and extract line amounts.

Pure functions work on page text, so they are testable without a PDF. Real PDFs go
through ``extract_pdf``; pages with no text layer are OCRed via ``app.ocr``.
Source files are processed in memory and never written to disk.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable

MAP_DIR = Path(__file__).resolve().parent.parent / "data" / "maps"
AMOUNT = r"\(?-?\$?\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?\)?\.?|\(?-?\$?\d+(?:\.\d{1,2})?\)?\.?"
SSN_RE = re.compile(r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b")
SKIP_LINE = re.compile(r"^\d\s+(Line|Form|Rollover|QCD|PSO)\b")
# A Form 1040 / 1040-SR page starts with the form name (page 1 can be mirrored: "mroF 1040") or
# "Form 1040 (2025) Page 2". Other forms that mention 1040 (8889, 8995, 8812 ...) must not match.
MAIN_PAGE = re.compile(r"^\s*(?:mroF\s+)?(?:Form\s+)?1040(?:-SR)?\b")

Progress = Callable[[float, str], None]


class ReturnImportError(ValueError):
    pass


@dataclass
class Found:
    input: str
    value: Decimal
    page: int
    line: str
    confidence: float
    note: str = ""


@dataclass
class Extraction:
    form: str
    tax_year: int
    fields: dict[str, Found] = field(default_factory=dict)
    info: dict[str, Decimal] = field(default_factory=dict)
    printed: dict[str, Decimal] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    used_ocr: bool = False


def available_years() -> list[int]:
    return sorted(int(p.stem.split("_")[1]) for p in MAP_DIR.glob("1040_*.json"))


def load_map(year: int) -> dict[str, Any]:
    path = MAP_DIR / f"1040_{year}.json"
    if not path.exists():
        raise ReturnImportError(
            f"No line map for tax year {year}; available: {available_years()}")
    return json.loads(path.read_text(encoding="utf-8"))


def parse_amount(token: str) -> Decimal | None:
    neg = token.startswith("(") or token.startswith("-")
    clean = re.sub(r"[^0-9.]", "", token).rstrip(".")
    if not clean:
        return None
    try:
        value = Decimal(clean)
    except InvalidOperation:
        return None
    return -value if neg else value


def detect_form(pages: list[str]) -> tuple[str, int]:
    """Return ("1040" | "1040-SR", year) from page 1 (and page 2 as fallback)."""
    head = "\n".join(pages[:2])
    if re.search(r"\bF?orm\s+1040-?A\b|\b1040-A\b", head):
        raise ReturnImportError("Form 1040-A is not supported.")
    form = "1040-SR" if re.search(r"1040-SR", head) else ("1040" if "1040" in head else "")
    if not form:
        raise ReturnImportError("This does not look like a Form 1040 or 1040-SR.")
    year = re.search(r"Dec\.?\s*31,\s*(20\d{2})", head) or re.search(
        r"Form 1040(?:-SR)?\s*\((20\d{2})\)", head)
    if not year:
        raise ReturnImportError("Could not determine the tax year.")
    return form, int(year.group(1))


def _lines(page_text: str) -> list[str]:
    return [ln.strip() for ln in page_text.splitlines() if ln.strip()]


def find_amount(lines: list[str], label: str) -> tuple[Decimal, float] | None:
    """Amount following a line-number box label, e.g. ``2b 1,615.``"""
    pat = re.compile(
        rf"(?:^|\s){re.escape(label)}\s+((?:\(?-?\$?\d{{1,3}}(?:,\d{{3}})+(?:\.\d{{1,2}})?\)?\.?)"
        rf"|(?:\(?-?\$?\d+\.\d{{0,2}}\)?)|(?:\(?-?\$?\d+\)?(?=\s*$)))(?=\s|$)")
    best = None
    for ln in lines:
        if SKIP_LINE.match(ln):
            continue
        for m in pat.finditer(ln):
            tok = m.group(1)
            if "," not in tok and "." not in tok and len(tok) <= 1:
                continue  # a lone digit is usually a checkbox number
            val = parse_amount(tok)
            if val is not None:
                best = (val, 0.9 if ("," in tok or tok.endswith(".")) else 0.7)
    return best


def find_row_start(lines: list[str], regex: str, label: str) -> tuple[Decimal, float] | None:
    """Row that starts a wrapped Schedule line; the amount sits at the end of it or of the next two lines."""
    pat = re.compile(regex)
    tail = re.compile(rf"\s{re.escape(label)}\s+({AMOUNT})\s*$")
    for i, ln in enumerate(lines):
        if pat.search(ln):
            for cand in lines[i:i + 3]:
                m = tail.search(cand)
                if m:
                    val = parse_amount(m.group(1))
                    if val is not None:
                        return val, 0.8
    return None


def main_page_indexes(pages: list[str]) -> list[int]:
    """Pages that belong to the Form 1040 / 1040-SR itself, in order (at most four)."""
    return [i for i, p in enumerate(pages) if MAIN_PAGE.match(p[:120])][:4]


def extract_pages(pages: list[str], used_ocr: bool = False) -> Extraction:
    form, year = detect_form(pages)
    fmap = load_map(year)
    out = Extraction(form=form, tax_year=year, used_ocr=used_ocr)
    main = [_lines(p) for p in pages]
    main_lines = [ln for i in main_page_indexes(pages) for ln in main[i]]

    def scope(spec: dict) -> tuple[list[str], int]:
        needle = spec.get("page_contains")
        if not needle:
            return main_lines, 1
        for i, p in enumerate(pages):
            if needle.lower() in p.lower()[:400]:
                return main[i], i + 1
        return [], 0

    for spec in fmap["fields"]:
        lines, page = scope(spec)
        if spec["mode"] == "row_start":
            hit = find_row_start(lines, spec["row_regex"], spec["line"])
        else:
            hit = find_amount(lines, spec["line"])
        if hit:
            out.fields[spec["input"]] = Found(spec["input"], hit[0], page, spec["line"], hit[1],
                                              spec.get("note", ""))
    if "inpLongTermCapitalGains" not in out.fields and "inpShortTermCapitalGainLoss" not in out.fields:
        hit = find_amount(main_lines, fmap["info"][-1]["line"])
        if hit:
            out.fields["inpLongTermCapitalGains"] = Found(
                "inpLongTermCapitalGains", hit[0], 1, fmap["info"][-1]["line"], 0.6,
                "No Schedule D found; Form 1040 total used. Split short and long term.")
            out.warnings.append("Capital gain taken from the 1040 total (no Schedule D page).")
    for item in fmap["info"][:-1]:
        hit = find_amount(main_lines, item["line"])
        if hit:
            out.info[item["key"]] = hit[0]
    for key, line in fmap["printed"].items():
        hit = find_amount(main_lines, line)
        if hit:
            out.printed[key] = hit[0]
    for key, msg in (("pension_taxable", "pensions (line 5b)"),
                     ("tax_exempt_interest", "tax-exempt interest (line 2a)")):
        if out.info.get(key):
            out.warnings.append(f"{msg} has no calculator input; review before relying on AGI.")
    if out.tax_year not in available_years():
        out.warnings.append(f"Tax year {out.tax_year} has no line map.")
    out.warnings.append("Filing status, dates of birth and prior-year-end IRA balance are not read; enter them.")
    return out


def extract_pdf(data: bytes, progress: Progress | None = None) -> Extraction:
    """Read a PDF. ``progress(fraction, message)`` is called as pages are read, so a UI can show a bar."""
    import pdfplumber

    report: Progress = progress or (lambda fraction, text: None)
    pages: list[str] = []
    ocr_needed: list[int] = []
    report(0.02, "Opening the PDF...")
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        total = max(len(pdf.pages), 1)
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append(text)
            if len(text.strip()) < 40:
                ocr_needed.append(i)
            report(0.05 + 0.55 * (i + 1) / total, f"Reading page {i + 1} of {total}...")
    if ocr_needed:
        from app.ocr import ocr_pages
        for n, i in enumerate(ocr_needed, start=1):
            pages[i] = ocr_pages(data, [i]).get(i, "")
            report(0.6 + 0.3 * n / len(ocr_needed), f"Running OCR on page {i + 1} ({n} of {len(ocr_needed)})...")
    report(0.95, "Finding the form lines...")
    result = extract_pages(pages, used_ocr=bool(ocr_needed))
    report(1.0, "Done")
    return result


def redact(text: str) -> str:
    """Mask SSN-shaped numbers before any logging or display."""
    return SSN_RE.sub("XXX-XX-XXXX", text)
