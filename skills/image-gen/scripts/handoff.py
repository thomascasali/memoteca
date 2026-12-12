"""Costruisce il documento di handoff manuale (modalita' 'handoff', il default): un prompt
pronto da incollare nell'app ChatGPT o nell'app Gemini, senza nessuna chiamata API pagata.

Automatizzare chatgpt.com (browser headless, copia-incolla via script, ecc.) e' vietato: viola
i termini di servizio di OpenAI ed e' fragile ad ogni cambio di UI. Questo modulo prepara solo
il testo che una persona incolla a mano; vedi SKILL.md.
"""
from __future__ import annotations

ASPECT_WORDS = {
    "1:1": "quadrato (1:1)",
    "16:9": "orizzontale largo, panoramico (16:9)",
    "9:16": "verticale pieno, come una Instagram Story (9:16)",
    "4:3": "orizzontale classico (4:3)",
    "3:4": "verticale classico (3:4)",
    "3:2": "orizzontale foto standard (3:2)",
    "2:3": "verticale foto standard (2:3)",
    "4:5": "verticale leggero, come un post Instagram (4:5)",
    "5:4": "orizzontale leggero (5:4)",
    "21:9": "ultra panoramico, cinematografico (21:9)",
}

SIZE_WORDS = {
    "1K": "risoluzione media (circa 1 megapixel)",
    "2K": "alta risoluzione (circa 4 megapixel)",
    "4K": "risoluzione massima (circa 8 megapixel)",
}

# Use-case per cui vale la regola "niente testo reale nell'immagine, va in HTML/CSS"
# (store screenshot, social, e hero perche' in questo skill l'hero spesso finisce
# composto come banner con overlay testuale — vedi references/hero.md e una skill di banner).
TEXT_WARNING_USE_CASES = {"social", "store-bg", "hero"}


def aspect_in_words(aspect_ratio: str) -> str:
    return ASPECT_WORDS.get(aspect_ratio, aspect_ratio)


def size_in_words(size: str) -> str:
    return SIZE_WORDS.get(size, size)


def build_markdown(
    *,
    use_case: str,
    prompt: str,
    aspect_ratio: str,
    size: str,
    ref_paths: list[str],
    slug: str,
    date_str: str,
    import_script_hint: str,
) -> str:
    aspect_txt = aspect_in_words(aspect_ratio)
    size_txt = size_in_words(size)

    if ref_paths:
        refs_block = "\n".join(f"- `{p}`" for p in ref_paths)
        refs_intro = "Allega queste immagini di riferimento **prima** di incollare il prompt:"
    else:
        refs_block = "Nessun file di riferimento da allegare."
        refs_intro = ""

    gemini_prompt = (
        f"{prompt}\n\n"
        f"Formato: {aspect_txt}. Qualita': {size_txt}. "
        "Se l'app chiede uno stile, scegli quello piu' vicino a quanto descritto sopra "
        "(Gemini/Nano Banana rende bene le indicazioni di luce, materiali e composizione)."
    )
    chatgpt_prompt = (
        f"{prompt}\n\n"
        f"Formato: {aspect_txt}. Qualita': {size_txt}. "
        "Genera una sola immagine, senza variazioni multiple."
    )

    lines = [
        f"# Handoff manuale — {use_case} — {date_str}",
        "",
        "Genera questa immagine **gratis** nell'app ChatGPT o nell'app Gemini (copia-incolla "
        "manuale), invece di pagare la chiamata API. Nessuno script qui automatizza "
        "chatgpt.com o gemini.google.com: e' vietato dai loro termini di servizio ed e' "
        "comunque fragile ad ogni cambio di interfaccia. Vedi SKILL.md, sezione "
        "\"Flusso obbligatorio\".",
        "",
        "## Prompt per ChatGPT (app, strumento immagini)",
        "",
        "```",
        chatgpt_prompt,
        "```",
        "",
        "## Prompt per Gemini (app, o gemini.google.com)",
        "",
        "```",
        gemini_prompt,
        "```",
        "",
        "## Allegati",
        "",
    ]
    if refs_intro:
        lines.append(refs_intro)
        lines.append("")
    lines.append(refs_block)
    lines.append("")

    if use_case in TEXT_WARNING_USE_CASES:
        lines += [
            "## Attenzione: niente testo reale nell'immagine",
            "",
            f"Per un use-case '{use_case}' titolo, CTA o nome prodotto vanno aggiunti **dopo**, "
            "in un layer HTML/CSS separato (vedi una skill di banner e `references/`), non chiesti "
            "dentro il prompt: nessuna app di chat rende in modo affidabile testo italiano "
            "lungo, e ogni correzione costringerebbe a rigenerare da capo.",
            "",
        ]

    lines += [
        "## Dopo aver scaricato l'immagine",
        "",
        "```bash",
        import_script_hint,
        "```",
        "",
    ]
    return "\n".join(lines)
