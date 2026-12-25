# Memoteca, directory edition

A way of working with AI agents in Claude Code: sessions are compiled into a wiki, what proves useful is promoted to a stable knowledge base, and a lead hands work to subagents with a reviewer pass at the end. This edition is a reduced, text only build of [Memoteca](https://github.com/thomascasali/memoteca), made for the Claude plugin directory. Most of the content is in Italian.

Version {{VERSION}}. The files in this folder are generated from the main repository.

## What is inside

- {{AGENTS}} subagents, on four model tiers
- {{SKILLS}} skills
- {{COMMANDS}} commands: `/{{NAME}}:kb-init`, `kb-ingest`, `kb-query`, `kb-promote`, `kb-lint`, `kb-output`
- {{PATTERNS}} production patterns, personal field notes, a task workflow file
- the wiki template and an orchestration block that `kb-init` shows you, to paste into your global instructions if you want

Start with `/{{NAME}}:kb-init`.

## What is not here

Compared to the full edition, this one has no scripts and no hooks, so it lacks:

- the session start hook (setup reminder and per project standards) and the standards it injects
- the secret scanner and the safe commit script
- the private GitHub backup step of `kb-init`
- the Codex CLI adapter
- the skills for image generation, Telegram approval and the social media calendar
- the script installer, the backup and restore scripts and the long documentation

The secret check before a commit and the writing check in this edition are done by Claude reading the text. They are less reliable than the scripts.

The full edition is described at <https://github.com/thomascasali/memoteca>. It declares the same commands, agents and skills as this one.

## What it writes on your disk

- `kb-init` creates two folders, a wiki and a knowledge base, each a local git repository, after you confirm the paths. It may set a git name and email inside those two folders if you have none.
- `kb-init` does not write to your `settings.json`, your global `CLAUDE.md`, your shell profile or your environment variables. It shows two optional texts (the variables `LLM_WIKI_PATH` and `KB_PATH` with the two folders in `permissions.additionalDirectories`, and an orchestration block) and says which file each one goes in. You paste them yourself, or not: without them the `kb-*` commands ask for the paths.
- `kb-ingest handoff`, run from a project repository, merges the notes in `docs/kb-handoff/` into the wiki and the knowledge base, then lists them and asks before deleting them. It warns about notes that git does not track, which cannot be recovered, and may commit the removal in the project repository.
- The other commands write into the wiki and the knowledge base. The agents and skills work on your project files when you ask them to, under the permission settings of your Claude Code.

## What can leave your machine

The plugin contains no executable code, no MCP server and no telemetry, and has no server of its own. It is Markdown, JSON and an icon. The Markdown includes commands and code that Claude may run or write while doing a task you asked for, and some of them reach external services:

- git `fetch` and `push` to the remotes of your repositories (alignment skill, deployment skill, several agents, `kb-ingest` on a project repository). The alignment and deployment skills, the CI and DevOps agents, `kb-ingest`, the task workflow and the field notes tell Claude to propose a push and wait for your yes. Deployments, database migrations and commands that change a server are proposed too, with a separate yes. With the example CI workflows, a single push to `main` starts the deployment (in the Laravel example, the database migrations too): Claude tells you so before asking for your yes.
- `gh api` read calls to GitHub and reading web pages (skill that evaluates external tools)
- `ssh` and `curl` to your own servers and APIs (deployment skill; DevOps, database, reviewer and CI agents)
- your own Chrome profile with its logins, if you have the Claude in Chrome extension (skill for that extension)
- package downloads from public registries (npm, Flutter, Composer), in examples and in work done by the agents, a clone of the Flutter repository from GitHub in the CI example, and app builds sent to the stores (CI and mobile material)
- examples for third party services: Stripe, SumUp, Gmail SMTP, Resend, Google Sheets, Google and Apple sign in, Firebase, Telegram, Gemini, Pusher, Codemagic, Let's Encrypt, AWS SES, Google Drive, Google's public STUN servers (in the WebRTC example), CocoaPods and Docker image registries (agents and skills for backend, integrations, mobile and deployment)
- HTML lessons produced by the presentation skill load libraries and fonts from public CDNs (unpkg, Google Fonts), and its example workflow publishes to GitHub Pages

The agents do not restrict their tools, so they can use whatever your session allows. What goes to the model is handled by Claude Code under your own account.

The folders that `kb-init` creates have no git remote: they stay on your disk, without backup. Folders that already exist keep their remotes, and the alignment skill proposes a push to them.

The same information, with what is stored and for how long, is in the [privacy policy](PRIVACY.md).

## Italiano

Edizione ridotta, solo testo, di Memoteca per la directory dei plugin di Claude: {{AGENTS}} subagent, {{SKILLS}} skill, {{COMMANDS}} comandi, {{PATTERNS}} pattern e il modello della wiki. Non ci sono script né hook, quindi mancano l'avviso all'avvio, gli standard per contesto, lo scanner dei segreti, il backup su GitHub, l'adattatore per Codex e le skill per immagini, approvazione via Telegram e calendario social.

`/{{NAME}}:kb-init` crea wiki e KB in due cartelle che confermi tu e non scrive altrove: mostra il testo facoltativo per `settings.json` e per il `CLAUDE.md` globale, che incolli tu se vuoi. Wiki e KB restano solo in locale. L'edizione completa è descritta su <https://github.com/thomascasali/memoteca> e dichiara gli stessi comandi, agenti e skill.

## License

MIT, see `LICENSE`.
