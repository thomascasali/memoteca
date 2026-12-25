---
description: "Promuovi un concetto dalla wiki alla KB stabile, dopo l'esame di promozione"
argument-hint: "[concetto]"
---

# /kb-promote — Promuovi un concetto dalla Wiki alla KB stabile

Promuovi il concetto specificato da `llm-wiki/wiki/concepts/` alla **KB stabile** (questo repo o un fork): $ARGUMENTS

> **Percorsi**: se `LLM_WIKI_PATH` (la wiki) e `KB_PATH` (la KB) sono impostate, usale. Altrimenti usa i percorsi indicati dall'utente o nelle istruzioni già caricate; se non ci sono, chiedili (con `/memoteca:kb-init` la proposta è `~/llm-wiki` e `~/memoteca-kb`). Nei comandi di terminale metti il percorso reale al posto della variabile. Non impostare tu variabili o file di configurazione.
> **PowerShell**: le variabili si scrivono `$env:LLM_WIKI_PATH` e `$env:KB_PATH`. Metti sempre i percorsi tra virgolette, possono contenere spazi.

## Esame di promozione (verifica prima di procedere)

Deve valere ALMENO UNA di queste:

- [ ] È usato da almeno 2 progetti
- [ ] È un gotcha già pagato, che costerebbe almeno un'ora a chi lo reincontra
- [ ] Lo dichiari standard (per esempio il flusso di login che vuoi in ogni app)

E sempre:

- [ ] Verificato in produzione o su device reale (non solo teorico)
- [ ] Non già presente in `$KB_PATH/patterns/patterns.md` o `$KB_PATH/patterns/field-notes-it.md`

## Steps

1. Leggi `$LLM_WIKI_PATH/wiki/concepts/[concetto].md`
2. Fai l'esame di promozione sopra — se non è superato, avvisa l'utente e fermati
3. Identifica destinazione in `$KB_PATH/`:
   - Pattern riusabile cross-progetto → `patterns/patterns.md` (aggiungi sezione)
   - Convenzione personale (deploy, naming, provider) → `patterns/field-notes-it.md`
   - Pattern specifico per stack → se la KB ha una cartella `agents/`, aggiorna l'agente rilevante; altrimenti una sezione in `patterns/patterns.md` con lo stack nel titolo
   - Guida operativa → `knowledge-base/[NOME].md`
4. Aggiungi il pattern con formato coerente agli altri (stesso stile delle sezioni già presenti nel file di destinazione)
5. Aggiorna `wiki/concepts/[concetto].md` con nota:
   ```
   > **Promosso** a `KB/[destinazione]` il YYYY-MM-DD
   ```
6. Appendi a `wiki/log.md`:
   ```
   | YYYY-MM-DD | PROMOTE | [concetto] | Promosso a KB/[destinazione] |
   ```
7. Commit su entrambi i repo, con i soli file toccati (`<destinazione>` è il file scelto al passo 3, relativo alla KB):
   ```bash
   git -C "$LLM_WIKI_PATH" add -- "wiki/concepts/[concetto].md" wiki/log.md
   git -C "$LLM_WIKI_PATH" commit -m "wiki(promote): [concetto]" -- "wiki/concepts/[concetto].md" wiki/log.md
   git -C "$KB_PATH" add -- "<destinazione>"
   git -C "$KB_PATH" commit -m "kb(promote): [concetto] (from llm-wiki)" -- "<destinazione>"
   ```

## Filosofia

La promozione è un **rito di stabilizzazione**: una conoscenza nasce sporca nelle sessioni, viene sintetizzata nella wiki, e solo dopo l'esame di promozione "guadagna" il posto nella KB stabile.

Questo evita il rumore: la KB resta piccola, focalizzata, autorevole. La wiki resta viva, sperimentale, mutevole.
