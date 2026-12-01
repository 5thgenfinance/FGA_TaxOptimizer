from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
SOURCE = Path(APP).read_text(encoding="utf-8")


def test_the_pdf_button_is_filled_into_the_header_slot_not_the_results_view():
    results = SOURCE[SOURCE.index("def _results_tab"):SOURCE.index("def _reset_whatif")]
    assert "download_button" not in results
    assert 'pdf_column.container()' in SOURCE and 'key="pdf_download"' in SOURCE


def test_the_app_runs_on_every_view_with_the_pdf_button_in_place():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    for slug in ("whatif", "tables", "status", "results"):
        at.button(key=f"nav_{slug}").click().run()
        assert not at.exception, slug
