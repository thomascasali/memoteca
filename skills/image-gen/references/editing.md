# Editing e immagini di riferimento (`--ref`)

## Cosa supporta ogni provider

| Provider | Riferimenti | Meccanismo |
|---|---|---|
| Gemini | fino a 14 immagini | stesso endpoint della generazione: le immagini vanno come parti `inline_data` prima del testo, non c'e' un endpoint edit separato |
| OpenAI | fino a 16 immagini | endpoint dedicato `/v1/images/edits` (multipart), diverso da `/v1/images/generations` |
| Recraft | non supportato in questa versione | passare `--ref` con `--provider recraft` stampa un avviso e le immagini vengono ignorate |

Lo script sceglie da solo l'endpoint giusto in base al provider risolto: con `--ref` su OpenAI
passa automaticamente a `/v1/images/edits`, con `--ref` su Gemini costruisce la richiesta con le
immagini incluse nel payload.

## Quando usare `--ref`

- Coerenza di brand: passa il logo o la palette come riferimento quando generi varianti (social,
  slide) che devono restare riconoscibili come dello stesso progetto.
- Variazione di uno stile approvato: passa l'immagine gia' approvata come riferimento e chiedi
  solo cosa cambia nel prompt ("stessa composizione, ma con luce serale").
- Ricostruzione/pulizia: passa uno screenshot o una foto di bassa qualita' come riferimento per
  ottenere una versione pulita nello stesso stile (piu' affidabile di descriverla da zero).

## Limiti pratici

- Ogni immagine di riferimento pesa sul costo di input (specialmente Gemini, dove l'input immagine
  ha un prezzo per token): non passare 10 riferimenti se ne bastano 2-3 rilevanti.
- Il fallback automatico di `--provider auto` puo' cambiare provider tra un'invocazione e l'altra
  se le chiavi disponibili cambiano: se il flusso dipende da `--ref` (es. serve OpenAI per l'editing
  vero), fissa esplicitamente `--provider openai` invece di lasciare `auto`.
