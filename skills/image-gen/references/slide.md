# Illustrazioni per slide/presentazioni

**Provider di default**: OpenAI o Gemini in tier `fast` — per una slide non serve la qualita' Pro,
e il volume di immagini in una presentazione (spesso 10-20) rende il costo per immagine il fattore
che conta di piu'.

## Prompt

- Uno stile coerente per tutta la presentazione: fissa un `--style` (es. `slide-illustration`)
  e riusalo su ogni slide, non cambiare stile a meta' deck.
  Se serve un'estetica diversa da quelle incluse, scrivi un template dedicato in `styles/` prima
  di generare, cosi' resta riutilizzabile.
- Per lo stesso motivo, tieni fissi tier/aspect tra le slide di un deck e cambia solo il soggetto.
- Testo breve (2-3 parole) dentro l'immagine e' accettabile qui, a differenza di hero/store:
  siamo in una bozza di lavoro, non in materiale pubblicato. Se la presentazione verra' esportata
  o pubblicata com'e', applica comunque la regola generale (testo fuori dall'immagine).

## Costo su volumi

Con 15 slide a tier fast (~$0.03-0.07/immagine) il costo del deck resta sotto il dollaro; il
guardrail del CLI (n>4 o totale >$1.00 senza `--yes`) e' pensato apposta per farti vedere il
totale prima di generare un deck intero in un colpo solo.
