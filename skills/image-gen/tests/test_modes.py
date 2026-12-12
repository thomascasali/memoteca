"""Test delle 4 modalita' di generate.py: quote/handoff (gratis, mai rete pagata) e
draft/final (a pagamento, solo su richiesta esplicita)."""
import json
from pathlib import Path

import httpx
import pytest

import generate
import providers.gemini as gemini_mod
import providers.openai as openai_mod
import providers.recraft as recraft_mod


def _clear_all_keys(monkeypatch):
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "RECRAFT_API_TOKEN"):
        monkeypatch.delenv(var, raising=False)


def _forbid_any_http(monkeypatch):
    """Fa fallire il test se qualunque codice prova a fare una richiesta HTTP reale."""

    def _boom(*a, **k):
        raise AssertionError("chiamata HTTP inattesa in una modalita' gratuita")

    monkeypatch.setattr(httpx, "get", _boom)
    monkeypatch.setattr(httpx, "post", _boom)


def _forbid_provider_generate(monkeypatch):
    """Fa fallire il test se .generate() viene chiamato su un provider qualunque."""

    def _boom(self, **kwargs):
        raise AssertionError(f"{type(self).__name__}.generate() chiamato in una modalita' gratuita")

    monkeypatch.setattr(gemini_mod.GeminiProvider, "generate", _boom)
    monkeypatch.setattr(openai_mod.OpenAIProvider, "generate", _boom)
    monkeypatch.setattr(recraft_mod.RecraftProvider, "generate", _boom)


# ---------- default = handoff, mai una chiamata a pagamento ----------


def test_default_mode_is_handoff_and_never_calls_a_provider(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    _forbid_any_http(monkeypatch)
    _forbid_provider_generate(monkeypatch)
    monkeypatch.chdir(tmp_path)

    exit_code = generate.main(["icona per app palestra", "--use-case", "icon"])  # nessun --mode, nessuna chiave
    assert exit_code == 0

    handoff_files = list((tmp_path / "assets" / "generated" / "icon").glob("*-handoff-v1.md"))
    assert len(handoff_files) == 1
    content = handoff_files[0].read_text(encoding="utf-8")
    assert "Handoff manuale" in content
    assert "icona per app palestra" in content
    assert "import_image.py" in content

    sidecar = json.loads(handoff_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["mode"] == "handoff"


def test_handoff_mentions_text_warning_for_social_not_for_logo(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    _forbid_any_http(monkeypatch)
    monkeypatch.chdir(tmp_path)

    generate.main(["post estivo", "--use-case", "social", "--mode", "handoff"])
    social_md = next((tmp_path / "assets" / "generated" / "social").glob("*.md"))
    assert "niente testo reale" in social_md.read_text(encoding="utf-8").lower()

    generate.main(["logo palestra", "--use-case", "logo", "--mode", "handoff"])
    logo_md = next((tmp_path / "assets" / "generated" / "logo").glob("*.md"))
    assert "niente testo reale" not in logo_md.read_text(encoding="utf-8").lower()


def test_handoff_lists_ref_attachments(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)
    ref_file = tmp_path / "brand-logo.png"
    ref_file.write_bytes(b"fake")

    generate.main(["variante estiva", "--use-case", "social", "--mode", "handoff", "--ref", str(ref_file)])
    md = next((tmp_path / "assets" / "generated" / "social").glob("*.md")).read_text(encoding="utf-8")
    assert str(ref_file) in md


def test_dry_run_is_still_an_alias_for_quote_mode(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    _forbid_any_http(monkeypatch)
    _forbid_provider_generate(monkeypatch)
    monkeypatch.chdir(tmp_path)

    exit_code = generate.main(["icona", "--use-case", "icon", "--dry-run"])
    assert exit_code == 0
    assert not (tmp_path / "assets").exists()  # quote non scrive nulla


# ---------- quote: valori della tabella ----------


def test_quote_table_shows_draft_and_final_rows_with_correct_prices(tmp_path, monkeypatch, capsys):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)

    exit_code = generate.main(
        ["icona per app palestra", "--use-case", "icon", "--mode", "quote", "--provider", "recraft"]
    )
    assert exit_code == 0
    out = capsys.readouterr().out

    assert "Preventivo — icon" in out
    # bozza = tier lite, 1K, n=1 su recraft = recraft20b raster $0.022... ma icon e' vettoriale
    assert "bozza" in out
    assert "recraft/recraft20b" in out
    assert "tier=lite, 1:1, 1K, n=1" in out
    assert "unitario $0.0440" in out  # icon -> vector=True -> recraft20b vettoriale
    # finale = tier di default per 'icon' (fast), size di default (2K)
    assert "finale" in out
    assert "recraft/recraftv3" in out
    assert "tier=fast, 1:1, 2K, n=1" in out
    assert "unitario $0.0800" in out
    assert "manuale" in out
    assert "totale $0.0000" in out
    assert not (tmp_path / "assets").exists()  # quote non scrive file


def test_quote_final_row_reflects_explicit_tier_and_n(tmp_path, monkeypatch, capsys):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)

    generate.main(
        ["hero", "--use-case", "hero", "--mode", "quote", "--provider", "gemini", "--tier", "pro", "--n", "3"]
    )
    out = capsys.readouterr().out
    assert "tier=pro, 16:9, 2K, n=3" in out
    assert "totale $0.4020" in out  # 0.134 * 3


# ---------- draft: forza sempre l'opzione piu' economica ----------


def test_draft_forces_cheapest_tier_and_size_even_if_other_flags_given(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    from types import SimpleNamespace

    class FakeClient:
        def __init__(self):
            self.models = SimpleNamespace(
                list=lambda: [SimpleNamespace(name="models/gemini-3.1-flash-lite-image")],
                generate_content=self._generate_content,
            )

        def _generate_content(self, model, contents, config):
            # la config deve chiedere davvero 1K, non il 4K/pro richiesto sulla riga di comando
            assert config.image_config.image_size == "1K"
            part = SimpleNamespace(inline_data=SimpleNamespace(data=b"DRAFT-BYTES", mime_type="image/png"))
            candidate = SimpleNamespace(finish_reason="STOP", content=SimpleNamespace(parts=[part]))
            return SimpleNamespace(candidates=[candidate])

    monkeypatch.setattr(gemini_mod.GeminiProvider, "_client", lambda self: FakeClient())

    exit_code = generate.main(
        [
            "prova",
            "--use-case",
            "hero",
            "--mode",
            "draft",
            "--provider",
            "gemini",
            "--tier",
            "pro",
            "--size",
            "4K",
            "--yes",
        ]
    )
    assert exit_code == 0

    out_files = list((tmp_path / "assets" / "generated" / "hero").glob("*draft-lite-v1.png"))
    assert len(out_files) == 1

    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["tier"] == "lite"
    assert sidecar["size"] == "1K"
    assert sidecar["mode"] == "draft"
    assert sidecar["model"] == "gemini-3.1-flash-lite-image"


def test_draft_requires_explicit_mode_not_triggered_by_yes_alone(tmp_path, monkeypatch):
    """--yes da solo non deve mai far scattare una chiamata a pagamento: serve --mode draft/final."""
    _clear_all_keys(monkeypatch)
    _forbid_any_http(monkeypatch)
    monkeypatch.chdir(tmp_path)

    exit_code = generate.main(["prova", "--use-case", "hero", "--yes"])
    assert exit_code == 0
    assert not list((tmp_path / "assets" / "generated" / "hero").glob("*.png"))
    assert list((tmp_path / "assets" / "generated" / "hero").glob("*handoff*.md"))


# ---------- final: il guardrail di costo resta attivo ----------


def test_final_mode_still_needs_yes_above_the_cap(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"id": "gpt-image-2"}]}

    calls = []
    monkeypatch.setattr(httpx, "get", lambda *a, **k: FakeResponse())
    monkeypatch.setattr(httpx, "post", lambda *a, **k: calls.append(1))

    exit_code = generate.main(
        ["variante", "--use-case", "social", "--mode", "final", "--provider", "openai", "--n", "6"]
    )
    assert exit_code == 2
    assert calls == []
