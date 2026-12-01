"""Streamlit panel: upload a Form 1040 / 1040-SR PDF, review the amounts, apply them to the form.

Call ``render(tables, handle_import)`` at the top of ``_scenario_tools`` in streamlit_app.py, so
that an apply sets the input widgets' values before they are created. The PDF is read in memory;
only the extracted numbers are kept in session state (never the file, names or SSNs).
"""
from __future__ import annotations

from datetime import date
from typing import Callable

import pandas as pd
import streamlit as st

from app import form_state, return_import, return_review, return_to_scenario

MAX_BYTES = 15 * 1024 * 1024
TOKEN_KEY, RESULT_KEY = "_ret_token", "_ret_result"


def _extract(upload) -> return_import.Extraction | str:
    """Extraction, or an error message that contains no document text."""
    if upload.size > MAX_BYTES:
        return "The file is larger than 15 MB."
    try:
        return return_import.extract_pdf(upload.getvalue())
    except return_import.ReturnImportError as exc:
        return str(exc)
    except ImportError:
        return "PDF reading is not installed (pdfplumber), or OCR is needed and not installed."
    except Exception as exc:  # noqa: BLE001 - unreadable or encrypted PDFs
        if type(exc).__name__ == "OcrUnavailable":
            return str(exc)
        return "The PDF could not be read. It may be encrypted or damaged."


def _state_default(field: str, fallback):
    return st.session_state.get(form_state.state_key(field), fallback)


def render(tables, handle_import: Callable[[bytes, object], None]) -> None:
    input_rows = list(tables.rows("tblInputMap"))
    names = [row.Name for row in input_rows]
    with st.expander("Import return (1040 / 1040-SR PDF)"):
        st.caption("The PDF is read in memory and is not saved. Review every amount before applying. "
                   "Scanned pages are read with OCR when it is installed.")
        upload = st.file_uploader("Form 1040 or 1040-SR (PDF)", type=["pdf"], key="return_upload")
        if upload is None:
            st.session_state.pop(TOKEN_KEY, None)
            st.session_state.pop(RESULT_KEY, None)
            return
        token = (upload.name, upload.size)
        if st.session_state.get(TOKEN_KEY) != token:
            st.session_state[TOKEN_KEY] = token
            st.session_state[RESULT_KEY] = _extract(upload)
        extraction = st.session_state.get(RESULT_KEY)
        if not isinstance(extraction, return_import.Extraction):
            st.error(extraction or "Nothing could be read from this file.")
            return

        st.markdown(f"**Form {extraction.form}, tax year {extraction.tax_year}**"
                    + (" (read with OCR; check carefully)" if extraction.used_ocr else ""))
        if extraction.tax_year not in tables.supported_years():
            st.warning(f"Tax year {extraction.tax_year} is not a calculable year here "
                       f"({', '.join(str(y) for y in tables.supported_years())}). The amounts load, and the "
                       "calculator uses the tax year selected in the sidebar.")
        frame = pd.DataFrame(return_review.review_rows(extraction, input_rows), columns=return_review.COLUMNS)
        edited = st.data_editor(
            frame, hide_index=True, key="return_review", use_container_width=True,
            disabled=return_review.READ_ONLY,
            column_config={"Amount": st.column_config.NumberColumn("Amount", format="$%.0f"),
                           "Name": None},
        )
        if frame.empty:
            st.info("No amounts were recognized. Check that this is a filled-in return.")
        for warning in extraction.warnings:
            st.warning(warning)
        if extraction.printed:
            with st.expander("Printed on the return (for comparison)"):
                st.dataframe([{"Item": k.replace("_", " ").title(), "Amount": float(v)}
                              for k, v in extraction.printed.items()], hide_index=True)

        st.markdown("**Not on the return**")
        status_options = list(form_state.STATUS_OPTIONS)
        current = _state_default("filing_status", status_options[0])
        status = st.selectbox("Filing status", status_options,
                              index=status_options.index(current) if current in status_options else 0,
                              key="ret_status")
        dob = st.date_input("Date of birth", value=_state_default("dob", form_state.DEFAULT_DOB),
                            min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key="ret_dob")
        spouse_dob = None
        if status == "Jointly":
            spouse_dob = st.date_input("Spouse date of birth",
                                       value=_state_default("spouse_dob", form_state.DEFAULT_DOB) or form_state.DEFAULT_DOB,
                                       min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key="ret_spouse_dob")
        ira = st.number_input("IRA balance, prior year-end", min_value=0.0, step=1000.0, format="%.2f",
                              value=float(_state_default("prior_ye_ira_balance", 0.0) or 0.0), key="ret_ira")

        overrides = return_review.build_overrides(edited.to_dict("records"), status, dob, ira, spouse_dob)
        title = f"Imported {extraction.tax_year} Form {extraction.form}"
        left, right = st.columns(2)
        if left.button("Apply to inputs", key="ret_apply", type="primary"):
            text = return_to_scenario.to_scenario(extraction, names, title, overrides)
            handle_import(text.encode("utf-8"), tables)
        right.download_button(
            "Download as test case (JSON)",
            return_to_scenario.to_test_case(extraction, names, title, overrides),
            file_name=f"test_{extraction.tax_year}_{extraction.form.replace('-', '').lower()}.json",
            mime="application/json", key="ret_case",
            help="Scenario inputs plus expectedResults taken from the totals printed on the return.")
