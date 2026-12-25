---
description: "Crea le cartelle della tua wiki e della tua KB (con git) e mostra il testo facoltativo da incollare nelle impostazioni e nel CLAUDE.md globale"
---

# /kb-init — Prepara wiki e KB

Crea la tua LLM Wiki e la tua KB stabile e le rende repository git locali, così che `/kb-ingest`, `/kb-query`, `/kb-promote` e `/kb-lint` abbiano dove lavorare. Poi mostra due testi facoltativi, che l'utente può incollare da sé nelle proprie impostazioni e nel proprio `CLAUDE.md` globale.

> **Regola**: prima di creare le due cartelle mostra i percorsi e aspetta una conferma. Questo comando scrive soltanto dentro quelle due cartelle. **Non scrivere e non modificare** `settings.json`, `settings.local.json`, `CLAUDE.md`, il profilo della shell o le variabili d'ambiente (niente `setx`, niente `export`), né con Edit o Write né da terminale. Vale anche se sarebbe comodo: quei file li modifica l'utente. Non cancellare e non sovrascrivere mai niente.
> **PowerShell**: le variabili si scrivono `$env:LLM_WIKI_PATH` e `$env:KB_PATH`. Metti sempre i percorsi tra virgolette, possono contenere spazi.

## Steps

1. **Percorsi.** Proponi di default la wiki in `~/llm-wiki` e la KB in `~/memoteca-kb` (su Windows `C:\Users\<nome>\llm-wiki` e `C:\Users\<nome>\memoteca-kb`; risolvi la home reale). Chiedi se l'utente vuole altri percorsi. Mostra i due percorsi scelti e aspetta una conferma prima di creare qualsiasi cosa. Usa percorsi assoluti da qui in avanti.

2. **Cartelle già esistenti.** Per ciascuna delle due:
   - non esiste, o è vuota: la creerai;
   - esiste ed è già una wiki valida (ha `schema.md` e `wiki/index.md`) o una KB valida (ha `patterns/`): non toccarla, passa ai passi successivi;
   - esiste, non è vuota e non è valida: non scrivere niente, dillo e fermati su quella cartella, chiedi un altro percorso.

3. **Trova il modello della wiki** (`llm-wiki-template/`), in quest'ordine, e usa il primo che esiste:
   1. `${CLAUDE_PLUGIN_ROOT}/llm-wiki-template`, solo se la variabile è stata espansa in un percorso reale (se vedi il testo letterale `${CLAUDE_PLUGIN_ROOT}`, non è espansa: salta);
   2. `llm-wiki-template/` nella cartella corrente (hai lanciato il comando da un clone di Memoteca);
   3. una ricerca nella cache del plugin installato, in `$CLAUDE_CONFIG_DIR/plugins/` se la variabile è impostata, altrimenti `~/.claude/plugins/` (su Windows `%USERPROFILE%\.claude\plugins`): `cache/**/llm-wiki-template` o `marketplaces/**/llm-wiki-template`. Se ci sono più versioni, usa quella della versione più alta (confronto numerico dei segmenti, `0.10.0` sopra `0.9.1`).
   Se non lo trovi, dillo e chiedi all'utente il percorso di un clone di Memoteca.

4. **Crea la wiki**: copia tutto il contenuto del modello nella cartella della wiki. Poi crea le cartelle vuote che i comandi usano, se mancano: `raw/sessions/`, `wiki/projects/`, `wiki/concepts/`, `wiki/decisions/`, `wiki/lessons/`, ciascuna con un file vuoto `.gitkeep` (git non traccia le cartelle vuote). Crea anche, nella cartella della wiki, un file `.gitignore` con la riga `output/` (i file esportati da `/kb-output` non si committano). Vale solo per una wiki appena creata: una wiki già valida non si tocca.

5. **Crea la KB**, vuota, con lo scheletro che i comandi usano davvero. Non clonare Memoteca.
   - `patterns/patterns.md` (titolo `# Pattern` e una riga di descrizione: `/kb-promote` ci aggiunge sezioni)
   - `patterns/field-notes-it.md` (titolo `# Note di campo` e una riga di descrizione)
   - `project-memories/` (un file `.gitkeep`)
   - `knowledge-base/` (un file `.gitkeep`: guide operative promosse)
   - `README.md` di una riga: `# KB stabile: pattern e guide promossi dalla wiki con /kb-promote.`

6. **Git.** In ciascuna cartella appena creata: `git init <cartella>`, poi verifica l'identità con `git -C <cartella> config user.name` e `git -C <cartella> config user.email`. Su un PC con git appena installato sono vuoti e `git commit` fallisce con "Author identity unknown": in quel caso chiedi nome ed email all'utente e impostali SOLO in quella cartella (`git -C <cartella> config user.name "<nome>"` e `user.email`). Poi `git -C "<cartella>" add -A` e il primo commit con `git -C "<cartella>" commit -m "<messaggio>"` (`wiki(init): wiki iniziale` e `kb(init): KB iniziale`). Non aggiungere remote e non fare push: questo comando lascia wiki e KB in locale. Se `git` manca, fermati e dillo.

7. **Testo facoltativo per le impostazioni.** Non scrivere il file: mostra il blocco qui sotto, con i percorsi assoluti scelti al posto di quelli di esempio (a barre normali anche su Windows, per esempio `C:/Users/<nome>/llm-wiki`).

   ```json
   {
     "env": {
       "LLM_WIKI_PATH": "<percorso assoluto della wiki>",
       "KB_PATH": "<percorso assoluto della KB>"
     },
     "permissions": {
       "additionalDirectories": [
         "<percorso assoluto della wiki>",
         "<percorso assoluto della KB>"
       ]
     }
   }
   ```

   Di' all'utente:
   - il file è il `settings.json` utente: `$CLAUDE_CONFIG_DIR/settings.json` se la variabile `CLAUDE_CONFIG_DIR` è impostata, altrimenti `~/.claude/settings.json` (su Windows `%USERPROFILE%\.claude\settings.json`);
   - è facoltativo, e lo incolla lui. Se il file ha già contenuto, le chiavi vanno unite a `env` e `permissions` esistenti, senza cancellare il resto;
   - `env` dà ai comandi `kb-*` i due percorsi. `additionalDirectories` permette a Claude Code di leggere e scrivere wiki e KB da qualunque progetto;
   - senza, i comandi `kb-*` funzionano lo stesso: chiedono il percorso, e Claude Code può chiedere il permesso per accedere alle cartelle.

8. **Testo facoltativo per il `CLAUDE.md` globale.** Senza queste regole Claude non ha istruzioni per pianificare e delegare ai subagent `memoteca:*`. Non scrivere il file: mostra il testo.
   - **Trova il modello** `templates/orchestrazione-globale.md` in quest'ordine, e usa il primo che esiste: `${CLAUDE_PLUGIN_ROOT}/templates/` (solo se espansa in un percorso reale); `templates/` nella cartella corrente (clone di Memoteca); poi la cache del plugin, in `$CLAUDE_CONFIG_DIR/plugins/` se la variabile è impostata, altrimenti `~/.claude/plugins/`: `cache/**/templates/orchestrazione-globale.md` e `marketplaces/**/templates/orchestrazione-globale.md`. Se la cache ha più versioni, usa quella della versione più alta (confronto numerico dei segmenti, `0.10.0` sopra `0.9.1`). Se non lo trovi, dillo e salta il passo: non inventare il testo.
   - **Prepara il testo**: sostituisci `<KB_DIR>` con il percorso assoluto della KB e `<WIKI_DIR>` con quello della wiki.
   - **Mostralo** per intero in un blocco di codice e di' che va in fondo a `$CLAUDE_CONFIG_DIR/CLAUDE.md` se `CLAUDE_CONFIG_DIR` è impostata, altrimenti `~/.claude/CLAUDE.md` (su Windows `%USERPROFILE%\.claude\CLAUDE.md`). È facoltativo, e lo incolla l'utente; vale dalla sessione successiva.
   - Avvisa: se il file contiene già `<!-- memoteca:orchestrazione:inizio -->`, non va incollato una seconda volta (si sostituisce il blocco vecchio). Se ha già regole di orchestrazione scritte a mano, vanno confrontate per evitare istruzioni in conflitto.

9. **Riepilogo** (poche righe):
   - percorsi creati o già validi;
   - impostazioni e `CLAUDE.md` non sono stati toccati: i due testi sopra sono facoltativi;
   - **wiki e KB create da questo comando sono solo in locale**: nessun remote e nessun backup, e questa edizione non ha uno scanner dei segreti;
   - informazioni sull'edizione completa del progetto, che dichiara gli stessi comandi, agenti e skill di questa: https://github.com/thomascasali/memoteca;
   - per i commit successivi vale la procedura della skill `allineamento-github-wiki-kb` (solo i file toccati, diff in stage letto prima del commit);
   - prossimo passo: a fine di una sessione di lavoro lancia `/kb-ingest <progetto>` (con il plugin `/memoteca:kb-ingest <progetto>`).

## Idempotenza

Rilanciarlo è sicuro: le cartelle già valide non vengono toccate, e fuori dalle due cartelle il comando non scrive niente.
