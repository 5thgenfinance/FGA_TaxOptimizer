"""Convert a return Extraction into scenario JSON (schemaVersion 1.0) or a test-case JSON.

Every input in tblInputMap is written. Money inputs the return does not provide are 0, not null.
Tax year, filing status and the two dates are never zero-filled: a return does not contain them
(or, for the spouse date, it is optional), so they stay null until the user supplies them.
"""
from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.return_import import Extraction

SCHEMA_VERSION = "1.0"
NOT_MONEY = frozenset({"inpTaxYear", "inpFilingStatus", "inpDateOfBirth", "inpSpouseDateOfBirth"})


def _num(value: Decimal | None) -> Any:
    if value is None:
        return None
    return int(value) if value == value.to_integral_value() else float(value)


def scenario_values(ex: Extraction, input_names: list[str],
                    overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    values: dict[str, Any] = {"inpTaxYear": ex.tax_year}
    values.update({k: _num(v.value) for k, v in ex.fields.items()})
    values.update(overrides or {})
    for name in input_names:
        if name not in NOT_MONEY and values.get(name) is None:
            values[name] = 0
    return values


def zero_filled(ex: Extraction, input_names: list[str],
                overrides: dict[str, Any] | None = None) -> list[str]:
    """Money inputs that were not on the return and were set to 0."""
    supplied = {k for k, v in (overrides or {}).items() if v is not None}
    return [n for n in input_names
            if n not in NOT_MONEY and n not in ex.fields and n not in supplied]


def to_scenario(ex: Extraction, input_names: list[str], title: str,
                overrides: dict[str, Any] | None = None, now: datetime | None = None,
                workbook_version: str = "") -> str:
    """``input_names`` must be the ordered Name column of data/tblInputMap.csv."""
    title = (title or "").strip() or f"Imported {ex.tax_year} Form {ex.form}"
    values = scenario_values(ex, input_names, overrides)
    payload = {
        "schemaVersion": SCHEMA_VERSION,
        "reportTitle": title[:200],
        "lastUpdated": (now or datetime.now()).replace(microsecond=0).isoformat(),
        "workbookVersion": workbook_version,
        "inputs": [{"name": n, "value": values.get(n)} for n in input_names],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def printed_results(ex: Extraction) -> dict[str, Any]:
    p = ex.printed
    owed, over = p.get("amount_owed"), p.get("overpaid")
    due = _num(owed) if owed else (-_num(over) if over else 0)
    out = {
        "agi": _num(p.get("agi")),
        "adjusted_taxable_income": _num(p.get("taxable_income")),
        "total_tax": _num(p.get("total_tax")),
        "tax_paid": _num(p.get("total_payments")),
        "due_or_refund": due,
    }
    return {k: v for k, v in out.items() if v is not None}


def to_test_case(ex: Extraction, input_names: list[str], title: str,
                 overrides: dict[str, Any] | None = None, now: datetime | None = None) -> str:
    """Scenario JSON plus ``expectedResults`` taken from the numbers printed on the return."""
    payload = json.loads(to_scenario(ex, input_names, title, overrides, now, "test case"))
    payload["expectedResults"] = printed_results(ex)
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
