import pytest

from app.tables import load_all


@pytest.fixture(scope="session")
def tables():
    return load_all()


@pytest.fixture(autouse=True)
def _password_gate_off(monkeypatch):
    """A local .streamlit/secrets.toml with app_password would stop every app test at the sign-in page.
    The gate itself is tested in test_auth_gate.py through its helper functions."""
    from app import auth_gate
    monkeypatch.setattr(auth_gate, "gate", lambda: None)
