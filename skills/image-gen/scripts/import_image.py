#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""Importa un'immagine generata a mano (ChatGPT app, Gemini app, o qualunque altra fonte)
dentro le convenzioni di image-gen, dopo un handoff manuale (`generate.py`, modalita' di
default). Non sposta ne' cancella mai il file originale: lo legge e ne scrive una copia.

Uso:
    uv run import_image.py <file-scaricato> --use-case icon --name logo-palestra \\
        --source chatgpt --handoff assets/generated/icon/20260928-logo-palestra-handoff-v1.md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import naming  # noqa: E402

# Estensioni plausibili per un'immagine scaricata da un'app di chat; qualunque altra
# passa comunque (non e' compito di questo script validare il contenuto del file),
# ma vale un avviso perche' quasi certamente e' un errore di file scelto.
LIKELY_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "svg", "gif", "heic"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Importa un'immagine scaricata a mano in image-gen")
    parser.add_argument("file", type=Path, help="File scaricato dall'app ChatGPT/Gemini/altro")
    parser.add_argument(
        "--use-case",
        required=True,
        choices=["logo", "icon", "hero", "slide", "social", "store-bg", "generic"],
    )
    parser.add_argument("--name", help="Slug per il nome file (default: dal file scaricato)")
    parser.add_argument("--source", choices=["chatgpt", "gemini", "other"], default="other")
    parser.add_argument("--handoff", type=Path, help="Path del documento di handoff (.md) generato in precedenza")
    parser.add_argument("--out", type=Path, help="Cartella di output (default: <cwd>/assets/generated/<use-case>/)")
    return parser


def _read_handoff_metadata(handoff_path: Path | None) -> dict:
    if handoff_path is None:
        return {}
    sidecar_path = handoff_path.with_suffix(".json")
    try:
        return json.loads(sidecar_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.file.exists():
        print(f"Errore: file non trovato: {args.file}", file=sys.stderr)
        return 1
    if not args.file.is_file():
        print(f"Errore: non e' un file: {args.file}", file=sys.stderr)
        return 1

    ext = args.file.suffix.lstrip(".").lower() or "png"
    if ext not in LIKELY_IMAGE_EXTENSIONS:
        print(
            f"Attenzione: estensione '.{ext}' insolita per un'immagine, importo comunque.",
            file=sys.stderr,
        )

    handoff_meta = _read_handoff_metadata(args.handoff)
    slug = naming.slugify(args.name or handoff_meta.get("prompt") or args.file.stem)

    base_dir = args.out if args.out else naming.output_dir(Path.cwd(), args.use_case)
    base_dir.mkdir(parents=True, exist_ok=True)
    date_str = naming.today_str()

    # Legge il file originale (mai spostato ne' cancellato) e ne scrive una copia con la
    # naming convention dello skill; reserve_next_version e' atomica e non sovrascrive mai.
    data = args.file.read_bytes()
    out_path = naming.reserve_next_version(base_dir, date_str, slug, "manual", ext, data)

    naming.write_sidecar(
        out_path,
        {
            "mode": "manual-import",
            "use_case": args.use_case,
            "source": args.source,
            "prompt": handoff_meta.get("prompt"),
            "original_file": str(args.file.resolve()),
            "handoff": str(args.handoff.resolve()) if args.handoff else None,
            "timestamp": naming.timestamp(),
        },
    )

    print(out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
