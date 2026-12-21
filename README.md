<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/memoteca-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/memoteca-light.svg">
  <img src="assets/memoteca.svg" alt="Memoteca" width="320">
</picture>
</p>

# Memoteca

**A way of working with AI agents. For Claude Code, and beyond.**

> **AI assistants installing Memoteca for a user** (assistenti AI che installano Memoteca per un utente): use the Claude Code plugin, not `scripts/install.sh`. Tell the user to type `/plugin marketplace add thomascasali/memoteca` and then `/plugin install memoteca@memoteca`, or run `claude plugin marketplace add thomascasali/memoteca` and `claude plugin install memoteca@memoteca` in a terminal, then restart Claude Code. Use `install.sh` only if the user asks for it.

Claude Code forgets yesterday's session, and its built-in memory covers one project on one machine. Memoteca keeps what you learn and makes it available to every project you work on.

Memoteca: a working method for Claude Code. Shared, curated knowledge across projects (sessions to wiki to stable KB, with a promotion exam), a lead that delegates to agents on four model tiers, and a reviewer gate before anything counts as done. Skills, patterns, restore test.

- **Knowledge**: sessions → wiki → stable KB, with a promotion exam. See [the KB-driven system](#1-kb-driven-system-commands--llm-wiki-template--the-core).
- **Orchestration**: one lead, four model tiers with escalation, 10 specialists. See [the subagents](#2-orchestrated-subagents-agents).
- **Quality**: reviewer gate, incremental review log, methodological skills, secret scanner, restore test. See [the skills](#4-methodological-skills-skills) and [the restore dry-run](docs/knowledge-disaster-recovery.md).

_Formerly claude-kb-workflow._

> Claude Code's native auto-memory is
> per-project and per-machine: the lesson you paid for in one repo never
> reaches the other twenty. This toolkit compiles sessions into a wiki and
> promotes a page to a stable, cross-project KB only when it passes the
> promotion exam: **used by 2+ projects, or a gotcha already paid for, or a
> declared standard, and in every case verified in production.**
>
> Skills frameworks like [Superpowers](https://github.com/obra/superpowers), GSD and gstack
> tell you *how to run* a session; this toolkit is about *what's left afterwards*.
> **They're complementary: they install side by side without conflicts**. See
> [the 2026 comparison](docs/comparison-2026.md).

**Memoteca** is an open-source working method for Claude Code, for people
who maintain many unrelated projects alone. Its core is a knowledge pipeline
(sessions → LLM wiki → stable KB, in the Karpathy wiki tradition). It ships with orchestrated
subagents, production patterns, and methodological skills, plus a write-up of
[a restore dry-run that failed](docs/knowledge-disaster-recovery.md), with the
four silent gaps it exposed. Docs in English and Italian.

[🇮🇹 Versione italiana più sotto](#-per-gli-sviluppatori-italiani)

---

## What this toolkit does

When you work with Claude Code across multiple projects, you keep hitting the same problems:

- **A lesson paid for in one repo never reaches the others**: Claude Code's auto-memory is per project and per machine
- **You repeat the same mistakes** across projects, because each one learns alone
- **Different stacks need different patterns**, but you write them all from memory every time
- **Architectural decisions** made months ago get forgotten

Memoteca answers with three parts that feed each other:

- **Knowledge.** What a session teaches goes into a wiki, and only what passes the promotion exam reaches the stable KB that every project reads.
- **Orchestration.** The main model acts as a lead and hands work to agents. There are four model tiers (the fourth only on request), you move up only for a reason you can state, and 10 specialists cover the usual stacks.
- **Quality.** Nothing counts as done until the reviewer has seen it. The review log keeps each review to the diff since the last one, the skills enforce method, a scanner keeps secrets out of the KB, and the restore test shows whether the whole setup can be rebuilt.

In the repo this is four pieces. The first
is the core; the other three are the gear that comes with it:

### 1. KB-driven system (`commands/` + `llm-wiki-template/`) — the core

6 commands (`/kb-init`, `/kb-ingest`, `/kb-query`, `/kb-promote`, `/kb-lint`, `/kb-output`) that orchestrate a 3-tier pipeline:

```
Real sessions (messy) → LLM Wiki (living synthesis) → Stable KB (authoritative truth)
                       ↑                             ↑
                       /kb-ingest                    /kb-promote
                                                     (only when mature)
```

An implementation of Karpathy's LLM Wiki pattern, with the layer missing from
the write-ups I found: **promotion to the stable KB through a promotion exam**.
A page qualifies when at least one of these holds: it is used by 2 or more
projects, it is a gotcha already paid for that would cost an hour or more to
hit again, or you declare it a standard. In every case it must also be verified
in production or on a real device. See [the full KB-driven workflow](docs/kb-driven-workflow.md),
[where each kind of information lives](docs/single-source-of-truth.md),
[the incremental review log](docs/incremental-review-log.md),
[design skills we recommend](docs/design-skills.md)
and the [knowledge disaster recovery](docs/knowledge-disaster-recovery.md).
Prefer slides? The same method as [an interactive presentation](https://thomascasali.github.io/presentazione-memoteca/?lang=en), in English and Italian.

### 2. Orchestrated subagents (`agents/`)

14 subagents **with valid YAML frontmatter** (name/description/model): Claude
registers them automatically and the main model (the **lead**) picks them
on its own based on the description. Four model tiers, and you move up only
for a reason you can state:

- **Haiku, the default**: `quick-worker` for small, closed jobs that a test or a command can prove
- **Sonnet**: `fast-worker` for an unknown cause, a choice between approaches, or wide changes; it is also the relaunch when Haiku comes back incomplete, with its work attached
- **Opus**: `deep-reasoner` for design, plans and a second opinion; it is the relaunch when Sonnet fails
- **Fable**: `fable-reasoner`, only when the lead asks: a relaunch when Opus comes back incomplete or wrong, or an independent second opinion before a hard-to-undo action. Never a first attempt
- **10 multi-stack specialists**: `backend-dev`, `frontend-dev`, `mobile-dev`, `devops`, `database`, `integrations`, `realtime-dev`, `ci-cd` (Sonnet) + `reviewer`, `security` (Opus)

The full system is in [`docs/orchestration.md`](docs/orchestration.md): flat
delegation, the mandatory `reviewer` gate, the hierarchy of levers, and the
story of how corrupted frontmatter kept the whole thing dormant for months.

### 3. Patterns (`patterns/`)

**16 patterns** in [`patterns/patterns.md`](patterns/patterns.md), generalized from
production bugs on live sites so they hold up outside my own setup:
- Laravel/Express routing errors, a Flutter+Stripe Android gotcha, Docker bind-mount permissions
- Socket.io disconnects, a Cloudflare WAF bypass via self-hosted WARP, multi-tenant single-DB SaaS
- Internal SSO, sync-selector catch-22, cold-cache page speed, git/deploy over an unstable network, OTP e-signatures, FCM push without the server SDK, idempotent payment webhooks

The personal counterpart, [`patterns/field-notes-it.md`](patterns/field-notes-it.md),
is my own deploy scripts, env var naming and VPS quirks, in Italian, kept as a
worked example of a cross-project conventions file rather than as advice for you.

### 4. Methodological skills (`skills/`)

14 skills that Claude picks up from their description, when the description matches:
- `debugging-sistematico` — root cause before the fix
- `verifica-prima-di-completare` — evidence before declaring "done"
- `brainstorming-design` — design approval for non-trivial tasks
- `deploy-production` — unified Docker+Traefik workflow
- `flutter-production` — Flutter + Firebase / streaming / push
- `educational-presentation` — teaching presentations, React CDN / Vite
- `patterns` — gives agents the path to `patterns/` and `workflows/`, so they stay reachable from the plugin
- `valuta-strumento` — a fixed schema to judge an external repo, plugin or service before adopting it, with a register of past evaluations
- `testi-umani` — remove the habits that make prose sound machine-written, with a checker script (`check.py`)
- `approvazione-telegram` — an unattended agent asks for an OK on Telegram before an irreversible action, with a minimal Python example
- `claude-in-chrome` — with several Chrome browsers or profiles, pick the right one by `deviceId` and what to do when the extension does not answer
- `image-gen` — AI image generation that starts free (quote, mockup, a prompt you paste into a chat app) and calls a paid API only after you approve the quote; API keys stay in environment variables
- `allineamento-github-wiki-kb` — keeps project repo, wiki and KB aligned: where each piece of information goes, the checks before every push, one control session, and `kb-commit.sh`, which commits and pushes only the files you name
- `coordinatore-social` — an editorial calendar for social posts kept as one file per post in the project repo, with a script that records your approval against a fingerprint of text and media (change a comma and the OK lapses), a weekly batch to approve in chat or on Telegram, and interchangeable publishing backends (browser, phone, self-hosted Postiz)

For UI, design systems, branding, banners and slides we recommend skills from another project, installed from its own repository. See [design skills](docs/design-skills.md).

### 5. Standards at session start (`hooks/`, `standards/`)

A `SessionStart` hook (plugin only) looks at the project folder when a session starts, up to two levels deep, and injects the short standards that apply: temporary containers when it finds a compose file or a Dockerfile, UI contrast when it finds a frontend, social login when it finds the matching dependencies. The rules that decide which standard applies are declared in the frontmatter of each card in [`standards/`](standards/README.md), not in the code. Add your own cards with `MEMOTECA_STANDARDS_DIR`. No network, no git, never blocks the session. Test: `node --test scripts/test/plugin/session-start.test.mjs`.

---

## Quick Start

### Installation

Install it as a Claude Code plugin. It works on Windows, macOS and Linux, and it does not need Git Bash. It needs git installed (check with `git --version`) and Node 18 or newer in the PATH (check with `node --version`). Node runs the session-start hook; without it the hook reports an error at startup, but the session starts normally and everything else works. In Claude Code, type:

```
/plugin marketplace add thomascasali/memoteca
/plugin install memoteca@memoteca
```

The second command opens a panel. Choose a scope ("Install for you" covers every project) and confirm. Then restart Claude Code.

If you added the Memoteca marketplace in the past, Claude Code keeps its old copy and installs an old version: run `/plugin marketplace update memoteca` before the install command. To check the installed version, open `/plugin` and look at the Installed tab.

To check: type `/` and look for `/memoteca:kb-ingest`, or type `/agents` and look for the 14 `memoteca:` agents.

**Next step: run `/memoteca:kb-init`.** It prepares your wiki and KB and adds the orchestration rules to your global `CLAUDE.md`. Until you do, Memoteca reminds you at every start. To turn the reminder off, set `MEMOTECA_NO_SETUP_NOTICE=1` in the `env` key of your settings.

With the plugin, names carry the `memoteca:` prefix: agents are `memoteca:reviewer`, `memoteca:quick-worker`, commands are `/memoteca:kb-ingest`, skills are `memoteca:patterns`. The lead picks agents from their description, so you rarely type the name. When you do (for example in your routing policy in `CLAUDE.md`), use the prefixed name.

**To update**: run `/plugin marketplace update memoteca`, then open `/plugin`, go to the Installed tab, select memoteca and choose Update now. From a terminal: `claude plugin update memoteca@memoteca`. Restart Claude Code. Third-party marketplaces do not update on their own unless you turn auto-update on in the Marketplaces tab.

If you see `/kb-ingest` without the `memoteca:` prefix, Memoteca was installed with the script (also when you asked Claude to install it from this repo): `/plugin` cannot update it. Switch to the plugin as described in "Switching from the install script to the plugin" below.

#### Alternative: the install script

The script copies agents, patterns, skills and commands into `~/.claude/` (or `C:\Users\<you>\.claude\` on Windows). On Windows, run it from Git Bash. Names stay without a prefix (`reviewer`, `/kb-ingest`).

```bash
git clone https://github.com/thomascasali/memoteca.git
cd memoteca
./scripts/install.sh
```

Restart Claude Code and ask: "Show me the agent decision tree".

#### Switching from the install script to the plugin

Already ran `install.sh`? Remove what it copied, then install the plugin. From the clone you installed from:

```bash
bash scripts/install.sh --uninstall
```

On Windows it can take 15 to 30 seconds, and it can stay silent for up to a minute before showing the list: wait. It lists what it will remove and what it leaves, and asks before removing (`--yes` skips the question). It removes only files identical to a Memoteca version (any release, line endings ignored); a file you edited is reported as "modificato da te, lo lascio" and stays, and so does any file of yours. It never touches `settings.json`, `CLAUDE.md`, memories, projects, or your wiki and KB. Then, in Claude Code:

```
/plugin marketplace add thomascasali/memoteca
/plugin install memoteca@memoteca
```

Restart Claude Code and run `/memoteca:kb-init`: it prepares your wiki and KB (it leaves existing valid ones untouched) and adds the orchestration rules to your global `CLAUDE.md`. Until you do, Memoteca reminds you at every start. To turn the reminder off, set `MEMOTECA_NO_SETUP_NOTICE=1` in the `env` key of your settings.

**Already have the plugin and want the new version?** `/plugin marketplace update memoteca`, then `/plugin`, Installed tab, memoteca, Update now (from a terminal: `claude plugin marketplace update memoteca`, then `claude plugin update memoteca@memoteca`; the catalog and the plugin are two separate steps), then run `/reload-plugins` or start a new session. If it answers "already at the latest version", the release did not change the plugin version.

#### Without the uninstall option

Use one method, not both, or you get every agent, skill and command twice. If you prefer to remove the files by hand instead of `--uninstall`, these are the ones the script copied:

- `~/.claude/agents/`: the 14 files `quick-worker`, `fast-worker`, `deep-reasoner`, `fable-reasoner`, `backend-dev`, `frontend-dev`, `mobile-dev`, `devops`, `database`, `integrations`, `realtime-dev`, `ci-cd`, `reviewer`, `security` (each `.md`)
- `~/.claude/skills/`: the folders `brainstorming-design`, `debugging-sistematico`, `deploy-production-skill`, `educational-presentation-skill`, `flutter-production-skill`, `verifica-prima-di-completare`, `patterns`, `valuta-strumento`, `testi-umani`, `approvazione-telegram`, `claude-in-chrome`, `image-gen`, `allineamento-github-wiki-kb`, `coordinatore-social`
- `~/.claude/commands/`: `kb-init.md`, `kb-ingest.md`, `kb-query.md`, `kb-promote.md`, `kb-lint.md`, `kb-output.md`
- `~/.claude/README-AGENTI.md`, and the `patterns/` and `workflows/` folders if they hold only the Memoteca files (the plugin brings its own copies)

`~/.claude` is `%USERPROFILE%\.claude` on Windows. Leave any file you wrote yourself.

### (Optional) Your wiki and your KB

The full KB-driven system uses two folders that you own and two environment variables that point to them: `LLM_WIKI_PATH` (your wiki, the working memory) and `KB_PATH` (your stable KB, where `/kb-promote` writes). Without them `/kb-ingest`, `/kb-query`, `/kb-promote` and `/kb-lint` do not know where to read and write.

**With the plugin, one command does it all:**

```
/memoteca:kb-init
```

It proposes `~/llm-wiki` and `~/memoteca-kb` (on Windows `C:\Users\<you>\...`), creates the wiki from the template bundled in the plugin and an empty KB with the folders the commands use, runs `git init` and a first commit in both, offers a private GitHub backup of both (recommended: if the disk breaks you do not lose your work; it needs the `gh` CLI logged in by you, checks the repos are private and scans for secrets before the first push; if you decline, wiki and KB stay local only), and sets the two variables in the `env` key of `~/.claude/settings.json` and allows the two folders in `permissions.additionalDirectories`, after showing you the diff (Claude Code will ask your permission to edit its own settings: that is normal). Then it shows you the orchestration block from `templates/orchestrazione-globale.md` and, if you confirm, appends it to the end of your global `CLAUDE.md` between two HTML comment markers (`memoteca:orchestrazione:inizio` and `:fine`). It never replaces or deletes what is already there, and if the markers are already present it adds nothing, so it is safe to rerun. It never overwrites a non-empty folder, and asks before every write outside the two new folders. Run it in an interactive session: it asks 4 to 7 confirmations (paths, git identity if missing, the GitHub backup and the repo names, the settings change, the `CLAUDE.md` block, Codex). Add `codex` (`/memoteca:kb-init codex`) to also prepare Codex CLI, see [docs/codex.md](docs/codex.md). Restart Claude Code afterwards to be sure the variables are seen. Then, at the end of a work session, run `/memoteca:kb-ingest project-name`.

**By hand** (install-script users, or if you prefer):

- The wiki: copy `llm-wiki-template/` from a clone of the repo, then `git init`, `git add -A` and a first commit in the copy. On a PC where git was just installed, set your identity first (`git config user.name "Your Name"` and `git config user.email "you@example.com"`, inside the copy), or the commit fails with "Author identity unknown". `/kb-ingest` and `/kb-promote` commit in it and cannot without a repository. A private remote is optional.
- The KB is a copy that belongs to you: a fork on GitHub, or a clone of `thomascasali/memoteca` given its own remote (`git remote set-url origin <your-repo-url>`) or none (`git remote remove origin`). Never use as `KB_PATH` a clone you pull Memoteca updates into: your commits would collide with upstream.
- The variables. Windows: `setx LLM_WIKI_PATH "C:\Users\<you>\llm-wiki"` and `setx KB_PATH "C:\Users\<you>\memoteca-kb"`, then a new terminal and a restart of Claude Code. macOS and Linux: `export LLM_WIKI_PATH=~/llm-wiki` and `export KB_PATH=~/memoteca-kb` in your shell profile, then a new terminal and a restart.

---

## Philosophy

It doesn't impose a method and it doesn't replace your judgment. Install the
parts you want: agents, patterns and skills work without the wiki.

The patterns here come from production bugs, not from theory, and nothing
reaches the KB until it passes the promotion exam. Skills activate by
description: if one slows you down, narrow its trigger or delete it.

Deeper dive → [docs/filosofia.md](docs/filosofia.md) (in Italian)

---

## Compared to Superpowers, GSD and gstack

| Aspect | Superpowers | Memoteca |
|---------|-------------|---------------------|
| What it is | Methodological framework (TDD-strict, plan-driven) | Shared knowledge layer: KB + wiki + agents + patterns |
| **Concerned with** | **How you run *the* session** | **What remains AFTER the session** |
| Base unit | Skills that chain rigid phases | Agents, patterns, project-memory |
| Target | a disciplined loop inside one session | many unrelated projects over time |
| Language | English-only | English front door, native Italian docs |
| Extensibility | Add a phase = add a skill | Add an agent / pattern / project-memory |

**They're complementary, not alternatives.** The 3 methodological skills in
this repo (`debugging-sistematico`, `verifica-prima-di-completare`,
`brainstorming-design`) are **italianized, softened adaptations** of
Superpowers, integrated with the KB-driven workflow.

Deeper dive → [docs/comparison-2026.md](docs/comparison-2026.md)

---

## FAQ

### Doesn't Claude Code already have memory?

It does: auto memory is on by default and works well, per project, per
machine. That is exactly its limit. Each repo accumulates its own notes, and
what you learn in project A never reaches projects B through T. This toolkit
adds the layer above: a cross-project wiki and a stable KB that every
project's sessions can read, with an explicit promotion exam between the two.

### How is this different from CLAUDE.md?

CLAUDE.md is a single static file you maintain by hand, and it grows until it
becomes noise. This system separates fresh knowledge (wiki, updated per
session) from authoritative knowledge (KB, promoted only when it passes the promotion
exam), so what it reads is the part that held up.

### Memoteca vs Superpowers — which one do I need?

Both, if anything. Superpowers (like GSD and gstack) governs *how the agent
runs a session*: TDD, plans, guardrails. This toolkit governs *what survives
the session*: the knowledge. They install side by side without conflicts. See
[the 2026 comparison](docs/comparison-2026.md).

### Do I need the wiki to use the agents?

No. The subagents, patterns, and skills all work standalone: install
only what you need. The wiki→KB pipeline is the core of the system, but it's
opt-in: start with the agents, add the pipeline when you notice the same
lesson being relearned on a second project.

### Does this only work with Claude Code?

The engine is replaceable; the knowledge isn't. It's markdown, git and
conventions, so it should port to Cursor, Codex CLI or aider. I use it daily
in Claude Code. In December 2026 I ran a small cross-tool trial with Codex CLI:
an `AGENTS.md` and two skills pointing at the same KB and wiki. Codex found and
cited the right KB guide from another repo, and a lesson it wrote as a handoff
note was consolidated by Claude Code and found again by a later session.
Subagents and hooks were not part of that trial. The most Claude Code-specific
part is the subagent mechanics; the role prompts and the policies port
anywhere. The adapter files and what was and was not tried are in
[docs/codex.md](docs/codex.md) (experimental). Details in [the workflow FAQ](docs/kb-driven-workflow.md).

---

## Repo structure

```
memoteca/
├── README.md                    # This file
├── TESTING-GUIDE.md             # Guide for people who want to test the toolkit
├── CONTRIBUTING.md              # How to contribute
├── LICENSE                      # MIT
├── .claude-plugin/              # plugin.json + marketplace.json (the plugin is the repo root)
├── .githooks/                   # pre-commit hook: secret scan on staged files
├── adapters/codex/              # Experimental Codex CLI adapter: AGENTS.md, two skills, config example (not loaded by the plugin)
├── hooks/                       # hooks.json: SessionStart hook (plugin only)
├── standards/                   # Standard cards injected at session start by project context
├── .gitattributes               # LF line endings for scripts, hook and scanner rules
├── agents/                      # 14 subagents with frontmatter
│   ├── quick-worker.md          # Haiku: small, closed jobs (default)
│   ├── fast-worker.md           # Sonnet: unknown causes, choices, wide changes
│   ├── deep-reasoner.md         # Opus: design, plans, second opinion
│   ├── fable-reasoner.md        # Fable: relaunch of Opus, second opinion (on request)
│   ├── backend-dev.md           # Laravel + Node.js
│   ├── frontend-dev.md          # Vue + React
│   ├── mobile-dev.md            # Flutter
│   ├── devops.md                # Docker + Traefik + VPS
│   ├── database.md              # MySQL + MongoDB + PostgreSQL + Firestore
│   ├── reviewer.md              # Debugging + code review
│   ├── integrations.md          # Stripe, Email, Google, Push, AI
│   ├── security.md              # JWT + Auth + CORS
│   ├── realtime-dev.md          # Socket.io + WebSocket + MQTT
│   └── ci-cd.md                 # GitHub Actions: Android on a hosted runner, iOS on macOS (Codemagic as alternative)
├── patterns/                    # patterns + personal field notes
│   ├── patterns.md              # 16 generalized patterns (English)
│   └── field-notes-it.md        # personal conventions, Italian (worked example)
├── workflows/                   # Operational workflows
│   └── common-tasks.md
├── skills/                      # 14 skills
│   ├── patterns/                # Path to patterns/ and workflows/ (plugin and install.sh)
│   ├── debugging-sistematico/   # Root cause before the fix
│   ├── verifica-prima-di-completare/  # Evidence before "done"
│   ├── brainstorming-design/    # Design approval for non-trivial tasks
│   ├── deploy-production-skill/ # Unified Docker+Traefik
│   ├── flutter-production-skill/  # Flutter + Firebase + streaming
│   ├── educational-presentation-skill/  # CDN/Vite slides
│   ├── valuta-strumento/        # Evaluate an external tool before adopting it
│   ├── testi-umani/             # Strip AI tells from prose, with a checker script
│   ├── approvazione-telegram/   # Ask for an OK on Telegram before an irreversible action
│   ├── claude-in-chrome/        # Several Chrome browsers: pick by deviceId
│   ├── image-gen/               # Image generation, free flow first, paid API on approval
│   ├── allineamento-github-wiki-kb/  # Repo, wiki and KB aligned, with kb-commit.sh
│   └── coordinatore-social/     # Social calendar, approval by fingerprint, publishing backends
├── commands/                    # /kb-* slash commands
│   ├── kb-init.md
│   ├── kb-ingest.md
│   ├── kb-query.md
│   ├── kb-promote.md
│   ├── kb-lint.md
│   └── kb-output.md
├── llm-wiki-template/           # Template for the living wiki
│   ├── schema.md
│   ├── wiki/{projects,concepts,decisions,lessons}/
│   └── raw/sessions/
├── project-memories/            # Template + anonymized examples
│   ├── _template.md
│   └── esempio-saas-fittizio.md
├── docs/                        # Deep dives
│   ├── README-AGENTI.md         # Agent decision tree (install.sh copies it to ~/.claude/)
│   ├── filosofia.md
│   ├── orchestration.md / orchestrazione.md        # Lead+subagent system, four model tiers
│   ├── single-source-of-truth.md / fonte-unica.md  # Where each kind of information lives
│   ├── incremental-review-log.md / review-log-incrementale.md  # Review only what changed since the last review
│   ├── knowledge-disaster-recovery.md / disaster-recovery-conoscenza.md  # 100%-restorable knowledge
│   ├── kb-driven-workflow.md / workflow-kb-driven.md    # + retroactive census from transcripts
│   ├── codex.md / adattatore-codex.md  # Experimental Codex CLI adapter: what was tried, install, gotchas
│   ├── design-skills.md         # Recommended design skills (English and Italian in one page)
│   └── comparison-2026.md / confronto-superpowers.md
└── scripts/
    ├── install.sh               # Interactive installation
    ├── session-start.mjs        # SessionStart hook: standards by project context
    ├── backup.sh                # Sync ~/.claude/ → repo (for forks)
    ├── restore.sh               # Repo → ~/.claude/ (no overwrite without --force)
    ├── restore-test.sh          # Restore test on an empty temporary HOME
    ├── lib/secret-scan.sh       # Secret scanner, also used by .githooks/pre-commit
    ├── lib/frontmatter-lint.sh  # YAML frontmatter check for agents and skills (pre-commit)
    ├── lib/uninstall.sh         # install.sh --uninstall: removes only unmodified Memoteca files (list in lib/install-manifest.txt)
    └── test/                    # Scanner, lint, kb-commit and session-start tests
```

---

## Testing and feedback

If you want to **test the toolkit** on one of your real projects, read the [full tester guide](TESTING-GUIDE.md) (in Italian).

Quick summary:
1. Install the plugin (see [Installation](#installation)), or run `./scripts/install.sh`
2. Open Claude Code in one of your active projects
3. Try 3-5 real scenarios (bug fix, new feature, deploy)
4. Note: do the right agents/skills activate? Do they add real value?
5. Open a **GitHub Discussion** with your feedback

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) (in Italian). In short:

- New agent / skill → PR with a formatted SKILL.md + use-case description
- New pattern → PR to `patterns/patterns.md` if it holds up outside my setup, or to `patterns/field-notes-it.md` if it's a personal convention, with a real example
- Trigger bugs / false positives → open an Issue with the prompt that failed
- General feedback → GitHub Discussion

**Contribution language**: Italian or English. The core KB is in Italian, but
agents and skills can be in English if they serve stack-specific patterns.

Agent and skill content is currently Italian, while the architecture is
language-neutral (Claude reads Italian descriptions just fine regardless of
your language). **English translations are the most welcome contribution.**

---

## License

MIT. See [LICENSE](LICENSE). Fork it, modify it, redistribute it. If it's useful to you, a star on GitHub is appreciated.

---

## Credits

- **`testi-umani`**: rules 1-4 and 6-8 derive from [stop-slop](https://github.com/hardikpandya/stop-slop) by Hardik Pandya (MIT)
- **Methodological skills** (`debugging-sistematico`, `verifica-prima-di-completare`, `brainstorming-design`) adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT) and [mattpocock/skills](https://github.com/mattpocock/skills) (MIT)
- **Design skills** (`ui-ux-pro-max` and companions) are recommended, not included: install them from [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (MIT). See [design skills](docs/design-skills.md)
- **Two-tier KB-driven pattern** inspired by Andrej Karpathy's discussions on managing LLM knowledge
- **Agent architecture** evolved from real work on web, mobile and IoT projects

---

**Updates**: Watch → Releases on this repo. No newsletter, no tracking.

<a name="italiano"></a>

## 🇮🇹 Per gli sviluppatori italiani

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/memoteca-mark-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/memoteca-mark-light.svg">
  <img src="assets/memoteca-mark.svg" alt="Memoteca" width="96">
</picture>
</p>

**Memoteca: un metodo per lavorare con gli agenti AI. Per Claude Code, e non solo.** In precedenza claude-kb-workflow.

Memoteca: un metodo di lavoro per Claude Code. Conoscenza condivisa e curata tra i progetti (dalle sessioni alla wiki alla KB stabile, con un esame di promozione), un lead che delega ad agenti su quattro livelli di modello e un gate del reviewer prima che qualcosa conti come finito. Skill, pattern, test di ripristino.

- **Conoscenza**: sessione → wiki → KB, con l'esame di promozione. Vedi [il workflow KB-driven](docs/workflow-kb-driven.md).
- **Orchestrazione**: un lead, quattro livelli di modello con escalation, 10 specialisti. Vedi [l'orchestrazione](docs/orchestrazione.md).
- **Qualità**: gate del reviewer, review log incrementale, skill di metodo, scanner anti-segreti, test di ripristino. Vedi [il review log](docs/review-log-incrementale.md) e [il disaster recovery](docs/disaster-recovery-conoscenza.md).

> L'auto-memory nativa di Claude Code
> è per-progetto e per-macchina: la lezione pagata su un repo non arriva mai
> agli altri venti. Questo toolkit compila le sessioni in una wiki e promuove
> una pagina alla KB stabile e trasversale solo quando supera l'esame di
> promozione: **usata da 2+ progetti, oppure un gotcha già pagato, oppure uno
> standard dichiarato, e in ogni caso verificata in produzione.**
>
> Gli skills framework come [Superpowers](https://github.com/obra/superpowers), GSD e gstack
> ti dicono *come eseguire* una sessione; questo toolkit si occupa di *cosa resta dopo*.
> **Sono complementari: si installano insieme senza conflitti**. Vedi
> [il confronto aggiornato al 2026](docs/confronto-superpowers.md).

I documenti di approfondimento hanno una versione italiana nativa:

- [docs/orchestrazione.md](docs/orchestrazione.md) — sistema lead + subagent
- [docs/workflow-kb-driven.md](docs/workflow-kb-driven.md) — sistema a 3 livelli sessione → wiki → KB
- [docs/disaster-recovery-conoscenza.md](docs/disaster-recovery-conoscenza.md) — conoscenza ripristinabile al 100%
- [docs/confronto-superpowers.md](docs/confronto-superpowers.md) — confronto con Superpowers/GSD/gstack
- [docs/fonte-unica.md](docs/fonte-unica.md) — dove vive ogni tipo di informazione
- [docs/review-log-incrementale.md](docs/review-log-incrementale.md) — rivedere solo ciò che è cambiato dall'ultima review
- [docs/design-skills.md](docs/design-skills.md#italiano) — le skill di design che consigliamo, da installare dal progetto originale
- [Presentazione interattiva](https://thomascasali.github.io/presentazione-memoteca/) — lo stesso metodo raccontato per gli studenti (italiano e inglese)

### Avvio rapido

Installa Memoteca come plugin di Claude Code. Funziona su Windows, macOS e Linux e non richiede Git Bash. Serve git installato (verifica con `git --version`) e Node 18 o successivo nel PATH (verifica con `node --version`). Node esegue l'hook di avvio: senza, l'hook segnala un errore all'avvio ma la sessione parte normalmente. In Claude Code scrivi:

```
/plugin marketplace add thomascasali/memoteca
/plugin install memoteca@memoteca
```

Il secondo comando apre un pannello. Scegli l'ambito ("Install for you" vale per tutti i progetti) e conferma. Poi riavvia Claude Code.

Se in passato avevi già aggiunto il marketplace di Memoteca, Claude Code tiene la copia vecchia e installa una versione vecchia: prima del comando di installazione scrivi `/plugin marketplace update memoteca`. Per vedere la versione installata apri `/plugin`, scheda Installed.

Con il plugin, all'avvio di ogni sessione un hook riconosce il tipo di progetto (compose, frontend, login social) e inietta le schede di `standards/` pertinenti.

Per controllare: scrivi `/` e cerca `/memoteca:kb-ingest`, oppure scrivi `/agents` e cerca i 14 agenti `memoteca:`.

**Passo successivo: lancia `/memoteca:kb-init`.** Prepara wiki e KB e aggiunge le regole di orchestrazione al tuo `CLAUDE.md` globale. Finché non lo fai, Memoteca te lo ricorda a ogni avvio. Per spegnere il promemoria imposta `MEMOTECA_NO_SETUP_NOTICE=1` nella chiave `env` dei tuoi settings.

Con il plugin i nomi hanno il prefisso `memoteca:`: gli agenti sono `memoteca:reviewer` e `memoteca:quick-worker`, i comandi `/memoteca:kb-ingest`, le skill `memoteca:patterns`. Il lead sceglie gli agenti dalla description, quindi di rado scrivi il nome. Quando lo scrivi (per esempio nella politica di routing del tuo `CLAUDE.md`), usa il nome con prefisso.

**Per aggiornare**: scrivi `/plugin marketplace update memoteca`, poi apri `/plugin`, vai su Installed, scegli memoteca e Update now. Da terminale: `claude plugin update memoteca@memoteca`. Riavvia Claude Code. I marketplace di terzi non si aggiornano da soli, a meno che tu attivi l'auto-update nella scheda Marketplaces.

Se vedi `/kb-ingest` senza il prefisso `memoteca:`, Memoteca è stata installata con lo script (anche quando hai chiesto a Claude di installarla da questo repo): `/plugin` non la aggiorna. Passa al plugin come spiegato in "Passare da install.sh al plugin" qui sotto.

#### In alternativa: lo script di installazione

Lo script copia agenti, pattern, skill e comandi in `~/.claude/` (su Windows in `C:\Users\<tu>\.claude\`). Su Windows va lanciato da Git Bash. I nomi restano senza prefisso (`reviewer`, `/kb-ingest`).

```bash
git clone https://github.com/thomascasali/memoteca.git
cd memoteca
./scripts/install.sh
```

Poi riavvia Claude Code: agenti, pattern e skill sono da subito disponibili.

#### Passare da install.sh al plugin

Hai già lanciato `install.sh`? Togli ciò che ha copiato, poi installa il plugin. Dal clone da cui hai installato:

```bash
bash scripts/install.sh --uninstall
```

Su Windows può impiegare da 15 a 30 secondi e può restare fermo fino a un minuto prima di mostrare la lista: attendi. Elenca cosa rimuove e cosa lascia, e chiede conferma prima di rimuovere (`--yes` salta la domanda). Rimuove solo i file identici a una versione di Memoteca (qualunque release, ignorando i ritorni a capo); un file che hai modificato è segnalato come "modificato da te, lo lascio" e resta, come ogni file tuo. Non tocca mai `settings.json`, `CLAUDE.md`, memorie, progetti, né la tua wiki e la tua KB. Poi, in Claude Code:

```
/plugin marketplace add thomascasali/memoteca
/plugin install memoteca@memoteca
```

Riavvia Claude Code e lancia `/memoteca:kb-init`: prepara wiki e KB (se ci sono già e sono valide non le tocca) e aggiunge le regole di orchestrazione al tuo `CLAUDE.md` globale. Finché non lo fai, Memoteca te lo ricorda a ogni avvio. Per spegnere il promemoria imposta `MEMOTECA_NO_SETUP_NOTICE=1` nella chiave `env` dei tuoi settings.

**Hai già il plugin e vuoi la versione nuova?** `/plugin marketplace update memoteca`, poi `/plugin`, scheda Installed, memoteca, Update now (da terminale: `claude plugin marketplace update memoteca`, poi `claude plugin update memoteca@memoteca`; catalogo e plugin sono due passi separati), poi lancia `/reload-plugins` o apri una nuova sessione. Se risponde "already at the latest version", la release non ha cambiato la versione del plugin.

#### Senza l'opzione di disinstallazione

Usa un metodo solo, non entrambi, altrimenti ogni agente, skill e comando compare due volte. Se preferisci togliere i file a mano invece di usare `--uninstall`, sono questi, quelli che lo script ha copiato:

- `~/.claude/agents/`: i 14 file `quick-worker`, `fast-worker`, `deep-reasoner`, `fable-reasoner`, `backend-dev`, `frontend-dev`, `mobile-dev`, `devops`, `database`, `integrations`, `realtime-dev`, `ci-cd`, `reviewer`, `security` (ognuno `.md`)
- `~/.claude/skills/`: le cartelle `brainstorming-design`, `debugging-sistematico`, `deploy-production-skill`, `educational-presentation-skill`, `flutter-production-skill`, `verifica-prima-di-completare`, `patterns`, `valuta-strumento`, `testi-umani`, `approvazione-telegram`, `claude-in-chrome`, `image-gen`, `allineamento-github-wiki-kb`, `coordinatore-social`
- `~/.claude/commands/`: `kb-init.md`, `kb-ingest.md`, `kb-query.md`, `kb-promote.md`, `kb-lint.md`, `kb-output.md`
- `~/.claude/README-AGENTI.md`, e le cartelle `patterns/` e `workflows/` se contengono solo i file di Memoteca (il plugin porta le sue copie)

`~/.claude` su Windows è `%USERPROFILE%\.claude`. Lascia i file che hai scritto tu.

### (Facoltativo) La tua wiki e la tua KB

Il sistema KB-driven completo usa due cartelle tue e due variabili d'ambiente che le indicano: `LLM_WIKI_PATH` (la tua wiki, la memoria di lavoro) e `KB_PATH` (la tua KB stabile, dove scrive `/kb-promote`). Senza, `/kb-ingest`, `/kb-query`, `/kb-promote` e `/kb-lint` non sanno dove leggere e scrivere.

**Con il plugin basta un comando:**

```
/memoteca:kb-init
```

Propone `~/llm-wiki` e `~/memoteca-kb` (su Windows `C:\Users\<tu>\...`), crea la wiki dal modello incluso nel plugin e una KB vuota con le cartelle che i comandi usano, fa `git init` e un primo commit in entrambe, propone un backup privato su GitHub di entrambe (consigliato: se il disco si rompe non perdi il lavoro; serve la CLI `gh` con il login fatto da te, verifica che i repo siano privati e cerca segreti prima del primo push; se rifiuti, wiki e KB restano solo in locale), e imposta le due variabili nella chiave `env` di `~/.claude/settings.json` e consente le due cartelle in `permissions.additionalDirectories`, dopo averti mostrato il diff (Claude Code ti chiederà il permesso di modificare le proprie impostazioni: è normale). Poi ti mostra il blocco di orchestrazione di `templates/orchestrazione-globale.md` e, se confermi, lo aggiunge in fondo al tuo `CLAUDE.md` globale tra due marcatori in commento HTML (`memoteca:orchestrazione:inizio` e `:fine`). Non sostituisce e non cancella mai ciò che c'è già, e se i marcatori ci sono già non aggiunge niente: si può rilanciare senza rischi. Non sovrascrive mai una cartella non vuota e chiede prima di ogni scrittura fuori dalle due cartelle nuove. Va lanciato in una sessione interattiva: chiede da 4 a 7 conferme (percorsi, identità git se manca, backup su GitHub e nomi dei repo, modifica delle impostazioni, blocco nel `CLAUDE.md`, Codex). Con `codex` (`/memoteca:kb-init codex`) prepara anche Codex CLI, vedi [docs/adattatore-codex.md](docs/adattatore-codex.md). Riavvia Claude Code dopo, per essere sicuro che le variabili siano viste. Poi, a fine di una sessione di lavoro, lancia `/memoteca:kb-ingest nome-progetto`.

**A mano** (chi usa lo script, o preferisce così):

- La wiki: copia `llm-wiki-template/` da un clone del repo, poi `git init`, `git add -A` e un primo commit nella copia. Su un PC con git appena installato imposta prima la tua identità (`git config user.name "Il Tuo Nome"` e `git config user.email "tu@example.com"`, dentro la copia), altrimenti il commit fallisce con "Author identity unknown". `/kb-ingest` e `/kb-promote` ci fanno commit e senza repository non possono. Un remote privato è facoltativo.
- La KB è una copia che ti appartiene: un fork su GitHub, oppure un clone di `thomascasali/memoteca` con un remote tuo (`git remote set-url origin <url-del-tuo-repo>`) o nessuno (`git remote remove origin`). Non usare come `KB_PATH` un clone in cui fai pull degli aggiornamenti di Memoteca: i tuoi commit andrebbero in conflitto con l'originale.
- Le variabili. Windows: `setx LLM_WIKI_PATH "C:\Users\<tu>\llm-wiki"` e `setx KB_PATH "C:\Users\<tu>\memoteca-kb"`, poi un nuovo terminale e riavvio di Claude Code. macOS e Linux: `export LLM_WIKI_PATH=~/llm-wiki` e `export KB_PATH=~/memoteca-kb` nel profilo della shell, poi un nuovo terminale e un riavvio.

**Perché l'italiano**: questo toolkit è costruito anche per i miei studenti,
l'Italia ha poche risorse native su questi temi. La documentazione core nasce
in italiano e viene tradotta in inglese, non viceversa.

Per tutto il resto (cosa fa il toolkit, quick start, filosofia, struttura del
repo, come contribuire, licenza) vedi la sezione inglese qui sopra: è la
stessa identica cosa, solo in un'altra lingua.
