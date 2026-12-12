#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright>=1.40"]
# ///
"""Renderizza un mockup gratuito (SVG o HTML scritto da Claude) in PNG, alla dimensione
esatta in pixel di --aspect/--size. Nessuna chiamata API: serve per far approvare all'utente
la composizione prima di spendere qualunque cosa. Vedi references/mockup.md e SKILL.md.

Uso:
    uv run mockup.py layout.svg --use-case hero --aspect 16:9 --size 2K --name hero-costa
    uv run mockup.py layout.html --use-case slide --aspect 16:9 --size 1K

Se Playwright non trova Chromium, installalo NELL'AMBIENTE DI QUESTO SCRIPT (non con
`uv run --with playwright ...`, che su Windows spesso fallisce o installa una revisione
diversa da quella attesa qui):
    uv run mockup.py --install-browser
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import naming  # noqa: E402

CONFIG_PATH = SCRIPT_DIR.parent / "config" / "models.json"

# Fallback se l'aspect/size non e' nella tabella (che copre gia' tutte le combinazioni usate
# dallo skill): un mockup non ha vincoli di provider, quindi una dimensione ragionevole basta.
FALLBACK_WH = {"1K": (1024, 1024), "2K": (2048, 2048), "4K": (3072, 3072)}

# Su Windows 'uv run --with playwright playwright install chromium' spesso fallisce
# ("program not found") e, anche riscritto come 'python -m playwright', scarica la build di
# Chromium di UN'ALTRA versione di playwright rispetto a quella con cui gira davvero questo
# script (verificato: script su playwright 1.63 -> serve chromium_headless_shell-1243, mentre
# '--with playwright' installava la build 1234 e il mockup non partiva). --install-browser
# invoca 'sys.executable -m playwright install chromium', cioe' l'installer DENTRO l'ambiente
# di questo stesso script, cosi' la revisione scaricata e' sempre quella giusta.
PLAYWRIGHT_INSTALL_HINT = f'uv run "{SCRIPT_DIR / "mockup.py"}" --install-browser'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Renderizza un mockup HTML/SVG in PNG a dimensione esatta")
    parser.add_argument("source", type=Path, nargs="?", help="File .svg o .html scritto da Claude")
    parser.add_argument(
        "--install-browser",
        action="store_true",
        help="Installa Chromium per playwright nell'ambiente di questo script ed esce (nessun rendering)",
    )
    parser.add_argument(
        "--use-case",
        choices=["logo", "icon", "hero", "slide", "social", "store-bg", "generic"],
    )
    parser.add_argument("--aspect", dest="aspect_ratio", default="1:1")
    parser.add_argument("--size", choices=["1K", "2K", "4K"], default="1K")
    parser.add_argument("--name", help="Slug per il nome file (default: dal nome del file sorgente)")
    parser.add_argument("--out", type=Path, help="Cartella di output (default: <cwd>/assets/generated/<use-case>/)")
    parser.add_argument(
        "--allow-network",
        action="store_true",
        help="Permette richieste remote (es. Google Fonts). Default: bloccate, solo file locali/data:",
    )
    return parser


def resolve_pixel_size(aspect_ratio: str, size: str) -> tuple[int, int]:
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        wh = config["openai"]["size_map"][aspect_ratio][size]
        w, h = (int(x) for x in wh.split("x"))
        return w, h
    except (OSError, ValueError, KeyError):
        return FALLBACK_WH.get(size, (1024, 1024))


def _find_fallback_chromium() -> Path | None:
    """Cerca un eseguibile Chromium sotto PLAYWRIGHT_BROWSERS_PATH quando la revisione che
    la libreria pip si aspetta non e' installata (capita quando l'immagine del container ha
    un Chromium pre-installato piu' vecchio della versione di playwright in uso)."""
    import os

    browsers_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if not browsers_path:
        return None
    base = Path(browsers_path)
    if not base.is_dir():
        return None

    symlink = base / "chromium"
    if symlink.exists():
        return symlink

    candidates = sorted(base.glob("chromium-*/**/chrome"), reverse=True)
    candidates += sorted(base.glob("chromium-*/**/chrome.exe"), reverse=True)
    return candidates[0] if candidates else None


LOCAL_URL_PREFIXES = ("file:", "data:", "blob:", "about:")


def _block_remote(route) -> None:
    if route.request.url.startswith(LOCAL_URL_PREFIXES):
        route.continue_()
    else:
        route.abort()


def render(
    source: Path, width: int, height: int, out_path: Path, allow_network: bool = False
) -> tuple[bool, str]:
    """Ritorna (successo, messaggio). Non solleva mai: un fallimento di Playwright/Chromium
    e' un esito atteso in molti ambienti, non un crash dello script."""
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, (
            "Playwright non e' installato in questo ambiente Python.\n"
            f"Installa il browser con: {PLAYWRIGHT_INSTALL_HINT}\n"
            f"Il file sorgente resta leggibile in qualunque browser: {source}"
        )

    tmp_html: Path | None = None
    target = source
    if source.suffix.lower() == ".svg":
        tmp_html = Path(tempfile.gettempdir()) / f"image-gen-mockup-{source.stem}-{id(source)}.html"
        tmp_html.write_text(
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>html,body{{margin:0;padding:0}}img{{display:block;width:{width}px;"
            f"height:{height}px}}</style></head><body>"
            f"<img src='{source.resolve().as_uri()}'></body></html>",
            encoding="utf-8",
        )
        target = tmp_html

    def _launch(p, executable_path=None):
        kwargs = {"executable_path": executable_path} if executable_path else {}
        return p.chromium.launch(**kwargs)

    try:
        with sync_playwright() as p:
            try:
                browser = _launch(p)
            except PlaywrightError:
                fallback = _find_fallback_chromium()
                if not fallback:
                    raise
                browser = _launch(p, executable_path=str(fallback))
            try:
                page = browser.new_page(viewport={"width": width, "height": height})
                if not allow_network:
                    # un mockup e' locale: niente font/script/immagini remoti (privacy, determinismo)
                    page.route("**/*", _block_remote)
                # as_uri(): file:///C:/... corretto anche su Windows ("file://C:\\..." non lo e')
                page.goto(target.resolve().as_uri())
                page.screenshot(path=str(out_path))
            finally:
                browser.close()
        return True, ""
    except Exception as exc:  # qualunque errore di Playwright/Chromium, mai un crash qui
        return False, (
            f"Impossibile renderizzare con Chromium: {exc}\n"
            f"Se manca il browser: {PLAYWRIGHT_INSTALL_HINT}\n"
            f"Il file sorgente resta leggibile in qualunque browser: {source}"
        )
    finally:
        if tmp_html is not None:
            tmp_html.unlink(missing_ok=True)


def install_browser() -> int:
    """Installa Chromium per playwright nell'ambiente di QUESTO script (sys.executable), non in
    un ambiente 'uv run --with playwright' separato: garantisce che la revisione scaricata
    corrisponda alla versione di playwright con cui gira mockup.py. Ritorna il returncode del
    sottoprocesso."""
    print(f"Installo Chromium per playwright nell'ambiente di {sys.executable} ...")
    result = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"])
    return result.returncode


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.install_browser:
        return install_browser()

    if args.source is None:
        parser.error("il file sorgente (.svg/.html) e' obbligatorio senza --install-browser")
    if not args.use_case:
        parser.error("--use-case e' obbligatorio senza --install-browser")

    if not args.source.exists():
        print(f"Errore: file non trovato: {args.source}", file=sys.stderr)
        return 1
    if args.source.suffix.lower() not in (".svg", ".html", ".htm"):
        print(f"Errore: '{args.source.suffix}' non e' .svg/.html", file=sys.stderr)
        return 1

    width, height = resolve_pixel_size(args.aspect_ratio, args.size)

    base_dir = args.out if args.out else naming.output_dir(Path.cwd(), args.use_case)
    base_dir.mkdir(parents=True, exist_ok=True)
    slug = naming.slugify(args.name or args.source.stem)
    date_str = naming.today_str()

    out_path = naming.next_version_path(base_dir, date_str, slug, "mockup", "png")
    ok, message = render(args.source, width, height, out_path, allow_network=args.allow_network)

    if not ok:
        print(message, file=sys.stderr)
        return 2

    naming.write_sidecar(
        out_path,
        {
            "mode": "mockup",
            "use_case": args.use_case,
            "source_file": str(args.source.resolve()),
            "aspect_ratio": args.aspect_ratio,
            "size": args.size,
            "width": width,
            "height": height,
            "timestamp": naming.timestamp(),
        },
    )
    print(out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
