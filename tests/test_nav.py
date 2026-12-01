"""The view buttons in the header band switch views, and the what-if settings survive a switch."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
SOURCE = Path(APP).read_text(encoding="utf-8")


def run_app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=60).run()


def test_results_is_showing_by_default_and_its_button_is_the_active_one():
    at = run_app()
    assert not at.exception
    assert at.session_state["view"] == "Results"
    assert at.button(key="nav_on_results") is not None


def test_each_button_switches_to_its_view():
    at = run_app()
    for slug, name in (("whatif", "What-if"), ("tables", "Tables"), ("status", "Status"), ("results", "Results")):
        at.button(key=f"nav_{slug}").click().run()
        assert not at.exception, name
        assert at.session_state["view"] == name


def test_the_what_if_sliders_keep_their_settings_while_another_view_shows():
    at = run_app()
    at.button(key="nav_whatif").click().run()
    at.slider(key="wi_ira").set_value(25_000).run()
    at.button(key="nav_results").click().run()
    at.button(key="nav_whatif").click().run()
    assert not at.exception
    assert at.slider(key="wi_ira").value == 25_000


def test_the_view_buttons_are_inside_the_header_band():
    header = SOURCE.index('st.container(key="fga_header")')
    assert header < SOURCE.index("_nav_buttons(nav_columns)") < SOURCE.index("download_button(EXCEL_LABEL")


def test_the_header_has_six_equal_button_columns():
    assert "st.columns([2.4] + [1] * (len(VIEWS) + 2))" in SOURCE
