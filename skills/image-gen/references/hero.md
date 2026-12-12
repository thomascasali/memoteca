# Hero image (sito, landing, store background)

**Provider di default**: OpenAI (`--tier pro` = gpt-image-2 quality high) per fotorealismo e resa
dei materiali; Gemini Pro (Nano Banana Pro) e' l'alternativa quando serve composizione piu'
"illustrativa" o quando manca la chiave OpenAI.

## Testo: mai nell'immagine AI

Titolo, sottotitolo, CTA vanno **sempre** in un layer HTML/CSS sopra l'immagine generata (stessa
regola di una skill di banner). L'AI genera solo lo sfondo/l'illustrazione. Motivo pratico: nessun
modello di generazione immagini rende in modo affidabile testo italiano lungo, e ogni rigenerazione
per correggere un refuso costa di nuovo.

- Chiedi esplicitamente "no text, no letters, no words" nel prompt se il modello tende a inserire
  scritte non richieste (capita con soggetti che includono insegne, cartelli, libri aperti).
- Lascia margine compositivo dove sara' sovrapposto il testo (di solito terzo sinistro o
  inferiore): dillo nel prompt, es. "spazio vuoto nel terzo sinistro dell'immagine".

## Prompt

- Specifica sempre: soggetto, luce, mood, palette, inquadratura. Un prompt di una riga senza
  questi elementi produce risultati generici.
- Usa `--style photoreal-hero` per il fotorealistico, o scrivi un template dedicato in `styles/`
  se un progetto ha un'estetica ricorrente (vale la pena salvarla).
- `--aspect 16:9` per hero desktop, `--aspect 9:16` per hero mobile/store.

## Dopo la generazione

Ritaglio a dimensione esatta con `postprocess.py resize` prima di mettere l'immagine in produzione:
la generazione AI non garantisce mai il pixel esatto richiesto dal layout.
