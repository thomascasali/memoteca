"""Caricamento chiavi API: env var, poi ~/.claude/.env. Mai un .env dello skill/repo."""
from __future__ import annotations

import os
from pathlib import Path

CLAUDE_ENV_PATH = Path.home() / ".claude" / ".env"


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        # utf-8-sig: il Blocco note di Windows puo' salvare con BOM, che altrimenti
        # finirebbe attaccato al nome della prima chiave
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return values
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def load_api_key(env_var_names: list[str], env_path: Path | None = None) -> str | None:
    """Precedenza: variabili d'ambiente (nell'ordine dato), poi ~/.claude/.env.

    `env_path` e' iniettabile per i test; di default e' ~/.claude/.env e non
    viene MAI risolto dentro la cartella del repo/skill.
    """
    for name in env_var_names:
        value = os.environ.get(name)
        if value:
            return value.strip()

    path = env_path if env_path is not None else CLAUDE_ENV_PATH
    file_values = _parse_env_file(path)
    for name in env_var_names:
        if name in file_values and file_values[name]:
            return file_values[name]
    return None


def missing_key_message(provider: str, env_var_names: list[str]) -> str:
    names = " o ".join(env_var_names)
    return (
        f"Chiave API mancante per il provider '{provider}'.\n"
        f"Imposta {names} nell'ambiente, oppure aggiungi una riga "
        f"'{env_var_names[0]}=...' in {CLAUDE_ENV_PATH}.\n"
        "Ottieni una chiave da:\n"
        "  - Gemini: https://aistudio.google.com/apikey\n"
        "  - OpenAI: https://platform.openai.com/api-keys\n"
        "  - Recraft: https://www.recraft.ai/ (Profilo -> API)"
    )
