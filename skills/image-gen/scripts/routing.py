"""Scelta del provider: esplicito, oppure 'auto' in base alla chiave disponibile."""
from __future__ import annotations

from keys import load_api_key
from providers import get_provider


def provider_api_key_vars(name: str) -> list[str]:
    return get_provider(name).api_key_env_vars()


def has_key(name: str, env_path=None) -> bool:
    return load_api_key(provider_api_key_vars(name), env_path=env_path) is not None


def choose_provider(config: dict, use_case: str, requested: str, env_path=None) -> tuple[str, str]:
    """Ritorna (provider_name, nota). nota e' '' se non c'e' stato un fallback."""
    if requested != "auto":
        return requested, ""

    order = config["routing"].get(use_case, ["gemini"])
    for name in order:
        if has_key(name, env_path=env_path):
            if name != order[0]:
                return name, f"chiave per '{order[0]}' assente, uso '{name}' (routing di riserva per {use_case})"
            return name, ""

    # nessuna chiave trovata: ritorna comunque il preferito, l'errore chiave
    # mancante verra' sollevato piu' avanti con un messaggio chiaro
    return order[0], ""
