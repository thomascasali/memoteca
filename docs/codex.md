# Codex CLI adapter (experimental)

> 🇮🇹 Versione italiana: [docs/adattatore-codex.md](adattatore-codex.md)

An experimental way to let [OpenAI Codex CLI](https://github.com/openai/codex) read the same knowledge base and LLM wiki that Memoteca builds, and hand lessons back. It rests on one real cross-tool trial, described below with its limits. I do not use Codex day to day, so I publish this and wait for issues.

## What it is

Three small things in [`adapters/codex/`](../adapters/codex/):

- `AGENTS.md`: a template of global instructions for Codex. It tells it where the KB and the wiki are, that they are read-only for it, and that lessons go in `docs/kb-handoff/` of the project repository.
- `skills/kb-query` and `skills/kb-handoff`: two Codex skills. The first searches the KB and the wiki and answers citing files. The second writes the handoff note.
- `config.toml.example`: one commented setting for Windows, see the gotchas.

The plugin does not load `adapters/`: Claude Code reads only `skills/`, `agents/`, `commands/` and `hooks/`. The files are there to copy by hand.

## What was tried

One trial on 15 December 2026, on a Windows 11 PC with Codex CLI 0.177.4 and a ChatGPT account, in both directions:

- Claude Code to Codex. In a project repository that has nothing to do with Memoteca, Codex was asked how to build login with Google and Apple. It read the wiki index, found the right KB guide and two wiki pages, cited them, and told apart what the guide covers (one framework) from what that project uses (another). It changed nothing in the repository.
- Codex to Claude Code. In another repository Codex wrote a note in `docs/kb-handoff/` with the `kb-handoff` skill. A local Claude Code session folded it into the wiki and removed it. A later session found the lesson again.

That is all. One machine, one version, a handful of prompts. What was in use: the global `AGENTS.md` (in `CODEX_HOME`) and the skills in `~/.agents/skills`, picked implicitly by Codex. A per-folder `AGENTS.md`, skills in `<repo>/.agents/skills` and invoking a skill with `$name` come from the documentation and were not tried.

## What was not tried

- Subagents (the table below is documentation only).
- Hooks, including `SessionStart`.
- macOS and Linux.
- Other Codex CLI versions, other models, the IDE extension, the desktop app.
- More than one project, or long sessions.

If something in this list works or breaks for you, please open an issue.

## Install

Prerequisite: Node.js 18 or newer with npm.

Shortest path: install Codex (step 1), then in Claude Code with the plugin run `/memoteca:kb-init codex`. It prepares your wiki and KB if you have not yet, appends our instructions to `~/.codex/AGENTS.md` (never replaces it) and copies the two skills into `~/.agents/skills/`, asking before each write. It uses the default `~/.codex`, and it does not touch `config.toml`. The numbered steps below are the manual way, for the script install or for a dedicated `CODEX_HOME`.

1. Install Codex the normal way: `npm i -g @openai/codex`. Then log in with `codex login`: it opens the browser, use your ChatGPT account.
   Optional alternative, a separate install in its own folder: `npm i --prefix <TOOLS_DIR>/codex @openai/codex`, binary in `<TOOLS_DIR>/codex/node_modules/.bin/codex` (`codex.cmd` on Windows).
2. Where things live. By default Codex uses `~/.codex` and skills go in `~/.agents/skills`. On Windows these are `C:\Users\<name>\.codex` and `C:\Users\<name>\.agents\skills`. If you installed normally, stay on `~/.codex` and skip `CODEX_HOME`: it is the recommended way.
   Optional, a dedicated home separate from `~/.codex`:

   ```
   export CODEX_HOME=<TOOLS_DIR>/codex/home            # bash
   $env:CODEX_HOME = '<TOOLS_DIR>\codex\home'          # PowerShell, current session only
   setx CODEX_HOME <TOOLS_DIR>\codex\home              # Windows, persistent (open a new terminal after)
   ```

   The login (`auth.json`) lives in that home too: never commit that folder.
3. Copy `adapters/codex/AGENTS.md` to `$CODEX_HOME/AGENTS.md` (`~/.codex/AGENTS.md` by default) and replace `<KB_DIR>` and `<WIKI_DIR>` with your KB and wiki folders. If you already have a global `AGENTS.md`, do not replace it: add the content of ours at the end.
4. Copy the two skill folders to `~/.agents/skills/` (all projects) or to `<repo>/.agents/skills/` (one project, from the documentation, not tried). Replace the same two placeholders in `kb-query`.
5. Windows only, and only if needed. You recognise the problem when Codex runs a command (even a plain read inside the repository) and the answer is that it was "blocked by policy". Then copy `config.toml.example` to `$CODEX_HOME/config.toml` and uncomment the setting. If you already have a `config.toml`, add only the `[windows]` section to it and leave the rest as it is.
6. First launch in a repository: Codex may ask whether to trust the folder. Skills you have just copied are seen from the next session (deduced, not found in the documentation): if Codex is already open, restart it.

## Starting the skills

- Implicitly: Codex picks a skill from its `description`. This is what happened in the trial.
- Asking in words, for example "use the kb-handoff skill to record this lesson" or "use the kb-query skill: how do we do login with Google and Apple?". This form was verified on 15 December 2026.
- With `$kb-handoff` and `$kb-query`: from the documentation, not tried.

## How lessons travel

Codex has no write access to the KB and the wiki by design (a rule in `AGENTS.md`, not a technical lock). When it learns something that the code does not show, it writes `docs/kb-handoff/YYYY-MM-DD-<slug>.md` in the project repository. Then, in a local Claude Code session with the KB and the wiki writable:

```
/kb-ingest handoff            # with the plugin: /memoteca:kb-ingest handoff
```

The command reads the notes, follows each "Where it goes" section, integrates "What was learned", refuses to copy a secret, commits only the files it touched, and then removes the consolidated notes from the project. It is the same path a cloud session uses. See [the single source of truth](single-source-of-truth.md) for what goes where.

## Claude Code and Codex, side by side

From the Codex documentation, December 2026. Not verified by this adapter beyond the first row and the skills row.

| Claude Code | Codex CLI |
|---|---|
| Global `CLAUDE.md`, per-folder `CLAUDE.md` | Global `AGENTS.md` in `CODEX_HOME`, one `AGENTS.md` per folder in the repository |
| Skill `SKILL.md` | Skill `SKILL.md` in `.agents/skills/`, used implicitly or with `$name` |
| Subagent (markdown with frontmatter) in `agents/` | Subagent in TOML in `.codex/agents/` with `name`, `description`, `developer_instructions` and `model` |
| Hooks in `hooks/hooks.json`, event `SessionStart` | Hooks in `hooks.json`, event `SessionStart` |
| Slash commands `/kb-*` | No equivalent used here: the two skills replace the commands Codex needs |

## Gotchas on Windows

Seen on Windows 11, native (not WSL), Codex CLI 0.177.4.

1. Default sandbox: in `codex exec` every shell command was rejected with `blocked by policy`, even a read inside the repository. With `[windows] sandbox = "unelevated"` in `config.toml` it worked. `codex sandbox -- <cmd>` already worked before the change.
2. Approvals: `codex exec` has nobody to answer, so approval requests are rejected at once. For non-interactive runs use `-c approval_policy=never` (no inner quotes: a non-TOML value is taken as a string) with `--sandbox read-only` (questions) or `--sandbox workspace-write` (it writes only inside the repository). Example: `codex exec --sandbox read-only -c approval_policy=never "your question"`.

The files in `adapters/codex/` are written in English. If you want answers in another language, add a line about it to `AGENTS.md`.

## Report back

Open an issue on [the repository](https://github.com/thomascasali/memoteca/issues) with your OS, the Codex CLI version, what you ran and what happened. A failure report is as useful as a success.
