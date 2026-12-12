"""Provider OpenAI (gpt-image-2 e predecessori) via HTTP diretto (httpx).

Dettagli verificati su hex/claude-image-generation (scripts/openai.sh,
references/api-details.md) il 2026-09-27: endpoint, campi del body, ID
modello. Vedi config/models.json -> openai._verified.
"""
from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

from .base import GeneratedImage, Provider, ProviderError, SafetyBlockError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import resolve  # noqa: E402
from keys import load_api_key  # noqa: E402

MODELS_URL = "https://api.openai.com/v1/models"
GENERATIONS_URL = "https://api.openai.com/v1/images/generations"
EDITS_URL = "https://api.openai.com/v1/images/edits"
RETRYABLE_CODES = {429, 500, 502, 503, 504}
MAX_RETRIES = 3
LEGACY_FIXED_SIZES = ["1024x1024", "1536x1024", "1024x1536"]


class OpenAIProvider(Provider):
    name = "openai"

    def api_key_env_vars(self) -> list[str]:
        return ["OPENAI_API_KEY"]

    def _key(self) -> str:
        key = load_api_key(self.api_key_env_vars())
        if not key:
            raise ProviderError("missing_key")
        return key

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._key()}"}

    def resolve_model(
        self, candidate_ids: list[str], override: str | None = None, allow_network: bool = True
    ) -> tuple[str, str]:
        def list_ids() -> list[str]:
            import httpx

            resp = httpx.get(MODELS_URL, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return [m["id"] for m in resp.json().get("data", [])]

        return resolve.resolve_model(
            provider_name="openai",
            candidate_ids=candidate_ids,
            override=override,
            list_ids_fn=list_ids,
            allow_network=allow_network,
        )

    def map_size(self, model: str, aspect_ratio: str, size: str, size_map: dict) -> tuple[str, bool]:
        """Ritorna (WxH, approssimato). I modelli legacy accettano solo 3 formati fissi."""
        is_legacy = not model.startswith("gpt-image-2")
        if not is_legacy:
            wh = size_map.get(aspect_ratio, {}).get(size)
            if wh:
                return wh, False
        # fallback / modelli legacy: scegli il piu' vicino tra i 3 formati fissi
        try:
            w_str, h_str = aspect_ratio.split(":")
            ratio = float(w_str) / float(h_str)
        except (ValueError, ZeroDivisionError):
            ratio = 1.0
        if abs(ratio - 1.0) < 0.15:
            return "1024x1024", True
        return ("1536x1024", True) if ratio > 1.0 else ("1024x1536", True)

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
        import httpx

        extra = extra or {}
        size_map = extra.get("size_map", {})
        wh, approximated = self.map_size(model, aspect_ratio, size, size_map)
        quality = extra.get("quality", "medium")

        images: list[GeneratedImage] = []
        for _ in range(n):
            if ref_images:
                image = self._call_edits(httpx, prompt, model, wh, quality, ref_images, transparent)
            else:
                image = self._call_generations(httpx, prompt, model, wh, quality, transparent)
            if approximated:
                image.notes.append(
                    f"size approssimata a {wh}: '{model}' non supporta size libera, "
                    f"usato il piu' vicino tra i 3 formati fissi"
                )
            images.append(image)
        return images

    def _post_with_retry(self, httpx_mod, fn):
        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                resp = fn()
                if resp.status_code == 200:
                    return resp
                if resp.status_code in RETRYABLE_CODES and attempt < MAX_RETRIES - 1:
                    time.sleep(2**attempt)
                    continue
                self._raise_for_response(resp)
            except httpx_mod.HTTPError as exc:
                # copre timeout, connessione rifiutata/interrotta e altri errori di trasporto
                # (mai l'header Authorization: qui c'e' solo il messaggio dell'eccezione httpx)
                last_error = exc
                if attempt == MAX_RETRIES - 1:
                    raise ProviderError(f"Errore di rete verso OpenAI: {exc}") from exc
                time.sleep(2**attempt)
        raise ProviderError(f"Chiamata OpenAI fallita dopo {MAX_RETRIES} tentativi: {last_error}")

    def _raise_for_response(self, resp):
        try:
            body = resp.json()
            msg = body.get("error", {}).get("message", resp.text)
        except Exception:
            msg = resp.text
        if resp.status_code in (400, 403) and "safety" in str(msg).lower():
            raise SafetyBlockError("content_policy_violation", msg)
        raise ProviderError(f"OpenAI ha risposto HTTP {resp.status_code}: {msg}")

    def _call_generations(self, httpx_mod, prompt, model, size, quality, transparent) -> GeneratedImage:
        body = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "size": size,
            "quality": quality,
            "output_format": "png",
        }
        if transparent:
            body["background"] = "transparent"
        resp = self._post_with_retry(
            httpx_mod,
            lambda: httpx_mod.post(GENERATIONS_URL, headers=self._headers(), json=body, timeout=120),
        )
        return self._parse_image_response(resp)

    def _call_edits(self, httpx_mod, prompt, model, size, quality, ref_images, transparent) -> GeneratedImage:
        data = {"model": model, "prompt": prompt, "size": size, "quality": quality}
        if transparent:
            data["background"] = "transparent"
        files = [("image[]", (Path(p).name, Path(p).read_bytes())) for p in ref_images]
        resp = self._post_with_retry(
            httpx_mod,
            lambda: httpx_mod.post(EDITS_URL, headers=self._headers(), data=data, files=files, timeout=120),
        )
        return self._parse_image_response(resp)

    def _parse_image_response(self, resp) -> GeneratedImage:
        body = resp.json()
        entries = body.get("data") or []
        if not entries:
            raise ProviderError(f"Risposta OpenAI senza immagini: {body}")
        entry = entries[0]
        b64 = entry.get("b64_json")
        if not b64:
            raise ProviderError("OpenAI non ha restituito b64_json (impostare response senza url temporanei)")
        return GeneratedImage(data=base64.b64decode(b64), mime_type="image/png")
