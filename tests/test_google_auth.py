import os

from kodu_patikra.auth import allowed_domains, is_allowed_email


def test_default_caspian_domain(monkeypatch):
    monkeypatch.delenv("GOOGLE_ALLOWED_DOMAINS", raising=False)
    assert "caspian.lt" in allowed_domains()
    assert is_allowed_email("worker@caspian.lt") is True
    assert is_allowed_email("worker@gmail.com") is False


def test_multiple_configured_domains(monkeypatch):
    monkeypatch.setenv("GOOGLE_ALLOWED_DOMAINS", "caspian.lt, caspianlogistics.lt")
    assert is_allowed_email("a@caspian.lt") is True
    assert is_allowed_email("b@caspianlogistics.lt") is True
    assert is_allowed_email("c@example.com") is False
