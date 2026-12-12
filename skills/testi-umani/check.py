#!/usr/bin/env python3
"""Segnala le impronte tipiche della scrittura AI in un testo.

Uso:  python check.py file.md [altri.md ...]
Solo stdlib. Segnala con numero di riga; non corregge nulla.
Uscita 1 se trova qualcosa di grave (invisibili o lessico), 0 altrimenti.
"""
import re
import sys
import unicodedata

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- 1. caratteri invisibili o tipografia sospetta -------------------------
INVISIBILI = {
    "\u200b": "ZERO WIDTH SPACE",
    "\u200c": "ZERO WIDTH NON-JOINER",
    "\u200d": "ZERO WIDTH JOINER",
    "\ufeff": "BOM / ZERO WIDTH NO-BREAK SPACE",
    "\u00a0": "NO-BREAK SPACE",
    "\u202f": "NARROW NO-BREAK SPACE",
    "\u2009": "THIN SPACE",
    "\u2028": "LINE SEPARATOR",
    "\u00ad": "SOFT HYPHEN",
}
TIPOGRAFIA = {
    "—": "lineetta lunga (em dash)",
    "–": "lineetta media (en dash)",
}

# --- 2. lessico da chatbot -------------------------------------------------
LESSICO_EN = [
    "delve", "leverage", "robust", "seamless", "crucial", "pivotal", "testament",
    "landscape", "realm", "underscore", "boasts", "moreover", "furthermore",
    "notably", "it's worth noting", "worth noting", "in today's", "dive into",
    "unlock", "empower", "elevate", "game-changer", "game changer", "journey",
    "cutting-edge", "harness", "navigate the", "tapestry", "meticulous",
]
LESSICO_IT = [
    "fondamentale", "cruciale", "nel panorama", "approfondire", "sfruttare",
    "scopriamo insieme", "è importante notare", "in un mondo", "rivoluzionario",
    "all'avanguardia", "senza soluzione di continuità", "viaggio",
]

# --- 3. costruzioni formulaiche -------------------------------------------
FORMULE = [
    (r"\bis(?:n't| not)\s+(?:just\s+)?\w[\w\s]{0,30}?,?\s*it's\b", "costruzione \"non e' X, e' Y\""),
    (r"\bnon (?:è|e')\s+(?:solo\s+)?\w[\w\s]{0,30}?[,:]\s*(?:è|e')(?=\s|$)", "costruzione \"non e' X, e' Y\" (IT)"),
    (r"^\s*(?:The result|The problem|The catch|The truth|Il risultato|Il problema)\?\s*$", "frammento retorico"),
    (r"\bHere's the thing\b", "frammento retorico"),
    (r"\bBut here's\b", "frammento retorico"),
    (r"\bLet's dive\b", "apertura da chatbot"),
    (r"\bIn conclusion\b", "chiusura da tema scolastico"),
    (r"\bI hope this helps\b", "chiusura da assistente"),
    (r"\b(?:one honest note|some honesty about|to be honest|in all honesty|sar(?:o|ò) sincero)\b",
     "annuncio di sincerita': dichiararla la indebolisce"),
    (r"\bgenuinely\b", "annuncio di sincerita': dichiararla la indebolisce"),
    (r"^#{1,6}\s+[\U0001F300-\U0001FAFF☀-➿⬀-⯿]",
     "emoji nel titolo: marcatore da documento generato"),
]

# --- 4. avverbi e superlativi ---------------------------------------------
DIFENSIVI = ["real", "actual", "genuine", "vero", "concreto"]

AVVERBI = [
    "really", "simply", "incredibly", "extremely", "significantly", "literally",
    "obviously", "truly", "absolutely", "essentially", "basically",
    "davvero", "semplicemente", "incredibilmente", "estremamente",
    "significativamente", "letteralmente", "ovviamente", "assolutamente",
]


def analizza(path):
    with open(path, encoding="utf-8") as fh:
        righe = fh.readlines()

    grave = []
    lieve = []

    for n, riga in enumerate(righe, 1):
        testo = riga.rstrip("\n")
        basso = testo.lower()

        for ch, nome in INVISIBILI.items():
            if ch in testo:
                col = testo.index(ch) + 1
                grave.append((n, f"carattere invisibile {nome} (col {col})"))

        for ch, nome in TIPOGRAFIA.items():
            if ch in testo:
                # nelle liste di definizioni la lineetta e' convenzione legittima
                lista = bool(re.match(r"^\s*[-*+]\s", testo)) or testo.lstrip().startswith("#")
                nota = " [in lista/titolo: valuta, spesso e' legittima]" if lista else ""
                dest = lieve if lista else grave
                dest.append((n, f"{nome} x{testo.count(ch)}{nota}"))

        for parola in LESSICO_EN + LESSICO_IT:
            if re.search(r"\b" + re.escape(parola) + r"\b", basso):
                grave.append((n, f"lessico da chatbot: \"{parola}\""))

        for pattern, nome in FORMULE:
            if re.search(pattern, testo, re.IGNORECASE | re.MULTILINE):
                grave.append((n, nome))

        for avv in AVVERBI:
            if re.search(r"\b" + re.escape(avv) + r"\b", basso):
                lieve.append((n, f"avverbio tagliabile: \"{avv}\""))

        grassetti = len(re.findall(r"\*\*[^*]+\*\*", testo))
        if grassetti >= 3:
            lieve.append((n, f"{grassetti} grassetti sulla stessa riga"))

    testo_intero = "".join(righe)
    antitesi = len(re.findall(r"[a-z\"'\)]+;\s+(?:the|this|that|it|you|i|la|il|lo|le|l')\b",
                              testo_intero, re.IGNORECASE))
    if antitesi > 2:
        lieve.append((0, f"antitesi col punto e virgola x{antitesi}: oltre 2 per documento "
                         f"la figura diventa uno stampo e danneggia anche le frasi buone"))
    for parola in DIFENSIVI:
        n = len(re.findall(r"\b" + parola + r"\b", testo_intero, re.IGNORECASE))
        if n >= 4:
            lieve.append((0, f"aggettivo difensivo \"{parola}\" x{n}: se serve insistere, "
                             f"il lettore si chiede perche'"))

    # ritmo: tre frasi consecutive di lunghezza simile
    prosa = " ".join(r.strip() for r in righe
                     if r.strip() and not r.lstrip().startswith(("#", "-", "*", ">", "|", "`")))
    frasi = [f.strip() for f in re.split(r"(?<=[.!?])\s+", prosa) if len(f.strip()) > 20]
    for i in range(len(frasi) - 2):
        lung = [len(f) for f in frasi[i:i + 3]]
        if max(lung) - min(lung) <= 12:
            lieve.append((0, f"ritmo metronomico: 3 frasi da ~{lung[0]} caratteri "
                             f"(\"{frasi[i][:40]}...\")"))
            break

    return grave, lieve


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    problemi = 0
    for path in sys.argv[1:]:
        try:
            grave, lieve = analizza(path)
        except OSError as e:
            print(f"!! {path}: {e}")
            problemi += 1
            continue

        print(f"\n=== {path}")
        if not grave and not lieve:
            print("  pulito")
            continue
        for n, msg in grave:
            print(f"  [DA CORREGGERE] riga {n}: {msg}")
        for n, msg in lieve:
            pos = f"riga {n}" if n else "testo"
            print(f"  [valuta]        {pos}: {msg}")
        problemi += len(grave)

    print(f"\n{problemi} rilievi da correggere.")
    return 1 if problemi else 0


if __name__ == "__main__":
    sys.exit(main())
