#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10"]
# ///
"""Post-processing immagini: resize/crop esatto, flatten alpha, export app icon set, conversione formato.

Uso:
    uv run postprocess.py resize IN.png OUT.png --width 1024 --height 1024
    uv run postprocess.py flatten IN.png OUT.png [--background FFFFFF]
    uv run postprocess.py convert IN.png OUT.webp
    uv run postprocess.py app-icon-set SOURCE.png --out-dir assets/icons/
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

ANDROID_ADAPTIVE_CANVAS = 432
ANDROID_SAFE_ZONE_RATIO = 0.66  # il contenuto va dentro il 66% centrale
IOS_ICON_SIZE = 1024


def flatten_alpha(img: Image.Image, background: tuple[int, int, int] = (255, 255, 255)) -> Image.Image:
    """Appiattisce la trasparenza su uno sfondo pieno. Richiesto per l'icona 1024 App Store."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        flat = Image.new("RGB", rgba.size, background)
        flat.paste(rgba, mask=rgba.split()[-1])
        return flat
    return img.convert("RGB")


def resize_cover(img: Image.Image, width: int, height: int) -> Image.Image:
    """Ridimensiona e ritaglia al centro per riempire esattamente width x height."""
    src_ratio = img.width / img.height
    dst_ratio = width / height
    if src_ratio > dst_ratio:
        new_height = height
        new_width = round(height * src_ratio)
    else:
        new_width = width
        new_height = round(width / src_ratio)
    resized = img.resize((new_width, new_height), Image.LANCZOS)
    left = (new_width - width) // 2
    top = (new_height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def export_app_icon_set(source_path: Path, out_dir: Path) -> dict[str, Path]:
    """Produce l'icona iOS 1024 (flattened, no alpha) e il foreground adattivo Android 432px.

    Il foreground Android mantiene l'alpha (e' pensato per essere composto su
    uno sfondo separato dal sistema): il contenuto viene scalato dentro la
    safe zone del 66% centrale, come richiesto dalle linee guida Adaptive Icons.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Image.open(source_path)

    ios_square = resize_cover(src.convert("RGBA"), IOS_ICON_SIZE, IOS_ICON_SIZE)
    ios_flat = flatten_alpha(ios_square, background=(255, 255, 255))
    ios_path = out_dir / "ios-icon-1024.png"
    ios_flat.save(ios_path, format="PNG")

    safe_size = round(ANDROID_ADAPTIVE_CANVAS * ANDROID_SAFE_ZONE_RATIO)
    content = src.convert("RGBA")
    content.thumbnail((safe_size, safe_size), Image.LANCZOS)
    canvas = Image.new("RGBA", (ANDROID_ADAPTIVE_CANVAS, ANDROID_ADAPTIVE_CANVAS), (0, 0, 0, 0))
    offset = (
        (ANDROID_ADAPTIVE_CANVAS - content.width) // 2,
        (ANDROID_ADAPTIVE_CANVAS - content.height) // 2,
    )
    canvas.paste(content, offset, content)
    android_path = out_dir / "android-adaptive-foreground-432.png"
    canvas.save(android_path, format="PNG")

    return {"ios_1024": ios_path, "android_adaptive_432": android_path}


def convert_format(source_path: Path, dest_path: Path) -> Path:
    img = Image.open(source_path)
    fmt = dest_path.suffix.lstrip(".").upper()
    if fmt == "JPG":
        fmt = "JPEG"
    if fmt == "JPEG" and img.mode in ("RGBA", "LA", "P"):
        img = flatten_alpha(img)
    img.save(dest_path, format=fmt)
    return dest_path


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Post-processing immagini per image-gen")
    sub = parser.add_subparsers(dest="command", required=True)

    p_resize = sub.add_parser("resize", help="Ridimensiona e ritaglia a dimensioni esatte")
    p_resize.add_argument("input", type=Path)
    p_resize.add_argument("output", type=Path)
    p_resize.add_argument("--width", type=int, required=True)
    p_resize.add_argument("--height", type=int, required=True)

    p_flatten = sub.add_parser("flatten", help="Appiattisce l'alpha su sfondo pieno")
    p_flatten.add_argument("input", type=Path)
    p_flatten.add_argument("output", type=Path)
    p_flatten.add_argument("--background", default="FFFFFF")

    p_convert = sub.add_parser("convert", help="Converte formato in base all'estensione di output")
    p_convert.add_argument("input", type=Path)
    p_convert.add_argument("output", type=Path)

    p_icons = sub.add_parser("app-icon-set", help="Esporta icona iOS 1024 + foreground adattivo Android 432")
    p_icons.add_argument("source", type=Path)
    p_icons.add_argument("--out-dir", type=Path, required=True)

    args = parser.parse_args(argv)

    if args.command == "resize":
        img = Image.open(args.input)
        resize_cover(img, args.width, args.height).save(args.output)
        print(args.output)
    elif args.command == "flatten":
        img = Image.open(args.input)
        flatten_alpha(img, _hex_to_rgb(args.background)).save(args.output)
        print(args.output)
    elif args.command == "convert":
        convert_format(args.input, args.output)
        print(args.output)
    elif args.command == "app-icon-set":
        paths = export_app_icon_set(args.source, args.out_dir)
        for label, path in paths.items():
            print(f"{label}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
