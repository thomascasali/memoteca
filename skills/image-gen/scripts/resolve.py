"""Risoluzione del model ID a runtime, condivisa da tutti i provider.

Logica: --model vince sempre. Altrimenti si prova (con cache) la lista dei
modelli disponibili sull'account e si prende il primo candidate_id presente,
nell'ordine dato (il piu' nuovo per primo). Se il listing fallisce o non è
raggiungibile (dry-run senza rete), si usa il primo candidate_id della lista.
"""
from __future__ import annotations

from typing import Callable

import model_cache


def _strip_prefix(model_name: str) -> str:
    # L'API Gemini restituisce nomi tipo "models/gemini-3-pro-image".
    return model_name.split("/")[-1]


def resolve_model(
    *,
    provider_name: str,
    candidate_ids: list[str],
    override: str | None,
    list_ids_fn: Callable[[], list[str]] | None,
    allow_network: bool = True,
    use_cache: bool = True,
) -> tuple[str, str]:
    """Ritorna (model_id, source). source in {'override','listing','cache','fallback'}."""
    if override:
        return override, "override"

    if not candidate_ids:
        raise ValueError(f"Nessun candidate_id configurato per il provider {provider_name!r}")

    available: list[str] | None = None

    if use_cache:
        available = model_cache.read_cached_ids(provider_name)
        source_if_hit = "cache"
    else:
        source_if_hit = "listing"

    if available is None and allow_network and list_ids_fn is not None:
        try:
            available = [_strip_prefix(m) for m in list_ids_fn()]
            source_if_hit = "listing"
            if use_cache and available:
                model_cache.write_cached_ids(provider_name, available)
        except Exception:
            available = None

    if available:
        for candidate in candidate_ids:
            if candidate in available:
                return candidate, source_if_hit

    return candidate_ids[0], "fallback"
