# Immagini social

**Provider di default**: OpenAI tier fast (`gpt-image-2`, quality medium). Gemini fast e' l'
alternativa se manca la chiave OpenAI: per un post rapido la differenza di qualita' pesa meno che
per un logo o un hero.

## Testo: fuori dall'immagine

Come per banner e hero, headline/CTA/watermark vanno in HTML/CSS (vedi una skill di banner), non
generati dall'AI. L'unica eccezione accettabile e' un elemento grafico che *sembra* testo ma non
lo e' davvero (es. un finto scontrino, un finto post-it) dove l'illeggibilita' non e' un problema
perche' e' decorativo, non informativo.

## Aspect ratio per piattaforma

| Piattaforma | Formato | `--aspect` |
|---|---|---|
| Instagram/LinkedIn post | quadrato | `1:1` |
| Instagram/Facebook Stories | verticale pieno | `9:16` |
| Instagram feed verticale | verticale | `4:5` |
| Twitter/X post | orizzontale | `16:9` |

## Prompt

- Chiedi composizione con "spazio vuoto" dove sara' sovrapposto il testo, indicando il lato.
- Per una campagna con piu' varianti, genera con `--n` superiore a 1 solo dopo aver approvato il
  soggetto con `--n 1`: evita di pagare N varianti di un'idea sbagliata.
