---
description: "Interroga la LLM Wiki e rispondi citando le pagine"
argument-hint: "[domanda]"
---

# /kb-query — Interroga la LLM Wiki

Rispondi alla domanda usando la LLM Wiki come fonte primaria: $ARGUMENTS

> **Percorsi**: se `LLM_WIKI_PATH` (la wiki) è impostata, usala. Altrimenti usa il percorso indicato dall'utente o nelle istruzioni già caricate; se non c'è, chiedilo (con `/memoteca:kb-init` la proposta è `~/llm-wiki`). Nei comandi di terminale metti il percorso reale al posto della variabile. Non impostare tu variabili o file di configurazione.
> **PowerShell**: le variabili si scrivono `$env:LLM_WIKI_PATH` e `$env:KB_PATH`. Metti sempre i percorsi tra virgolette, possono contenere spazi.

## Steps

1. Leggi `$LLM_WIKI_PATH/wiki/index.md` per orientarti
2. Identifica le pagine rilevanti per la domanda
3. Leggi le pagine pertinenti (progetti, concetti, decisioni, lezioni)
4. Se la risposta non è nella wiki → segnalalo esplicitamente e suggerisci `/kb-ingest`
5. Rispondi citando le pagine usate: `[fonte: wiki/projects/X.md]`

## Comportamento

- **Prima la wiki** — non andare a leggere i progetti direttamente se la wiki ha già la risposta
- **Cita le fonti** — ogni affermazione ha il link alla pagina wiki
- **Segnala gap** — se manca info, di' quale `/kb-ingest` eseguire (se Memoteca è installato come plugin il comando è `/memoteca:kb-ingest`, lo stesso vale per gli altri comandi `kb-*`)
- **Non inventare** — se non è nella wiki, dì "non so, esegui `/kb-ingest [progetto]`"

## Esempio

Utente: `/kb-query quali progetti usano PostgreSQL?`
→ Leggi `index.md` → trova progetti rilevanti → leggi loro pagine → rispondi con citazioni.
