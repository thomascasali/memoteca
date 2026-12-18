---
description: "Prepara la tua wiki e la tua KB (cartelle, git, variabili d'ambiente) e aggiunge le regole di orchestrazione al CLAUDE.md globale"
argument-hint: "[codex]"
---

# /kb-init — Prepara wiki e KB

Crea la tua LLM Wiki e la tua KB stabile, le rende repository git e imposta `LLM_WIKI_PATH` e `KB_PATH`, aggiunge al tuo `CLAUDE.md` globale il blocco con le regole di orchestrazione, così che `/kb-ingest`, `/kb-query`, `/kb-promote` e `/kb-lint` funzionino. Argomento: $ARGUMENTS

Con l'argomento `codex` esegui anche il passo 9 senza chiederlo; senza argomento chiedilo alla fine.

> **Regola**: prima di ogni scrittura fuori dalle due cartelle nuove (settings e `CLAUDE.md` di Claude Code, `~/.codex`, `~/.agents`) mostra cosa stai per scrivere e aspetta una conferma esplicita. Non cancellare e non sovrascrivere mai niente.

## Steps

1. **Percorsi.** Proponi di default la wiki in `~/llm-wiki` e la KB in `~/memoteca-kb` (su Windows `C:\Users\<nome>\llm-wiki` e `C:\Users\<nome>\memoteca-kb`; risolvi la home reale). Chiedi se l'utente vuole altri percorsi. Usa percorsi assoluti da qui in avanti.

2. **Cartelle già esistenti.** Per ciascuna delle due:
   - non esiste, o è vuota: la creerai;
   - esiste ed è già una wiki valida (ha `schema.md` e `wiki/index.md`) o una KB valida (ha `patterns/`): non toccarla, passa ai passi successivi;
   - esiste, non è vuota e non è valida: non scrivere niente, dillo e fermati su quella cartella, chiedi un altro percorso.

3. **Trova il modello della wiki** (`llm-wiki-template/`), in quest'ordine, e usa il primo che esiste:
   1. `${CLAUDE_PLUGIN_ROOT}/llm-wiki-template`, solo se la variabile è stata espansa in un percorso reale (se vedi il testo letterale `${CLAUDE_PLUGIN_ROOT}`, non è espansa: salta);
   2. `llm-wiki-template/` nella cartella corrente (hai lanciato il comando da un clone di Memoteca);
   3. una ricerca in `~/.claude/plugins/` di una cartella `llm-wiki-template` (la cache del plugin installato: `~/.claude/plugins/cache/**/llm-wiki-template` o `~/.claude/plugins/marketplaces/**/llm-wiki-template`; su Windows `%USERPROFILE%\.claude\plugins`).
   Se non lo trovi, dillo e chiedi all'utente il percorso di un clone di Memoteca.

4. **Crea la wiki**: copia tutto il contenuto del modello (compresi i file nascosti come `.gitkeep`) nella cartella della wiki.

5. **Crea la KB**, vuota, con lo scheletro che i comandi usano davvero. Non clonare Memoteca.
   - `patterns/patterns.md` (titolo `# Pattern` e una riga di descrizione: `/kb-promote` ci aggiunge sezioni)
   - `patterns/field-notes-it.md` (titolo `# Note di campo` e una riga di descrizione)
   - `project-memories/` (un file `.gitkeep`)
   - `knowledge-base/` (un file `.gitkeep`: guide operative promosse)
   - `README.md` di una riga: `# KB stabile: pattern e guide promossi dalla wiki con /kb-promote.`

6. **Git.** In ciascuna cartella appena creata: `git init`, poi verifica l'identità con `git -C <cartella> config user.name` e `git -C <cartella> config user.email`. Su un PC con git appena installato sono vuoti e `git commit` fallisce con "Author identity unknown": in quel caso chiedi nome ed email all'utente e impostali SOLO in quella cartella (`git -C <cartella> config user.name "<nome>"` e `user.email`), mai con `--global` senza chiederlo. Poi `git add -A` e il primo commit (`wiki: init` e `kb: init`). Un remote è facoltativo e privato: aggiungilo (`git remote add origin <url>`) solo se l'utente lo chiede e te lo dà; non fare push se non lo chiede. Se `git` manca, fermati e dillo.

7. **Variabili d'ambiente.** Imposta `LLM_WIKI_PATH` e `KB_PATH` nella chiave `env` del file dei settings utente: `$CLAUDE_CONFIG_DIR/settings.json` se la variabile `CLAUDE_CONFIG_DIR` è impostata, altrimenti `~/.claude/settings.json` (su Windows `%USERPROFILE%\.claude\settings.json`):
   - leggi il file se esiste; se non è JSON valido, fermati e non scrivere;
   - la modifica la fai con lo strumento Edit o Write di Claude Code sul file JSON, non con script PowerShell o bash. Claude Code chiederà all'utente il permesso di modificare le proprie impostazioni: è normale, avvisalo prima. Non creare file di backup che l'utente non ha chiesto;
   - fai il merge: aggiungi o aggiorna solo queste due chiavi dentro `env`, lascia intatto tutto il resto;
   - nello stesso merge aggiungi i percorsi assoluti della wiki e della KB all'array `permissions.additionalDirectories` (lo crei se manca), senza duplicati e senza perdere le voci esistenti: così i comandi `kb-*` leggono e scrivono wiki e KB da qualunque progetto senza chiedere ogni volta. La documentazione descrive la chiave ma non la forma dei percorsi: usa percorsi assoluti, e su Windows a barre normali (`C:/Users/<nome>/llm-wiki`) se hai dubbi sull'escape delle barre inverse nel JSON;
   - se `LLM_WIKI_PATH` o `KB_PATH` esistono già con un valore diverso da quello scelto, segnalalo esplicitamente (valore attuale e nuovo) e chiedi prima di cambiarlo; se l'utente non vuole, lascia il valore com'è;
   - **mostra il diff** (prima e dopo), con `env` e `permissions.additionalDirectories`, e chiedi conferma prima di scrivere;
   - dopo la scrittura spiega che le variabili valgono dalla prossima sessione di Claude Code: riavvia per essere sicuro. La documentazione dice che i valori nuovi di `env` si applicano anche alla sessione in corso, ma non dice se li vedono i comandi di shell lanciati da qui: non darlo per certo;
   - alternativa per chi non vuole toccare i settings: Windows `setx LLM_WIKI_PATH "<percorso>"` e `setx KB_PATH "<percorso>"` (poi un nuovo terminale e riavvio di Claude Code); macOS e Linux `export` nel profilo della shell.

8. **Orchestrazione nel `CLAUDE.md` globale.** Senza queste regole Claude non sa che deve pianificare e delegare ai subagent `memoteca:*`. Il file è `$CLAUDE_CONFIG_DIR/CLAUDE.md` se `CLAUDE_CONFIG_DIR` è impostata, altrimenti `~/.claude/CLAUDE.md` (su Windows `%USERPROFILE%\.claude\CLAUDE.md`).
   - **Trova il modello** `templates/orchestrazione-globale.md` in quest'ordine, e usa il primo che esiste: `${CLAUDE_PLUGIN_ROOT}/templates/` (solo se espansa in un percorso reale); `templates/` nella cartella corrente (clone di Memoteca); poi la cache del plugin, in `$CLAUDE_CONFIG_DIR/plugins/` se la variabile è impostata, altrimenti `~/.claude/plugins/`: `cache/**/templates/orchestrazione-globale.md` e `marketplaces/**/templates/orchestrazione-globale.md`. Se la cache ha più versioni, usa quella della versione più alta (confronto numerico dei segmenti, `0.10.0` sopra `0.9.1`). Se non lo trovi, dillo e salta il passo: non inventare il testo.
   - **Idempotenza**: se il file esiste e contiene già `<!-- memoteca:orchestrazione:inizio -->`, non aggiungere niente e dillo. Non aggiornare il blocco di nascosto: se l'utente lo vuole rifare, deve toglierlo lui.
   - **Regole scritte a mano**: se il file esiste e parla già di orchestrazione (lead, subagent, delega, gate del reviewer), mostra le righe trovate, segnala il rischio di istruzioni doppie o in conflitto e chiedi se aggiungere comunque il blocco.
   - **Prepara il testo**: leggi il modello e sostituisci `<KB_DIR>` con il percorso assoluto della KB e `<WIKI_DIR>` con quello della wiki (quelli scelti nei passi 1 e 2).
   - **Mostra il testo** che aggiungerai e dove, e chiedi conferma esplicita prima di scrivere.
   - **Scrivi**: aggiungi il blocco in fondo al file, preceduto da una riga vuota, con lo strumento Edit o Write di Claude Code. Se il file manca, crealo solo con il blocco. Non sostituire, non riordinare e non cancellare mai il contenuto esistente. Non creare backup che l'utente non ha chiesto.
   - Il testo vale dalla prossima sessione: riavvia Claude Code.
   - **Se l'utente rifiuta il blocco**: non scrivere niente e digli che l'avviso all'avvio si spegne con `MEMOTECA_NO_SETUP_NOTICE=1`, da mettere nella chiave `env` dei settings (stesso file del passo 7).

9. **Facoltativo, Codex CLI.** Solo se l'utente usa Codex (argomento `codex` o risposta alla domanda finale "Usi anche Codex CLI?"). Il materiale è in `adapters/codex/` accanto al modello del passo 3 (stessa radice del plugin o del clone). Conferma prima di scrivere:
   - `~/.codex/AGENTS.md`: leggi `adapters/codex/AGENTS.md`, togli il commento HTML iniziale, sostituisci `<KB_DIR>` con il percorso della KB e `<WIKI_DIR>` con quello della wiki. Se `~/.codex/AGENTS.md` esiste, aggiungi il testo in fondo, mai sostituire; se non esiste, crealo. Se contiene già il titolo del nostro file, dillo e non duplicare;
   - skill: copia `adapters/codex/skills/kb-query` e `kb-handoff` in `~/.agents/skills/` (nel `kb-query` sostituisci gli stessi due segnaposto). Se una skill con lo stesso nome esiste, chiedi e non sovrascrivere;
   - Windows: non toccare `config.toml`. Spiega che la sezione `[windows] sandbox = "unelevated"` (esempio in `adapters/codex/config.toml.example`) serve solo se i comandi di Codex vengono rifiutati con "blocked by policy"; se `config.toml` esiste, vi si aggiunge solo quella sezione;
   - Codex vede le skill nuove dalla sessione successiva (dedotto, non trovato nella documentazione).

10. **Riepilogo** (poche righe): percorsi creati o già validi, cosa è stato scritto in `settings.json`, variabili e cartelle consentite (o l'alternativa scelta), se il blocco di orchestrazione è stato aggiunto al `CLAUDE.md` globale (o era già presente, o l'utente ha rifiutato: in quel caso ricorda che l'avviso si spegne con `MEMOTECA_NO_SETUP_NOTICE=1` nella chiave `env` dei settings), cosa è stato scritto per Codex, **riavvia Claude Code per rendere attive variabili e regole** (finché non lo fai, all'avvio Memoteca ti ricorda che manca la configurazione), e il prossimo passo: a fine di una sessione di lavoro lancia `/kb-ingest <progetto>` (con il plugin `/memoteca:kb-ingest <progetto>`).

## Idempotenza

Rilanciarlo è sicuro: le cartelle già valide non vengono toccate, le chiavi di `env` già uguali non producono diff, il blocco di orchestrazione non viene aggiunto due volte (lo riconosce dal marcatore) e Codex non riceve due volte lo stesso testo.
