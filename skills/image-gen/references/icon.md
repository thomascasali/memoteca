# Icona app (iOS/Android)

**Provider di default**: Recraft, `style: icon` (vettoriale). Per un'icona puramente geometrica
(una forma, un pittogramma a linee semplici) scrivi l'SVG a mano prima di generare: e' gratis,
istantaneo, e resta editabile. Genera con l'AI quando serve un'illustrazione o una texture che un
SVG scritto a mano non copre.

## Attenzione: `app-icon-set` vuole un raster, non un SVG

`postprocess.py` usa Pillow, che non sa leggere `.svg`. Il routing di default per `icon` va su
Recraft e produce vettoriale: per un'icona da passare a `app-icon-set` forza un provider raster
con `--provider openai` (o `--provider gemini`), oppure converti l'SVG in PNG con un altro
strumento prima del post-processing.

## Regola d'oro: niente alpha sull'icona App Store

L'icona 1024x1024 per App Store Connect **non puo' avere canale alpha**: Apple la rifiuta in
validazione. Il flusso corretto:

1. Genera a `--aspect 1:1 --size 2K` (o superiore) con margine attorno al soggetto, con un
   provider raster (`--provider openai`/`--provider gemini`, non Recraft).
2. `uv run scripts/postprocess.py app-icon-set SOURCE.png --out-dir assets/icons/`
   produce `ios-icon-1024.png` (RGB, flattened, sfondo bianco di default) e
   `android-adaptive-foreground-432.png` (RGBA, contenuto scalato nella safe zone del 66%
   centrale, come richiesto dalle linee guida Adaptive Icons — il canale alpha qui va tenuto,
   e' il layer che il sistema compone sopra lo sfondo scelto dall'utente).
3. Controlla a occhio il risultato 1024 su sfondo bianco: se il soggetto tocca i bordi, rigenera
   con piu' margine invece di scalare (scalare introduce banding sui contorni netti).

## Prompt

- Composizione centrata, margine di sicurezza attorno al soggetto (il crop automatico taglia).
- Evita dettagli sottili: a 60x60 (la dimensione piu' piccola su iOS) i tratti fini spariscono.
- Palette di 2-3 colori massimo, alto contrasto tra soggetto e sfondo.

## Riferimento tabella dimensioni (per app-icon-set manuale o export aggiuntivi)

| Piattaforma | Uso | Dimensione |
|---|---|---|
| iOS | App Store Connect | 1024x1024, RGB, no alpha |
| Android | Adaptive icon foreground | 432x432 canvas, contenuto nel 66% centrale, alpha si' |
| Android | Legacy icon (fallback) | 512x512, RGB o RGBA a seconda del target |
