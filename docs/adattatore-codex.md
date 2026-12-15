# Adattatore per Codex CLI (sperimentale)

> 🇬🇧 English version: [docs/codex.md](codex.md)

Un modo sperimentale per far leggere a [OpenAI Codex CLI](https://github.com/openai/codex) la stessa KB e la stessa LLM wiki che costruisce Memoteca, e per riportare indietro le lezioni. Poggia su una sola prova incrociata reale, descritta qui sotto con i suoi limiti. Io Codex non lo uso ogni giorno: pubblico e aspetto le issue.

## Cos'è

Tre cose piccole in [`adapters/codex/`](../adapters/codex/):

- `AGENTS.md`: modello di istruzioni globali per Codex. Dice dove stanno KB e wiki, che per lui sono in sola lettura, e che le lezioni vanno in `docs/kb-handoff/` del repo del progetto.
- `skills/kb-query` e `skills/kb-handoff`: due skill di Codex. La prima cerca in KB e wiki e risponde citando i file. La seconda scrive la nota di handoff.
- `config.toml.example`: un'impostazione commentata per Windows, vedi i gotcha.

Il plugin non carica `adapters/`: Claude Code legge solo `skills/`, `agents/`, `commands/` e `hooks/`. I file sono lì da copiare a mano.

## Cosa è stato provato

Una prova il 15 dicembre 2026, su un PC Windows 11 con Codex CLI 0.177.4 e un account ChatGPT, nelle due direzioni:

- Da Claude Code a Codex. In un repo di progetto che con Memoteca non c'entra, a Codex è stato chiesto come fare il login con Google e Apple. Ha letto l'indice della wiki, ha trovato la guida giusta in KB e due pagine wiki, le ha citate e ha distinto ciò che la guida copre (un framework) da ciò che usa quel progetto (un altro). Non ha modificato nulla nel repo.
- Da Codex a Claude Code. In un altro repo Codex ha scritto una nota in `docs/kb-handoff/` con la skill `kb-handoff`. Una sessione locale di Claude Code l'ha integrata nella wiki e rimossa. Una sessione successiva ha ritrovato la lezione.

Tutto qui. Una macchina, una versione, qualche prompt. In uso c'erano l'`AGENTS.md` globale (in `CODEX_HOME`) e le skill in `~/.agents/skills`, scelte da Codex in modo implicito. Un `AGENTS.md` per cartella, le skill in `<repo>/.agents/skills` e l'invocazione con `$nome` vengono dalla documentazione e non sono state provate.

## Cosa non è stato provato

- I subagent (la tabella sotto viene solo dalla documentazione).
- Gli hook, compreso `SessionStart`.
- macOS e Linux.
- Altre versioni di Codex CLI, altri modelli, l'estensione per IDE, l'app desktop.
- Più di un progetto, o sessioni lunghe.

Se qualcosa di questo elenco funziona o si rompe da te, apri una issue.

## Installazione

Prerequisito: Node.js 18 o successivo con npm.

Via più corta: installa Codex (punto 1), poi in Claude Code con il plugin lancia `/memoteca:kb-init codex`. Prepara la tua wiki e la tua KB se non l'hai già fatto, aggiunge le nostre istruzioni in fondo a `~/.codex/AGENTS.md` (non lo sostituisce mai) e copia le due skill in `~/.agents/skills/`, chiedendo prima di ogni scrittura. Usa il `~/.codex` predefinito e non tocca `config.toml`. I punti numerati qui sotto sono la via a mano, per chi installa con lo script o vuole un `CODEX_HOME` dedicato.

1. Installa Codex nel modo normale: `npm i -g @openai/codex`. Poi accedi con `codex login`: apre il browser, usa il tuo account ChatGPT.
   Alternativa facoltativa, installazione separata in una cartella sua: `npm i --prefix <TOOLS_DIR>/codex @openai/codex`, eseguibile in `<TOOLS_DIR>/codex/node_modules/.bin/codex` (`codex.cmd` su Windows).
2. Dove stanno le cose. Di default Codex usa `~/.codex` e le skill vanno in `~/.agents/skills`. Su Windows sono `C:\Users\<nome>\.codex` e `C:\Users\<nome>\.agents\skills`. Se hai installato in modo normale, resta su `~/.codex` e salta `CODEX_HOME`: è la via consigliata.
   Facoltativo, una home dedicata separata da `~/.codex`:

   ```
   export CODEX_HOME=<TOOLS_DIR>/codex/home            # bash
   $env:CODEX_HOME = '<TOOLS_DIR>\codex\home'          # PowerShell, solo sessione corrente
   setx CODEX_HOME <TOOLS_DIR>\codex\home              # Windows, stabile (poi apri un nuovo terminale)
   ```

   Nella home sta anche il login (`auth.json`): non committare mai quella cartella.
3. Copia `adapters/codex/AGENTS.md` in `$CODEX_HOME/AGENTS.md` (di default `~/.codex/AGENTS.md`) e sostituisci `<KB_DIR>` e `<WIKI_DIR>` con le cartelle della tua KB e della tua wiki. Se hai già un `AGENTS.md` globale, non sostituirlo: aggiungi in fondo il contenuto del nostro.
4. Copia le due cartelle di skill in `~/.agents/skills/` (tutti i progetti) o in `<repo>/.agents/skills/` (un progetto, dalla documentazione, non provato). Sostituisci gli stessi due segnaposto in `kb-query`.
5. Solo Windows, e solo se serve. Il problema si riconosce così: Codex lancia un comando (anche una semplice lettura dentro il repo) e la risposta è che è stato "blocked by policy". Allora copia `config.toml.example` in `$CODEX_HOME/config.toml` e togli il commento all'impostazione. Se hai già un `config.toml`, aggiungi solo la sezione `[windows]` e lascia il resto com'è.
6. Primo avvio in un repo: Codex può chiedere se fidarsi della cartella. Le skill appena copiate si vedono dalla sessione successiva (dedotto, non trovato nella documentazione): se Codex è già aperto, riavvialo.

## Come far partire le skill

- In modo implicito: Codex sceglie la skill dalla sua `description`. È quello che è successo nella prova.
- Chiedendolo a parole, per esempio "usa la skill kb-handoff per registrare questa lezione" o "usa la skill kb-query: come facciamo il login con Google e Apple?". Questa forma è stata verificata il 15 dicembre 2026.
- Con `$kb-handoff` e `$kb-query`: dalla documentazione, non provato.

I file in `adapters/codex/` sono scritti in inglese. Se vuoi risposte in italiano, aggiungi una riga in `AGENTS.md`.

## Come passano le lezioni

Codex non ha accesso in scrittura a KB e wiki per scelta (è una regola in `AGENTS.md`, non un blocco tecnico). Quando impara qualcosa che il codice non mostra, scrive `docs/kb-handoff/AAAA-MM-GG-<slug>.md` nel repo del progetto. Poi, in una sessione locale di Claude Code con KB e wiki scrivibili:

```
/kb-ingest handoff            # col plugin: /memoteca:kb-ingest handoff
```

Il comando legge le note, segue la sezione "Dove va" di ciascuna, integra "Cosa è stato imparato", rifiuta di copiare un secret, committa solo i file toccati e poi rimuove dal progetto le note consolidate. È la stessa strada di una sessione cloud. Cosa va dove: [fonte unica](fonte-unica.md).

## Claude Code e Codex a confronto

Dalla documentazione di Codex, dicembre 2026. Non verificato da questo adattatore, salvo la prima riga e quella delle skill.

| Claude Code | Codex CLI |
|---|---|
| `CLAUDE.md` globale e per cartella | `AGENTS.md` globale in `CODEX_HOME`, un `AGENTS.md` per cartella nel repo |
| Skill `SKILL.md` | Skill `SKILL.md` in `.agents/skills/`, uso implicito o con `$nome` |
| Subagent (markdown con frontmatter) in `agents/` | Subagent in TOML in `.codex/agents/` con `name`, `description`, `developer_instructions` e `model` |
| Hook in `hooks/hooks.json`, evento `SessionStart` | Hook in `hooks.json`, evento `SessionStart` |
| Comandi `/kb-*` | Nessun equivalente usato qui: le due skill sostituiscono i comandi che servono a Codex |

## Gotcha su Windows

Visti su Windows 11 nativo (non WSL), Codex CLI 0.177.4.

1. Sandbox predefinita: in `codex exec` ogni comando shell veniva rifiutato con `blocked by policy`, anche una lettura dentro il repo. Con `[windows] sandbox = "unelevated"` in `config.toml` funzionava. `codex sandbox -- <cmd>` funzionava già prima.
2. Approvazioni: `codex exec` non ha nessuno che risponda, quindi le richieste di approvazione vengono respinte subito. Per le esecuzioni non interattive usa `-c approval_policy=never` (senza virgolette interne: un valore non TOML viene preso come stringa) con `--sandbox read-only` (domande) o `--sandbox workspace-write` (scrive solo dentro il repo). Esempio: `codex exec --sandbox read-only -c approval_policy=never "domanda"`.

## Segnala

Apri una issue sul [repository](https://github.com/thomascasali/memoteca/issues) con sistema operativo, versione di Codex CLI, cosa hai lanciato e cosa è successo. Un fallimento serve quanto un successo.
