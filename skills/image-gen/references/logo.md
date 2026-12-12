# Logo

**Provider di default**: Recraft (`--tier fast` = recraftv3, output vettoriale). Per un simbolo
davvero semplice (forma geometrica, monogramma, icona a una forma) valuta prima se Claude puo'
scrivere l'SVG a mano: zero costo, zero generazione, e resta modificabile riga per riga. Passa
alla generazione AI quando serve uno stile illustrativo o una composizione che un SVG scritto a
mano non renderebbe bene.

## Prompt

- Un solo soggetto, mai una scena. "Un falco stilizzato che vola" batte "un falco che sorvola
  un costa al tramonto".
- Dichiara sempre lo sfondo: "su sfondo bianco pieno" per iterare rapidamente, "su sfondo
  trasparente" solo se il provider lo supporta (OpenAI si', Gemini no).
- Vietato chiedere testo nel logo salvo un monogramma di 1-2 lettere: sia Recraft sia Gemini
  rendono male le scritte lunghe.
- Usa `--style minimal-logo` come punto di partenza, poi override diretto nel prompt se serve
  un'altra direzione stilistica.

## Output vettoriale vs raster

Recraft con `style: vector_illustration` restituisce un `.svg` vero (path, non un raster
tracciato dopo). E' la scelta giusta per un logo che finira' stampato o ridimensionato spesso.
Se il provider effettivo e' Gemini o OpenAI (fallback automatico senza chiave Recraft), l'output
e' raster: va vettorizzato a parte se serve un vero SVG, oppure tenuto solo come bozza.

## Dopo la generazione

- Verifica leggibilita' a 32px e a 512px prima di procedere.
- Se deve diventare icona app: vedi `references/icon.md` e `scripts/postprocess.py app-icon-set`.
- Non fidarti del bianco "puro": controlla che lo sfondo non abbia un'ombra residua ai bordi
  (capita con Gemini); in caso, `postprocess.py flatten` con `--background FFFFFF`.
