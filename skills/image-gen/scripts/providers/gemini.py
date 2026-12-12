"""Provider Gemini (Nano Banana / Nano Banana Pro) via google-genai SDK."""
from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

from .base import GeneratedImage, Provider, ProviderError, SafetyBlockError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import resolve  # noqa: E402
from keys import load_api_key  # noqa: E402

RETRYABLE_HTTP_CODES = {429, 500, 502, 503, 504}
MAX_RETRIES = 3


class GeminiProvider(Provider):
    name = "gemini"

    def api_key_env_vars(self) -> list[str]:
        return ["GEMINI_API_KEY", "GOOGLE_API_KEY"]

    def _client(self):
        from google import genai

        key = load_api_key(self.api_key_env_vars())
        if not key:
            raise ProviderError("missing_key")
        return genai.Client(api_key=key)

    def resolve_model(
        self, candidate_ids: list[str], override: str | None = None, allow_network: bool = True
    ) -> tuple[str, str]:
        def list_ids() -> list[str]:
            client = self._client()
            return [m.name for m in client.models.list() if getattr(m, "name", None)]

        return resolve.resolve_model(
            provider_name="gemini",
            candidate_ids=candidate_ids,
            override=override,
            list_ids_fn=list_ids,
            allow_network=allow_network,
        )

    def generate(
        self,
        *,
        prompt: str,
        model: str,
        aspect_ratio: str,
        size: str,
        n: int,
        ref_images: list[Path] | None = None,
        transparent: bool = False,
        extra: dict | None = None,
    ) -> list[GeneratedImage]:
        from google import genai
        from google.genai import errors, types

        client = self._client()

        parts: list = []
        for ref in ref_images or []:
            data = Path(ref).read_bytes()
            mime = "image/png" if str(ref).lower().endswith("png") else "image/jpeg"
            parts.append(types.Part.from_bytes(data=data, mime_type=mime))
        parts.append(types.Part.from_text(text=prompt))

        config = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio, image_size=size),
        )

        images: list[GeneratedImage] = []
        for _ in range(n):
            images.append(self._generate_one(client, model, parts, config, errors))
        return images

    def _generate_one(self, client, model, parts, config, errors) -> GeneratedImage:
        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                response = client.models.generate_content(model=model, contents=parts, config=config)
                return self._extract_image(response)
            except SafetyBlockError:
                raise
            except errors.APIError as exc:
                last_error = exc
                if getattr(exc, "code", None) not in RETRYABLE_HTTP_CODES or attempt == MAX_RETRIES - 1:
                    raise ProviderError(f"Errore Gemini ({exc.code}): {exc.message}") from exc
            except (TimeoutError, ConnectionError) as exc:
                last_error = exc
                if attempt == MAX_RETRIES - 1:
                    raise ProviderError(f"Errore di rete verso Gemini: {exc}") from exc
            time.sleep(2**attempt)
        raise ProviderError(f"Generazione Gemini fallita dopo {MAX_RETRIES} tentativi: {last_error}")

    def _extract_image(self, response) -> GeneratedImage:
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            raise ProviderError("Risposta Gemini senza candidati (nessuna immagine generata)")

        candidate = candidates[0]
        raw_reason = getattr(candidate, "finish_reason", None)
        # FinishReason e' un enum (str, Enum): str() darebbe "FinishReason.STOP", serve .name
        finish_reason = str(getattr(raw_reason, "name", None) or raw_reason or "")
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or [] if content else []

        for part in parts:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                data = inline.data
                if isinstance(data, str):
                    data = base64.b64decode(data)
                return GeneratedImage(data=data, mime_type=inline.mime_type or "image/png")

        if finish_reason and finish_reason.upper() not in {"STOP", ""}:
            raise SafetyBlockError(finish_reason, "Nessuna immagine nella risposta Gemini.")
        raise ProviderError("Nessuna immagine trovata nella risposta Gemini (finish_reason vuoto).")
