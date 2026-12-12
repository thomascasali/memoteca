"""Cache locale (fuori dal repo) degli ID modello disponibili per provider.

Evita di richiamare l'endpoint di listing a ogni singola invocazione. TTL
breve perche' i provider aggiungono/ritirano modelli di continuo.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

TTL_SECONDS = 3600  # 1 ora


def cache_dir() -> Path:
    """Cartella cache per-utente, cross-platform (Windows/macOS/Linux)."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    else:
        base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "claude-image-gen"


def _cache_file(provider: str) -> Path:
    return cache_dir() / f"models_{provider}.json"


def read_cached_ids(provider: str) -> list[str] | None:
    path = _cache_file(provider)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if time.time() - data.get("fetched_at", 0) > TTL_SECONDS:
        return None
    ids = data.get("ids")
    return ids if isinstance(ids, list) else None


def write_cached_ids(provider: str, ids: list[str]) -> None:
    path = _cache_file(provider)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"fetched_at": time.time(), "ids": ids}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass  # la cache e' un'ottimizzazione, non deve mai far fallire il comando
