#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai>=1.0", "httpx>=0.27"]
# ///
"""CLI di generazione immagini per image-gen. Vedi SKILL.md per il contratto e il flusso
obbligatorio (preventivo -> mockup gratis -> handoff manuale di default -> API solo su ok
esplicito dell'utente).

Esempio (preventivo, gratis, il default):
    uv run generate.py "logo minimalista per un centro sportivo" --use-case logo

Esempio (chiamata a pagamento, solo su richiesta esplicita):
    uv run generate.py "logo minimalista per un centro sportivo" \\
        --use-case logo --mode final --tier pro --aspect 1:1 --size 2K
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import cost  # noqa: E402
import handoff  # noqa: E402
import naming  # noqa: E402
import planning  # noqa: E402
import quote  # noqa: E402
import routing  # noqa: E402
import style  # noqa: E402
from keys import load_api_key, missing_key_message  # noqa: E402
from providers import ProviderError, SafetyBlockError, get_provider  # noqa: E402

CONFIG_PATH = SCRIPT_DIR.parent / "config" / "models.json"
STYLES_DIR = SCRIPT_DIR.parent / "styles"
IMPORT_SCRIPT_PATH = SCRIPT_DIR / "import_image.py"

MODES = ["quote", "handoff", "draft", "final"]
PAID_MODES = {"draft", "final"}


def _positive_int(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' non e' un intero") from None
    if n < 1:
        raise argparse.ArgumentTypeError(f"--n deve essere >= 1 (ricevuto {n})")
    return n


def _fix_stdio_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            if getattr(stream, "encoding", "").lower() != "utf-8":
                stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Genera immagini (logo, icone, hero, slide, social, store...)")
    parser.add_argument("prompt", help="Descrizione dell'immagine da generare")
    parser.add_argument(
        "--use-case",
        required=True,
        choices=["logo", "icon", "hero", "slide", "social", "store-bg", "generic"],
    )
    parser.add_argument(
        "--mode",
        choices=MODES,
        default=None,
        help=(
            "quote/handoff: gratis, nessuna chiamata a pagamento. draft/final: chiamata API "
            "reale, richiede conferma esplicita. Default: handoff."
        ),
    )
    parser.add_argument("--provider", choices=["auto", "openai", "gemini", "recraft"], default="auto")
    parser.add_argument("--tier", choices=["fast", "pro", "lite"])
    parser.add_argument("--model", help="Sovrascrive la risoluzione automatica del modello")
    parser.add_argument("--aspect", dest="aspect_ratio")
    parser.add_argument("--size", choices=["1K", "2K", "4K"])
    parser.add_argument("--ref", action="append", default=[], help="Immagine di riferimento (ripetibile)")
    parser.add_argument("--style", help="Nome in styles/ o path a un file .md con {subject}")
    parser.add_argument("--n", type=_positive_int, default=1)
    parser.add_argument("--out", type=Path, help="Cartella di output (default: <cwd>/assets/generated/<use-case>/)")
    parser.add_argument("--name", help="Slug per il nome file (default: derivato dal prompt)")
    parser.add_argument("--transparent", action="store_true", help="Sfondo trasparente (solo OpenAI)")
    parser.add_argument("--dry-run", action="store_true", help="Alias di --mode quote")
    parser.add_argument("--yes", action="store_true", help="Conferma il costo stimato senza chiedere")
    return parser


def main(argv: list[str] | None = None) -> int:
    _fix_stdio_encoding()
    args = build_parser().parse_args(argv)
    config = load_config()

    # --dry-run vince sempre su --mode: e' l'alias storico di 'quote' e deve restare
    # utilizzabile senza dover ricordare il nome della modalita'.
    mode = "quote" if args.dry_run else (args.mode or "handoff")

    provider_name, routing_note = routing.choose_provider(config, args.use_case, args.provider)
    if routing_note:
        print(f"Nota: {routing_note}", file=sys.stderr)

    aspect, size, tier = planning.resolve_aspect_and_size(config, args.use_case, args)
    if provider_name == "gemini":
        aspect, warn = planning.adapt_aspect_for_gemini(config, aspect)
        if warn:
            print(f"Attenzione: {warn}", file=sys.stderr)
    size, size_warning = planning.cap_size_to_tier(config, provider_name, tier, size)
    if size_warning:
        print(f"Attenzione: {size_warning}", file=sys.stderr)

    final_prompt = style.apply_style(args.prompt, args.style, STYLES_DIR)

    print(f"Modalita': {mode} | Provider: {provider_name} | tier: {tier} | aspect: {aspect} | size: {size} | n: {args.n}")

    # ---- quote / handoff: gratis, mai rete, mai una chiamata a pagamento ----
    if mode in ("quote", "handoff"):
        d_row = quote.draft_row(config, provider_name, aspect, args.use_case)
        f_row = quote.final_row(config, provider_name, tier, aspect, size, args.use_case, args.n)
        print(quote.format_table(args.use_case, [d_row, f_row]))

        if mode == "quote":
            return 0

        return _write_handoff(config, args, provider_name, aspect, size, final_prompt)

    # ---- draft / final: chiamata API reale, a pagamento ----
    if mode == "draft":
        if tier != planning.CHEAPEST_TIER or size != planning.CHEAPEST_SIZE:
            print(
                f"Nota: modalita' draft, forzo l'opzione piu' economica "
                f"(tier='{planning.CHEAPEST_TIER}', size='{planning.CHEAPEST_SIZE}').",
                file=sys.stderr,
            )
        tier = planning.CHEAPEST_TIER
        size = planning.CHEAPEST_SIZE

    extra = planning.build_provider_extra(config, provider_name, tier, args.use_case, aspect, size)
    vector = bool(extra.get("vector"))

    provider = get_provider(provider_name)
    candidate_ids = planning.candidate_ids_for(config, provider_name, tier)
    model_id, model_source = provider.resolve_model(candidate_ids, override=args.model, allow_network=True)
    print(f"Modello risolto: {model_id} (fonte: {model_source})")

    if provider_name == "gemini":
        legacy_warning = planning.maybe_warn_legacy_gemini(config, model_id)
        if legacy_warning:
            print(f"Attenzione: {legacy_warning}", file=sys.stderr)

    unit_cost, model_known = cost.estimate_unit_cost_for_model(
        config, provider_name, tier, model_id, aspect, size, vector=vector
    )
    if not model_known:
        print(
            f"Attenzione: '{model_id}' non e' nel listino del tier '{tier}': "
            f"stima di costo prudente (prezzo piu' alto di {provider_name}).",
            file=sys.stderr,
        )
    total_cost = None if unit_cost is None else round(unit_cost * args.n, 4)
    if total_cost is not None:
        print(f"Costo stimato: ${total_cost:.2f} (${unit_cost:.4f} x {args.n})")
    else:
        print("Costo stimato: non disponibile per questa combinazione")

    blocked, reason = cost.exceeds_guardrail(config, args.n, total_cost)
    if blocked and not args.yes:
        print(f"Rifiuto di procedere: {reason}. Ripeti con --yes per confermare.", file=sys.stderr)
        return 2

    key_env_vars = provider.api_key_env_vars()
    if load_api_key(key_env_vars) is None:
        print(missing_key_message(provider_name, key_env_vars), file=sys.stderr)
        return 1

    if args.transparent and provider_name != "openai":
        print("Attenzione: --transparent e' supportato solo da OpenAI, ignorato.", file=sys.stderr)

    ref_paths = [Path(p) for p in args.ref]
    for p in ref_paths:
        if not p.exists():
            print(f"Errore: immagine di riferimento non trovata: {p}", file=sys.stderr)
            return 1
    if ref_paths and provider_name == "recraft":
        print("Attenzione: Recraft non supporta immagini di riferimento in questa versione, ignorate.", file=sys.stderr)
        ref_paths = []

    base_dir = args.out if args.out else naming.output_dir(Path.cwd(), args.use_case)
    base_dir.mkdir(parents=True, exist_ok=True)
    slug = naming.slugify(args.name or args.prompt)
    date_str = naming.today_str()
    tag = tier if mode == "final" else f"draft-{tier}"

    # Un'immagine per chiamata: e' gia' stata pagata nel momento in cui il provider la
    # restituisce, quindi va salvata subito. Se una chiamata successiva fallisce (rete,
    # safety block, ecc.) le immagini gia' generate non vanno perse: si riportano i path
    # gia' scritti prima di uscire con errore.
    output_paths: list[Path] = []
    for i in range(args.n):
        try:
            images = provider.generate(
                prompt=final_prompt,
                model=model_id,
                aspect_ratio=aspect,
                size=size,
                n=1,
                ref_images=ref_paths,
                transparent=args.transparent,
                extra=extra,
            )
        except SafetyBlockError as exc:
            _report_partial_failure(output_paths, i, args.n)
            print(f"Contenuto bloccato dal provider: {exc}", file=sys.stderr)
            return 3
        except ProviderError as exc:
            _report_partial_failure(output_paths, i, args.n)
            print(f"Errore del provider: {exc}", file=sys.stderr)
            return 1

        for image in images:
            ext = "svg" if image.is_vector else "png"
            out_path = naming.reserve_next_version(base_dir, date_str, slug, tag, ext, image.data)
            naming.write_sidecar(
                out_path,
                {
                    "mode": mode,
                    "prompt": final_prompt,
                    "use_case": args.use_case,
                    "provider": provider_name,
                    "model": model_id,
                    "model_source": model_source,
                    "tier": tier,
                    "aspect_ratio": aspect,
                    "size": size,
                    "style": args.style,
                    "refs": [str(p) for p in ref_paths],
                    "estimated_cost_usd": unit_cost,
                    "notes": image.notes,
                    "timestamp": naming.timestamp(),
                },
            )
            output_paths.append(out_path)
            print(out_path)

    return 0


def _write_handoff(config: dict, args, provider_name: str, aspect: str, size: str, final_prompt: str) -> int:
    base_dir = args.out if args.out else naming.output_dir(Path.cwd(), args.use_case)
    base_dir.mkdir(parents=True, exist_ok=True)
    slug = naming.slugify(args.name or args.prompt)
    date_str = naming.today_str()

    # Non e' un'immagine pagata: niente bisogno della riserva atomica di reserve_next_version,
    # basta il path libero successivo (next_version_path), scritto direttamente.
    doc_path = naming.next_version_path(base_dir, date_str, slug, "handoff", "md")

    # Una sola riga: la continuazione con "\\" funziona in bash ma non in PowerShell/cmd.
    # Path con "/" (as_posix): validi in bash, PowerShell e cmd anche su Windows.
    import_hint = (
        f'uv run "{IMPORT_SCRIPT_PATH.as_posix()}" "<file-scaricato>" '
        f'--use-case {args.use_case} --name "{slug}" --source chatgpt '
        f'--handoff "{doc_path.resolve().as_posix()}"'
    )

    markdown = handoff.build_markdown(
        use_case=args.use_case,
        prompt=final_prompt,
        aspect_ratio=aspect,
        size=size,
        ref_paths=list(args.ref),
        slug=slug,
        date_str=date_str,
        import_script_hint=import_hint,
    )
    doc_path.write_text(markdown, encoding="utf-8")
    naming.write_sidecar(
        doc_path,
        {
            "mode": "handoff",
            "prompt": final_prompt,
            "use_case": args.use_case,
            "provider_suggerito": provider_name,
            "aspect_ratio": aspect,
            "size": size,
            "refs": list(args.ref),
            "style": args.style,
            "timestamp": naming.timestamp(),
        },
    )
    print(f"\nHandoff scritto in: {doc_path}\n")
    print(markdown)
    return 0


def _report_partial_failure(saved_paths: list[Path], done: int, requested: int) -> None:
    if saved_paths:
        print(
            f"Generate e salvate {len(saved_paths)}/{requested} immagini prima dell'errore "
            f"(fallita la n.{done + 1}):",
            file=sys.stderr,
        )
        for p in saved_paths:
            print(p, file=sys.stderr)
    else:
        print(f"Nessuna immagine salvata (fallita la n.{done + 1} su {requested}).", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
