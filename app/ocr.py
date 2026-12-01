"""OCR fallback for scanned returns. Optional dependencies; local processing only.

Needs: pip install pdf2image pytesseract, plus the Tesseract and Poppler binaries
(on Streamlit Community Cloud, list ``tesseract-ocr`` and ``poppler-utils`` in packages.txt).
"""
from __future__ import annotations


class OcrUnavailable(RuntimeError):
    pass


def ocr_pages(data: bytes, page_indexes: list[int], dpi: int = 300) -> dict[int, str]:
    try:
        import pytesseract
        from pdf2image import convert_from_bytes
    except ImportError as exc:  # pragma: no cover
        raise OcrUnavailable(
            "This PDF has pages without text and OCR is not installed "
            "(pdf2image, pytesseract, Tesseract, Poppler).") from exc
    result: dict[int, str] = {}
    for i in page_indexes:
        images = convert_from_bytes(data, dpi=dpi, first_page=i + 1, last_page=i + 1)
        if images:
            result[i] = pytesseract.image_to_string(images[0], config="--psm 6")
    return result
