"""Espansione dei template di stile: {subject} -> prompt dell'utente."""
from __future__ import annotations

from pathlib import Path


def resolve_style_path(style: str, styles_dir: Path) -> Path:
    candidate = Path(style)
    if candidate.suffix == ".md" and candidate.exists():
        return candidate
    named = styles_dir / f"{style}.md"
    if named.exists():
        return named
    raise FileNotFoundError(
        f"Stile '{style}' non trovato ne' come file ne' in {styles_dir} "
        f"(disponibili: {', '.join(p.stem for p in sorted(styles_dir.glob('*.md')))})"
    )


def apply_style(prompt: str, style: str | None, styles_dir: Path) -> str:
    if not style:
        return prompt
    template = resolve_style_path(style, styles_dir).read_text(encoding="utf-8")
    if "{subject}" in template:
        return template.replace("{subject}", prompt)
    return f"{template.strip()}\n\nSoggetto: {prompt}"
