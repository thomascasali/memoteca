# Global instructions for Codex CLI (Memoteca adapter, experimental)

<!--
Copy this file to $CODEX_HOME/AGENTS.md (default ~/.codex/AGENTS.md).
Replace <KB_DIR> with the folder of your stable KB (your local clone of Memoteca or of your own KB)
and <WIKI_DIR> with the folder of your LLM wiki. Delete this comment after editing.
Add a line about your language if you want answers in a language other than English.
-->

## Knowledge bases (shared with Claude Code)

- Stable KB: `<KB_DIR>`. Patterns in `patterns/`, per-project memories in `project-memories/<project>.md`.
- LLM wiki (working memory): `<WIKI_DIR>/wiki/index.md` is the starting point. Project state in
  `wiki/projects/`, concepts in `wiki/concepts/`, decisions in `wiki/decisions/`.
- Before reimplementing something infrastructural (auth, push, payments, deploy, scraping), look for
  a guide in the KB first: it often exists, with the problems already solved. Use the `kb-query` skill.

## Rules

- The KB and the wiki are **read-only** for Codex. Never edit them, never commit to them.
- What you learn and cannot derive from the code (a decision, a trap you paid for, a change of state)
  goes in a note `docs/kb-handoff/YYYY-MM-DD-<slug>.md` in the repository of the current project.
  Use the `kb-handoff` skill. A local Claude Code session folds it into the KB and the wiki with
  `/kb-ingest handoff` (`/memoteca:kb-ingest handoff` when Memoteca is installed as a plugin).
- When you use the KB or the wiki, cite the file the information came from.
- Tell general rules apart from details of a single project.
- No secrets in files or commits. Do not read `.env` files (at most list them).
- No push, deploy or commands on remote servers unless the user asks.
