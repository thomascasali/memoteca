---
description: "Ingest di una sessione di lavoro nella LLM Wiki"
argument-hint: "[progetto o sessione]"
---

# /kb-ingest — Ingest sessione nella LLM Wiki

Esegui un ingest nella LLM Wiki per il progetto o argomento specificato: $ARGUMENTS

> **Percorsi**: se `LLM_WIKI_PATH` (la wiki) e `KB_PATH` (la KB) sono impostate, usale. Altrimenti usa i percorsi indicati dall'utente o nelle istruzioni già caricate; se non ci sono, chiedili (con `/memoteca:kb-init` la proposta è `~/llm-wiki` e `~/memoteca-kb`). Nei comandi di terminale metti il percorso reale al posto della variabile. Non impostare tu variabili o file di configurazione.
> La KB serve solo per il caso `handoff`.
> **PowerShell**: le variabili si scrivono `$env:LLM_WIKI_PATH` e `$env:KB_PATH`. Metti sempre i percorsi tra virgolette, possono contenere spazi.

## Steps

1. **Leggi schema** `$LLM_WIKI_PATH/schema.md` per le convenzioni

2. **Raccogli sorgenti** in base all'argomento. Se il comando gira nella stessa sessione in cui si è lavorato, usa anche la conversazione corrente come fonte: cosa si è deciso, cosa si è risolto, cosa resta aperto. Non basta il `git log`. Niente secret nel raw, nemmeno se compaiono nella conversazione.
   - Se è un progetto (es. `nome-progetto`):
     - `git -C <path-progetto> log --oneline -10`
     - Leggi `CURRENT_STATUS.md` se esiste
     - Leggi `CLAUDE.md` header per stato corrente
   - Se è `decision [titolo]`: usa le note fornite dall'utente (più la conversazione, se pertinente). Via rapida quando non ci sono commit: `/kb-ingest decision "<titolo>"`
   - Se è `lesson [descrizione]`: usa la descrizione del bug/problema risolto (più la conversazione, se pertinente). Via rapida quando non ci sono commit: `/kb-ingest lesson "<descrizione>"`
   - Se è `handoff`: segui il caso "handoff" qui sotto, che sostituisce i passi 3-8

3. **Salva raw** in `$LLM_WIKI_PATH/raw/` con nome `YYYY-MM-DD-[slug].md`:
   - Formato: metadata header (fonte, data raccolta) + contenuto grezzo
   - NON modificare mai i file in `raw/` dopo la creazione

4. **Aggiorna wiki page** `$LLM_WIKI_PATH/wiki/projects/[progetto].md`:
   - Crea se non esiste, aggiorna se esiste
   - Struttura: Quick Reference → Stato Corrente → Lezioni Apprese → Open Questions → Link KB
   - Mantieni la storia: non cancellare sezioni passate, aggiungi sotto
   - ⚠️ **Sintassi link obbligatoria per Obsidian** (se usi Obsidian come vault):
     - Link interni wiki: `[[nome-pagina]]` o `[[nome-pagina|Testo]]`
     - Link esterni (KB stabile, GitHub, docs): markdown standard `[testo](url)`
   - **Frontmatter obbligatorio** all'inizio del file:
     ```
     **Aggiornato**: YYYY-MM-DD
     **Stack**: [tecnologie principali]
     **Tags**: #progetto #[stack-tag]
     ```

5. **Se emergono pattern nuovi**: crea/aggiorna `$LLM_WIKI_PATH/wiki/concepts/[concetto].md`
   - Usa `[[wikilink]]` per linkare i progetti che usano quel concetto
   - Aggiungi il concetto all'indice in `wiki/index.md`

6. **Aggiorna** `$LLM_WIKI_PATH/wiki/index.md`:
   - Aggiorna la riga del progetto nella tabella con data odierna e sommario

7. **Appendi a** `$LLM_WIKI_PATH/wiki/log.md`:
   ```
   | YYYY-MM-DD | INGEST | [target] | [1 riga: cosa è cambiato] |
   ```

8. **Commit** (opzionale se richiesto):
   Solo i file che hai scritto, nominati uno per uno (percorsi relativi alla wiki):
   ```bash
   git -C "$LLM_WIKI_PATH" add -- <file>...
   git -C "$LLM_WIKI_PATH" commit -m "wiki(ingest): [target] - YYYY-MM-DD" -- <file>...
   ```

## Caso handoff

`/kb-ingest handoff` consolida le note lasciate da una sessione che non poteva scrivere in KB e wiki (cloud, usa-e-getta, o un altro strumento come Codex CLI). Si lancia dal repo del progetto, in una sessione locale con KB e wiki scrivibili.

Qui la sorgente sono le note, non la conversazione: la sessione che le ha scritte non è questa.

1. Leggi ogni file `docs/kb-handoff/*.md` del progetto corrente. Se non ce ne sono, dillo e fermati.
2. Per ogni nota segui la sua sezione "Dove va" (o "Where it goes") e integra "Cosa è stato imparato" (o "What was learned") nella pagina di destinazione, con la struttura e lo stile già in uso in quel file. Non duplicare ciò che c'è già.
3. Se la nota contiene un secret (token, password, chiave), fermati e segnalalo: non copiarlo.
4. Commit mirato dei file toccati in KB e wiki, mai `add -A`. Un commit per repo:
   ```bash
   git -C "$LLM_WIKI_PATH" add -- <file>...
   git -C "$LLM_WIKI_PATH" commit -m "wiki(handoff): [progetto]" -- <file>...
   git -C "$KB_PATH" add -- <file>...
   git -C "$KB_PATH" commit -m "kb(handoff): [progetto]" -- <file>...
   ```
5. Aggiorna `$LLM_WIKI_PATH/wiki/log.md` con almeno una riga `| YYYY-MM-DD | INGEST | handoff [progetto] | [cosa è cambiato] |` e, se è nata una pagina nuova, anche `wiki/index.md`. Includi questi file nel commit del punto 4.
6. Solo dopo il commit, mostra l'elenco delle note che cancelleresti e, per ciascuna, se git la traccia (`git ls-files --error-unmatch -- <file>`). Avvisa che una nota non tracciata, una volta cancellata, non si recupera. Chiedi conferma e aspetta il sì. Poi rimuovile una per una per nome esatto, mai con un glob: se la nota è tracciata usa `git rm -- <file>` e poi `git commit -m "docs(handoff): note consolidate" -- <file>` nel repo del progetto, così il resto che è in stage resta fuori; se non è tracciata (le note di Codex di norma non sono committate) cancella il file. Questo comando non fa push: se serve, proponilo e aspetta il sì dell'utente.

## Nota

Non duplicare info già nella **KB stabile**. La wiki cattura lo stato *dinamico*
(sessione corrente, open issues, decisioni recenti). La KB cattura pattern *stabili*.

L'esame di promozione da wiki → KB stabile è definito in `/kb-promote`.
