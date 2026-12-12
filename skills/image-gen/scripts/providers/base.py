"""Interfaccia comune ai provider di generazione immagini.

Ogni provider concreto (gemini.py, openai.py, recraft.py) implementa
`Provider`. `generate.py` parla solo con questa interfaccia: aggiungere un
nuovo provider vuol dire un nuovo file qui dentro, non toccare l'orchestratore.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


class ProviderError(Exception):
    """Errore recuperabile del provider (rete, HTTP, chiave mancante)."""


class SafetyBlockError(ProviderError):
    """Il provider ha rifiutato la generazione per motivi di sicurezza/contenuto."""

    def __init__(self, finish_reason: str, detail: str = ""):
        self.finish_reason = finish_reason
        self.detail = detail
        super().__init__(f"Contenuto bloccato dal provider (finish_reason={finish_reason}). {detail}".strip())


@dataclass
class GeneratedImage:
    """Un'immagine generata, prima di essere scritta su disco."""

    data: bytes
    mime_type: str = "image/png"
    is_vector: bool = False  # True se `data` e' SVG testuale (Recraft)
    notes: list[str] = field(default_factory=list)  # avvisi da riportare nel sidecar (es. size approssimata)


@dataclass
class Provider:
    """Contratto minimo. Le sottoclassi sovrascrivono i metodi, non i campi."""

    name: str = "base"

    def api_key_env_vars(self) -> list[str]:
        """Nomi delle env var in cui puo' stare la chiave, in ordine di priorita'."""
        raise NotImplementedError

    def resolve_model(
        self, candidate_ids: list[str], override: str | None = None, allow_network: bool = True
    ) -> tuple[str, str]:
        """Ritorna (model_id, source) dove source e' 'override'|'listing'|'cache'|'fallback'|'fixed'."""
        raise NotImplementedError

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
        raise NotImplementedError


__all__ = ["Provider", "GeneratedImage", "ProviderError", "SafetyBlockError", "field"]
