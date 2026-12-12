"""Test end-to-end della CLI (generate.main) con provider mockati: nessuna rete reale.

Copre: risoluzione modello (client genai mockato per Gemini, HTTP mockato per
OpenAI/Recraft), routing/fallback in base alle chiavi disponibili, guardrail
di costo, naming/sidecar, salvataggio vettoriale (.svg) per Recraft.
"""
import base64
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

import generate
import providers.gemini as gemini_mod
import providers.openai as openai_mod
import providers.recraft as recraft_mod


# ---------- helpers ----------


class FakeHTTPResponse:
    def __init__(self, status_code=200, json_body=None, content=b"", headers=None):
        self.status_code = status_code
        self._json_body = json_body or {}
        self.content = content
        self.headers = headers or {}
        self.text = json.dumps(json_body) if json_body is not None else content.decode(errors="ignore")

    def json(self):
        return self._json_body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("error", request=None, response=self)


def _clear_all_keys(monkeypatch):
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "RECRAFT_API_TOKEN"):
        monkeypatch.delenv(var, raising=False)


# ---------- Gemini: client genai mockato ----------


class FakeInline:
    def __init__(self, data: bytes, mime_type="image/png"):
        self.data = data
        self.mime_type = mime_type


class FakeCandidate:
    def __init__(self, data: bytes, finish_reason="STOP"):
        part = SimpleNamespace(inline_data=FakeInline(data))
        self.content = SimpleNamespace(parts=[part])
        self.finish_reason = finish_reason


class FakeGeminiClient:
    def __init__(self, available_model_names, image_bytes):
        self._available = available_model_names
        self._image_bytes = image_bytes
        self.models = SimpleNamespace(
            list=lambda: [SimpleNamespace(name=n) for n in self._available],
            generate_content=self._generate_content,
        )

    def _generate_content(self, model, contents, config):
        return SimpleNamespace(candidates=[FakeCandidate(self._image_bytes)])


def test_gemini_full_flow_with_mocked_client(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    fake_client = FakeGeminiClient(
        available_model_names=["models/gemini-3-pro-image"], image_bytes=b"FAKE-PNG-BYTES"
    )
    monkeypatch.setattr(gemini_mod.GeminiProvider, "_client", lambda self: fake_client)

    exit_code = generate.main(
        [
            "logo minimalista per centro sportivo",
            "--use-case",
            "logo",
            "--mode",
            "final",
            "--provider",
            "gemini",
            "--tier",
            "pro",
            "--yes",
        ]
    )
    assert exit_code == 0

    out_files = list((tmp_path / "assets" / "generated" / "logo").glob("*.png"))
    assert len(out_files) == 1
    assert out_files[0].read_bytes() == b"FAKE-PNG-BYTES"

    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["model"] == "gemini-3-pro-image"
    assert sidecar["provider"] == "gemini"
    assert sidecar["use_case"] == "logo"


def test_gemini_dry_run_writes_no_files(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)
    exit_code = generate.main(["hero image", "--use-case", "hero", "--provider", "gemini", "--dry-run"])
    assert exit_code == 0
    assert not (tmp_path / "assets").exists()


# ---------- OpenAI: HTTP mockato ----------


def test_openai_resolves_model_from_listing_and_generates(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    def fake_get(url, headers=None, timeout=None):
        assert url == openai_mod.MODELS_URL
        return FakeHTTPResponse(200, {"data": [{"id": "gpt-image-1.5"}, {"id": "gpt-image-1-mini"}]})

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        assert url == openai_mod.GENERATIONS_URL
        b64 = base64.b64encode(b"OPENAI-PNG-BYTES").decode()
        return FakeHTTPResponse(200, {"data": [{"b64_json": b64}]})

    monkeypatch.setattr(httpx, "get", fake_get)
    monkeypatch.setattr(httpx, "post", fake_post)

    exit_code = generate.main(
        ["social post estivo", "--use-case", "social", "--mode", "final", "--provider", "openai", "--yes"]
    )
    assert exit_code == 0

    out_files = list((tmp_path / "assets" / "generated" / "social").glob("*.png"))
    assert len(out_files) == 1
    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    # gpt-image-2 non e' nella listing finta: deve scalare al primo disponibile
    assert sidecar["model"] == "gpt-image-1.5"


def test_openai_cost_guardrail_blocks_large_batch_without_yes(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    calls = []
    monkeypatch.setattr(httpx, "get", lambda *a, **k: FakeHTTPResponse(200, {"data": [{"id": "gpt-image-2"}]}))
    monkeypatch.setattr(httpx, "post", lambda *a, **k: calls.append(1))

    exit_code = generate.main(
        ["variante social", "--use-case", "social", "--mode", "final", "--provider", "openai", "--n", "6"]
    )
    assert exit_code == 2
    assert calls == []  # non deve mai arrivare a chiamare l'API di generazione


# ---------- Recraft: HTTP mockato, output vettoriale ----------


def test_recraft_logo_saves_svg(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("RECRAFT_API_TOKEN", "fake-token")
    monkeypatch.chdir(tmp_path)

    svg_bytes = b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        assert url == recraft_mod.GENERATIONS_URL
        assert json["style"] == "vector_illustration"
        return FakeHTTPResponse(200, {"data": [{"url": "https://fake.example/out.svg"}]})

    def fake_get(url, timeout=None):
        assert url == "https://fake.example/out.svg"
        return FakeHTTPResponse(200, content=svg_bytes)

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", fake_get)

    exit_code = generate.main(
        ["logo per palestra", "--use-case", "logo", "--mode", "final", "--provider", "recraft", "--yes"]
    )
    assert exit_code == 0

    out_files = list((tmp_path / "assets" / "generated" / "logo").glob("*.svg"))
    assert len(out_files) == 1
    assert out_files[0].read_bytes() == svg_bytes

    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["provider"] == "recraft"


def test_routing_auto_falls_back_to_available_key(tmp_path, monkeypatch, capsys):
    """hero preferisce openai; con solo la chiave Recraft presente deve scalare a recraft."""
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("RECRAFT_API_TOKEN", "fake-token")
    monkeypatch.chdir(tmp_path)

    raster_bytes = b"RASTER-BYTES"

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        return FakeHTTPResponse(200, {"data": [{"url": "https://fake.example/out.png"}]})

    def fake_get(url, timeout=None):
        return FakeHTTPResponse(200, content=raster_bytes)

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", fake_get)

    exit_code = generate.main(
        ["sfondo hero", "--use-case", "hero", "--mode", "final", "--provider", "auto", "--yes"]
    )
    assert exit_code == 0

    err = capsys.readouterr().err
    assert "recraft" in err  # nota di fallback stampata su stderr

    out_files = list((tmp_path / "assets" / "generated" / "hero").glob("*.png"))
    assert len(out_files) == 1
    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["provider"] == "recraft"


def test_gemini_text_only_stop_is_not_reported_as_safety_block():
    """FinishReason e' un enum: str() da' 'FinishReason.STOP', non va scambiato per un blocco."""
    import pytest
    from types import SimpleNamespace

    from google.genai import types as genai_types
    from providers import ProviderError, SafetyBlockError
    from providers.gemini import GeminiProvider

    text_part = SimpleNamespace(inline_data=None, text="solo testo")
    candidate = SimpleNamespace(
        finish_reason=genai_types.FinishReason.STOP, content=SimpleNamespace(parts=[text_part])
    )
    with pytest.raises(ProviderError) as excinfo:
        GeminiProvider()._extract_image(SimpleNamespace(candidates=[candidate]))
    assert not isinstance(excinfo.value, SafetyBlockError)

    candidate.finish_reason = genai_types.FinishReason.IMAGE_SAFETY
    with pytest.raises(SafetyBlockError):
        GeminiProvider()._extract_image(SimpleNamespace(candidates=[candidate]))


# ---------- item 6: --n < 1 rifiutato ----------


def test_n_zero_is_rejected_with_nonzero_exit(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as excinfo:
        generate.main(["qualcosa", "--use-case", "generic", "--n", "0"])
    assert excinfo.value.code != 0


def test_n_negative_is_rejected(tmp_path, monkeypatch):
    _clear_all_keys(monkeypatch)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        generate.main(["qualcosa", "--use-case", "generic", "--n", "-2"])


# ---------- item 3: le immagini gia' pagate non si perdono se una chiamata successiva fallisce ----------


def test_partial_batch_failure_keeps_already_saved_images(tmp_path, monkeypatch, capsys):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.chdir(tmp_path)

    from google.genai import errors

    call_count = {"n": 0}

    class FlakyAPIClient(FakeGeminiClient):
        def _generate_content(self, model, contents, config):
            call_count["n"] += 1
            if call_count["n"] == 2:
                # errors.APIError e' cio' che _generate_one riconosce e non ritenta oltre
                # MAX_RETRIES; qui il codice 400 non e' tra i retryable, quindi fallisce subito.
                raise errors.APIError(400, {"error": {"message": "boom"}})
            return super()._generate_content(model, contents, config)

    fake_client = FlakyAPIClient(available_model_names=["models/gemini-3-pro-image"], image_bytes=b"IMG")
    monkeypatch.setattr(gemini_mod.GeminiProvider, "_client", lambda self: fake_client)

    exit_code = generate.main(
        [
            "variante",
            "--use-case",
            "social",
            "--mode",
            "final",
            "--provider",
            "gemini",
            "--tier",
            "fast",
            "--n",
            "3",
            "--yes",
        ]
    )
    assert exit_code == 1

    out_files = sorted((tmp_path / "assets" / "generated" / "social").glob("*.png"))
    assert len(out_files) == 1  # solo la prima e' andata a buon fine prima del fallimento

    err = capsys.readouterr().err
    assert "1/3" in err
    assert str(out_files[0]) in err


# ---------- item 7: errori di trasporto diventano ProviderError, mai con la chiave nel messaggio ----------


def test_openai_connect_error_message_has_no_key(tmp_path, monkeypatch, capsys):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-super-segreta")
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(httpx, "get", lambda *a, **k: FakeHTTPResponse(200, {"data": [{"id": "gpt-image-2"}]}))
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("connection refused")))

    exit_code = generate.main(
        ["ciao", "--use-case", "social", "--mode", "final", "--provider", "openai", "--yes"]
    )
    assert exit_code == 1

    err = capsys.readouterr().err
    assert "sk-super-segreta" not in err
    assert "Errore del provider" in err


def test_recraft_connect_error_on_download_becomes_provider_error(tmp_path, monkeypatch, capsys):
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("RECRAFT_API_TOKEN", "rk-super-segreta")
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        httpx, "post", lambda *a, **k: FakeHTTPResponse(200, {"data": [{"url": "https://fake.example/x.svg"}]})
    )
    monkeypatch.setattr(httpx, "get", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("refused")))

    exit_code = generate.main(
        ["logo", "--use-case", "logo", "--mode", "final", "--provider", "recraft", "--yes"]
    )
    assert exit_code == 1

    err = capsys.readouterr().err
    assert "rk-super-segreta" not in err


# ---------- item 8: is_svg deciso dai byte/content-type restituiti, non dal flag 'vector' ----------


def test_recraft_vector_request_but_raster_response_saves_as_png(tmp_path, monkeypatch):
    """logo/icon chiedono vector_illustration a Recraft, ma se il provider risponde con un
    raster vero (byte PNG, niente '<svg'/content-type svg) il file va salvato come .png."""
    _clear_all_keys(monkeypatch)
    monkeypatch.setenv("RECRAFT_API_TOKEN", "fake-token")
    monkeypatch.chdir(tmp_path)

    png_magic = b"\x89PNG\r\n\x1a\n" + b"resto-dei-byte-non-svg"

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        assert json["style"] == "vector_illustration"
        return FakeHTTPResponse(200, {"data": [{"url": "https://fake.example/out.png"}]})

    def fake_get(url, timeout=None):
        return FakeHTTPResponse(200, content=png_magic, headers={"content-type": "image/png"})

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", fake_get)

    exit_code = generate.main(
        ["logo per palestra", "--use-case", "logo", "--mode", "final", "--provider", "recraft", "--yes"]
    )
    assert exit_code == 0

    png_files = list((tmp_path / "assets" / "generated" / "logo").glob("*.png"))
    svg_files = list((tmp_path / "assets" / "generated" / "logo").glob("*.svg"))
    assert len(png_files) == 1
    assert len(svg_files) == 0
