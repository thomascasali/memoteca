# Mockup gratuito (`scripts/mockup.py`)

Un mockup non e' un'anteprima dell'immagine finale: e' un layout — blocchi di colore, forme
segnaposto, etichette di testo tipo "foto: spiaggia al tramonto" — che serve a far approvare
all'utente la **composizione** (dove va cosa, che proporzioni ha, dove finisce il testo) prima di
spendere un centesimo in generazione AI. Costo: zero. Claude scrive l'SVG o l'HTML a mano, poi
`mockup.py` lo renderizza in PNG alla dimensione esatta di `--aspect`/`--size`.

## Regola pratica

Disegna il file sorgente **gia'** alla dimensione target in pixel (quella che `mockup.py
--aspect X --size Y` calcolera'): un `<svg width="1360" height="768" viewBox="0 0 1360 768">`
per un hero 16:9/1K, non un quadrato generico ridimensionato dopo. Lo script non deforma o
adatta il contenuto: scatta lo screenshot del viewport alla dimensione richiesta, punto.

## Template SVG minimo

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="768" viewBox="0 0 1360 768">
  <rect width="1360" height="768" fill="#0f172a"/>
  <!-- blocco "immagine" -->
  <rect x="0" y="0" width="1360" height="500" fill="#334155"/>
  <text x="680" y="260" font-family="sans-serif" font-size="28" fill="#94a3b8"
        text-anchor="middle">foto: costa al tramonto</text>
  <!-- blocco "testo overlay" (in produzione va in HTML/CSS, qui solo segnaposto) -->
  <rect x="60" y="560" width="600" height="60" fill="#38bdf8"/>
  <text x="80" y="600" font-family="sans-serif" font-size="24" fill="#0f172a">Titolo qui</text>
</svg>
```

## Per use-case

- **Hero**: un blocco grande per la foto/illustrazione (60-70% dell'altezza), una fascia per il
  testo overlay con l'esatta larghezza massima disponibile prima che tocchi i bordi (vedi
  `references/hero.md` per il margine consigliato).
- **Slide**: un riquadro per l'illustrazione, uno spazio vuoto laterale o inferiore per il testo
  della slide vera — etichetta il riquadro con cosa ci va, non lasciarlo bianco senza spiegazione.
- **Social**: la safe zone centrale (il 70-80% del canvas, i bordi vengono spesso tagliati dalle
  UI delle app) va marcata con un rettangolo tratteggiato o un colore diverso.
- **Store screenshot**: disegna il mockup del device (rettangolo con angoli arrotondati) e dentro
  un placeholder per lo screenshot reale dell'app, piu' la fascia della didascalia sopra o sotto.
- **Icona/Logo**: un singolo riquadro quadrato con il soggetto centrato e un margine di sicurezza
  visibile (linea tratteggiata al 10% dal bordo) — serve a verificare che il soggetto non tocchi
  i bordi prima ancora di generare.

## Comando

```bash
uv run "${CLAUDE_SKILL_DIR}/scripts/mockup.py" layout.svg \
  --use-case hero --aspect 16:9 --size 2K --name hero-costa
```

Output: `assets/generated/<use-case>/<data>-<slug>-mockup-vN.png` + sidecar. Le richieste di rete
sono bloccate di default (solo `file:`/`data:`): niente Google Fonts o immagini remote, usa font
di sistema o risorse locali; `--allow-network` le riabilita se servono davvero. Se Playwright o il
suo Chromium non sono disponibili, lo script lo dice chiaramente (comando di installazione
incluso) ed esce senza scrivere nulla — il file sorgente resta comunque apribile in qualunque
browser, anche senza passare da `mockup.py`.

## Quando saltare il mockup

Per un'icona geometrica semplicissima (un cerchio, una freccia, un monogramma) il mockup e la
generazione AI sono entrambi superflui: Claude scrive l'SVG finale direttamente, vedi
`references/icon.md` e `SKILL.md`.
