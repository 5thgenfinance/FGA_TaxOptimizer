"""Pure helpers for the return-import review panel (no Streamlit import, so they are unit-testable)."""
from __future__ import annotations

import math
from datetime import date
from typing import Any

COLUMNS = ["Input", "Amount", "Form line", "Page", "Confidence", "Name"]
READ_ONLY = ["Input", "Form line", "Page", "Confidence", "Name"]


def review_rows(extraction, input_rows) -> list[dict[str, Any]]:
    """One row per extracted field, labelled from tblInputMap and in its order."""
    order = {row.Name: i for i, row in enumerate(input_rows)}
    labels = {row.Name: row.Label for row in input_rows}
    found = sorted(extraction.fields.values(), key=lambda f: order.get(f.input, 999))
    return [{"Input": labels.get(f.input, f.input), "Amount": float(f.value), "Form line": f.line,
             "Page": f.page, "Confidence": round(f.confidence, 2), "Name": f.input} for f in found]


def clean_amount(value: Any) -> int | float | None:
    """A review-table cell as a JSON number; blanks and non-numbers become None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return int(number) if number == int(number) else round(number, 2)


def build_overrides(rows: list[dict[str, Any]], status: str, dob: date, ira_balance: Any,
                    spouse_dob: date | None = None) -> dict[str, Any]:
    """Values for scenario JSON: the reviewed amounts plus the inputs a return does not contain."""
    overrides: dict[str, Any] = {}
    for row in rows:
        overrides[row["Name"]] = clean_amount(row.get("Amount"))
    overrides["inpFilingStatus"] = status
    overrides["inpDateOfBirth"] = dob.isoformat()
    overrides["inpSpouseDateOfBirth"] = spouse_dob.isoformat() if (status == "Jointly" and spouse_dob) else None
    overrides["inpPriorYearEndIRABalance"] = clean_amount(ira_balance) or 0
    return overrides
