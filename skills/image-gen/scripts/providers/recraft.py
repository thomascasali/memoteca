"""Provider Recraft (vettoriale + raster) via HTTP diretto (httpx).

ATTENZIONE - verifica parziale: base URL, path e autenticazione Bearer sono
confermati su fonti pubbliche (recraft.ai/docs, api-evangelist/recraft-ai),
ma il proxy di rete di questo ambiente blocca la pagina con lo schema esatto
del body/della risposta. Il codice qui sotto e' scritto in modo difensivo
(prova sia 'b64_json' che 'url' in risposta) e va ri-controllato alla prima
chiamata reale con una chiave valida. Vedi config/models.json -> recraft._verified
e references/editing.md.
"""
from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

from .base import GeneratedImage, Provider, ProviderError, SafetyBlockError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from keys import load_api_key  # noqa: E402

GENERATIONS_URL = "https://external.api.recraft.ai/v1/images/generations"
RETRYABLE_CODES = {429, 500, 502, 503, 504}
MAX_RETRIES = 3

# aspect_ratio (contratto CLI) -> WxH.
#
# NON VERIFICATO contro lo spec ufficiale (stessa limitazione di rete descritta in cima al
# file): questi sono i valori dell'enum "size" che il reviewer ricordava dalla documentazione
# Recraft (non un elenco a scelta libera come per Gemini/gpt-image-2 -- Recraft accetta solo
# una lista chiusa di formati). Ogni voce sotto e' uno di quei valori scelto per rapporto
# larghezza/altezza piu' vicino all'aspect ratio richiesto; dove non esiste un valore esatto
# (21:9) si usa il piu' vicino disponibile, non il rapporto richiesto. Da ricontrollare alla
# prima chiamata reale: se l'API rifiuta una taglia, l'elenco completo noto e' commentato sotto.
#
# Elenco completo noto (ricordato dal reviewer, non ancora verificato):
# 1024x1024, 1365x1024, 1024x1365, 1536x1024, 1024x1536, 1820x1024, 1024x1820,
# 1024x2048, 2048x1024, 1434x1024, 1024x1434, 1024x1280, 1280x1024, 1024x1707, 1707x1024
SIZE_MAP = {
    "1:1": "1024x1024",   # 1.000 - esatto
    "16:9": "1820x1024",  # 1.777 - esatto
    "9:16": "1024x1820",  # 0.563 - esatto
    "4:3": "1365x1024",   # 1.333 - esatto
    "3:4": "1024x1365",   # 0.750 - esatto
    "3:2": "1536x1024",   # 1.500 - esatto
    "2:3": "1024x1536",   # 0.667 - esatto
    "4:5": "1024x1280",   # 0.800 - esatto
    "5:4": "1280x1024",   # 1.250 - esatto
    "21:9": "2048x1024",  # 2.000 - approssimato, il piu' vicino a 2.333 nell'elenco noto
}


class RecraftProvider(Provider):
    name = "recraft"

    def api_key_env_vars(self) -> list[str]:
        return ["RECRAFT_API_TOKEN"]

    def _headers(self) -> dict:
        key = load_api_key(self.api_key_env_vars())
        if not key:
            raise ProviderError("missing_key")
        return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def resolve_model(
        self, candidate_ids: list[str], override: str | None = None, allow_network: bool = True
    ) -> tuple[str, str]:
        # Recraft non espone un endpoint di listing pubblico: il modello per
        # tier e' fisso in config/models.json (recraftv3 / recraft20b).
        if override:
            return override, "override"
        if not candidate_ids:
            raise ValueError("candidate_ids vuoto per recraft")
        return candidate_ids[0], "fixed"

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
        vector = bool(extra.get("vector"))
        style = extra.get("style") or ("vector_illustration" if vector else "realistic_image")
        wh = SIZE_MAP.get(aspect_ratio, "1024x1024")

        body = {
            "model": model,
            "prompt": prompt,
            "style": style,
            "n": n,
            "size": wh,
            "response_format": "url",
        }

        images: list[GeneratedImage] = []
        resp = self._post_with_retry(
            httpx,
            lambda: httpx.post(GENERATIONS_URL, headers=self._headers(), json=body, timeout=120),
        )
        body_json = resp.json()
        for entry in body_json.get("data", []):
            images.append(self._fetch_image(httpx, entry))
        if not images:
            raise ProviderError(f"Recraft non ha restituito immagini: {body_json}")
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
                    raise ProviderError(f"Errore di rete verso Recraft: {exc}") from exc
                time.sleep(2**attempt)
        raise ProviderError(f"Chiamata Recraft fallita dopo {MAX_RETRIES} tentativi: {last_error}")

    def _raise_for_response(self, resp):
        try:
            body = resp.json()
            msg = body.get("error", {}).get("message") or body.get("message") or resp.text
        except Exception:
            msg = resp.text
        if resp.status_code in (400, 403) and "content" in str(msg).lower():
            raise SafetyBlockError("content_policy", msg)
        raise ProviderError(f"Recraft ha risposto HTTP {resp.status_code}: {msg}")

    def _fetch_image(self, httpx_mod, entry: dict) -> GeneratedImage:
        content_type = entry.get("content_type") or entry.get("mime_type")
        if entry.get("b64_json"):
            data = base64.b64decode(entry["b64_json"])
        elif entry.get("url"):
            try:
                resp = httpx_mod.get(entry["url"], timeout=60)
                resp.raise_for_status()
            except httpx_mod.HTTPError as exc:
                raise ProviderError(f"Errore scaricando l'immagine da Recraft: {exc}") from exc
            data = resp.content
            content_type = content_type or resp.headers.get("content-type")
        else:
            raise ProviderError(f"Voce Recraft senza 'url' ne' 'b64_json': {entry}")

        is_svg = self._looks_like_svg(data, content_type)
        mime = "image/svg+xml" if is_svg else (content_type or "image/png")
        return GeneratedImage(data=data, mime_type=mime, is_vector=is_svg)

    @staticmethod
    def _looks_like_svg(data: bytes, content_type: str | None) -> bool:
        """Decide dal contenuto/Content-Type effettivo, mai dal parametro 'vector' richiesto:
        il provider potrebbe restituire raster anche quando e' stato chiesto vettoriale."""
        if content_type and "svg" in content_type.lower():
            return True
        head = data.lstrip()[:256].lower()
        return head.startswith(b"<?xml") or head.startswith(b"<svg")
