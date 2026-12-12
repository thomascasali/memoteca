"""Convenzioni di output: path, slug, versione progressiva, sidecar JSON."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str, max_words: int = 6) -> str:
    words = text.strip().lower().split()[:max_words]
    slug = SLUG_RE.sub("-", " ".join(words)).strip("-")
    return slug or "immagine"


def output_dir(base_dir: Path, use_case: str) -> Path:
    return base_dir / "assets" / "generated" / use_case


def next_version_path(directory: Path, date_str: str, slug: str, tier: str, ext: str) -> Path:
    """Trova il primo v<N> libero per <data>-<slug>-<tier>-v<N>.<ext>. Non sovrascrive mai."""
    n = 1
    while True:
        candidate = directory / f"{date_str}-{slug}-{tier}-v{n}.{ext}"
        # controlla anche il sidecar: un .svg e un .png con lo stesso v<N>
        # condividerebbero lo stesso .json e il secondo sovrascriverebbe il primo
        if not candidate.exists() and not candidate.with_suffix(".json").exists():
            return candidate
        n += 1


def reserve_next_version(directory: Path, date_str: str, slug: str, tier: str, ext: str, data: bytes) -> Path:
    """Come `next_version_path`, ma crea il file in modo atomico (race-safe).

    Tra il controllo "non esiste" e la scrittura, un'altra invocazione parallela
    potrebbe creare lo stesso path: `open(..., "xb")` fallisce con FileExistsError
    invece di sovrascrivere, e si riprova con il prossimo v<N>.
    """
    n = 1
    while True:
        candidate = directory / f"{date_str}-{slug}-{tier}-v{n}.{ext}"
        if candidate.exists() or candidate.with_suffix(".json").exists():
            n += 1
            continue
        try:
            with open(candidate, "xb") as f:
                f.write(data)
            return candidate
        except FileExistsError:
            n += 1


def write_sidecar(image_path: Path, metadata: dict) -> Path:
    sidecar_path = image_path.with_suffix(".json")
    sidecar_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return sidecar_path


def timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today_str() -> str:
    return datetime.now().strftime("%Y%m%d")
