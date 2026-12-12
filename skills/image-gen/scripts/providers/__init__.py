"""Provider registry per image-gen.

Ogni provider (gemini, in futuro openai/openrouter) espone la stessa
interfaccia definita in `base.Provider`. `get_provider(name)` la risolve.
"""
from __future__ import annotations

from .base import GeneratedImage, Provider, ProviderError, SafetyBlockError


_KNOWN = ("gemini", "openai", "recraft")


def get_provider(name: str) -> Provider:
    if name == "gemini":
        from .gemini import GeminiProvider

        return GeminiProvider()
    if name == "openai":
        from .openai import OpenAIProvider

        return OpenAIProvider()
    if name == "recraft":
        from .recraft import RecraftProvider

        return RecraftProvider()
    raise ProviderError(f"Provider sconosciuto: {name!r} (supportati: {', '.join(_KNOWN)})")


__all__ = ["Provider", "GeneratedImage", "ProviderError", "SafetyBlockError", "get_provider"]
