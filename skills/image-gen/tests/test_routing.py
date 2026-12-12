import json
from pathlib import Path

import routing

CONFIG = json.loads((Path(__file__).resolve().parent.parent / "config" / "models.json").read_text(encoding="utf-8"))


def _clear_all_keys(monkeypatch):
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "RECRAFT_API_TOKEN"):
        monkeypatch.delenv(var, raising=False)


def test_explicit_provider_bypasses_routing(monkeypatch, tmp_path):
    _clear_all_keys(monkeypatch)
    name, note = routing.choose_provider(CONFIG, "logo", "gemini", env_path=tmp_path / "missing.env")
    assert name == "gemini"
    assert note == ""


def test_auto_uses_preferred_provider_when_key_present(monkeypatch, tmp_path):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("RECRAFT_API_TOKEN", "rk-test")
    name, note = routing.choose_provider(CONFIG, "logo", "auto", env_path=tmp_path / "missing.env")
    assert name == "recraft"  # primo in routing.logo
    assert note == ""


def test_auto_falls_back_when_preferred_key_missing(monkeypatch, tmp_path):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "g-test")
    name, note = routing.choose_provider(CONFIG, "logo", "auto", env_path=tmp_path / "missing.env")
    assert name == "gemini"
    assert "assente" in note and "gemini" in note


def test_auto_with_no_keys_returns_preferred_anyway(monkeypatch, tmp_path):
    _clear_all_keys(monkeypatch)
    name, note = routing.choose_provider(CONFIG, "hero", "auto", env_path=tmp_path / "missing.env")
    assert name == CONFIG["routing"]["hero"][0]
    assert note == ""
