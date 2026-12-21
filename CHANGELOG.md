# Changelog

## [0.9.2] - 2026-12-21

`/memoteca:kb-init` now offers a private GitHub backup of the wiki and the KB, because until now both lived only on one disk.

### Added
- `/memoteca:kb-init` step 7 (new, right after the first commit): asks "Do you want a private GitHub backup of wiki and KB?" (recommended, but only on an explicit yes). It checks `gh --version` and `gh auth status` (if `gh` is missing it gives the install link and skips only this step; login is always done by the user, never by Claude), proposes repo names and asks before touching an existing repo, creates the repos with `gh repo create <name> --private --source <folder> --remote origin`, checks that the visibility is `PRIVATE`, runs `scripts/lib/secret-scan.sh` on the folder before pushing (on a finding: no push, files and lines listed without the value), then `git push -u origin <branch>`. It warns that private still means data on GitHub. Idempotent: a folder that already has `origin` is skipped. If you decline, the final summary says wiki and KB are local only, with no backup, and how to enable it later (rerun `/memoteca:kb-init`).
- The final summary of `/memoteca:kb-init` points to `kb-commit.sh` of the `allineamento-github-wiki-kb` skill for later commits.
- `skills/allineamento-github-wiki-kb/scripts/kb-commit.sh`: when the scan command starts with `bash` and the `bash` in the PATH is older than 4 (macOS), it uses `/opt/homebrew/bin/bash` or `/usr/local/bin/bash`, as the private KB copy already did.
- `skills/coordinatore-social/SKILL.md`: section "Quattro criteri per ogni contenuto" (a reason to save it, one easy action, say the limit, same theme more than once).

### Changed
- `/memoteca:kb-init`: the steps after the first commit are renumbered (variables 8, orchestration 9, Codex 10, summary 11) and the old "a remote only if you ask" sentence in the Git step is gone.
- README (English and Italian), `docs/kb-driven-workflow.md`, `docs/workflow-kb-driven.md`, `llms.txt`, `TESTING-GUIDE.md`: the optional private backup.
- `.claude-plugin/plugin.json`: version 0.9.2.

## [0.9.1] - 2026-12-18

Installing the plugin did not tell you to set up the wiki, the KB and the orchestration rules. Now Memoteca reminds you, and `/memoteca:kb-init` does it.

### Added
- Setup notice in `scripts/session-start.mjs` (SessionStart hook): if `LLM_WIKI_PATH` or `KB_PATH` are missing or point to folders that do not exist (looked up in the process environment, then in the `env` key of `settings.json`, whose content is never printed), or the global `CLAUDE.md` has no orchestration block, the context gets a short line asking the assistant to tell the user to run `/memoteca:kb-init`. Nothing extra when all is set. It never throws. `MEMOTECA_NO_SETUP_NOTICE=1` turns it off. 8 new tests in `scripts/test/plugin/session-start.test.mjs`.
- `/memoteca:kb-init` step 8: shows and, on confirmation, appends the orchestration block to the end of the global `CLAUDE.md` between `memoteca:orchestrazione:inizio` and `:fine` markers. It never replaces or deletes existing content, adds nothing if the markers are there, and asks if hand-written orchestration rules already exist.
- `templates/orchestrazione-globale.md`: the text of that block, with `<KB_DIR>` and `<WIKI_DIR>` placeholders.

### Changed
- README (English and Italian), `llms.txt`, `TESTING-GUIDE.md`, `docs/kb-driven-workflow.md`, `docs/workflow-kb-driven.md`, `CONTRIBUTING.md`: after installing, run `/memoteca:kb-init`; the bash 4 requirement of the secret scanner is documented.
- `.claude-plugin/plugin.json`: version 0.9.1.

### Fixed
- `scripts/lib/secret-scan.sh` now stops with a clear message on bash older than 4 (macOS ships 3.2; `brew install bash`) instead of failing in obscure ways.

## [0.9.0] - 2026-12-16

A skill to run the social side of a project: an editorial calendar kept in the repo, approval you cannot skip, and interchangeable ways to publish. Ported by hand from a private KB and generalized.

### Added
- `skills/coordinatore-social/`: calendar for posts, carousels, reels and stories of one or more projects. One file per post in `docs/social/uscite/` of the project repo is the single source of state; the overview is generated, never saved. Includes a launch plan for an app (T-3 weeks to T+4), resuming a dormant page (read-only audit first), who does what in production, weekly batch approval, measurement with free data only, and a budget proposal that is never spent without an explicit yes.
- `skills/coordinatore-social/scripts/calendario.py` (Python standard library only): `vista`, `lotto` (HTML preview of the batch), `approva`, `controlla`, `imposta`, `impronta`. Approval is recorded against a sha256 fingerprint of destination, text blocks and asset bytes: change a comma, an image or the account and the OK lapses and scheduling is refused. Only `approva` can write the `approvato` field, state transitions are enforced by a table, near-miss text fences and duplicate keys are errors. 62 tests in `skills/coordinatore-social/tests/` (`python -m pytest -q skills/coordinatore-social/tests`).
- Backends named `browser-nativo`, `browser-diretto` (Claude in Chrome on a dedicated browser chosen by `deviceId`, see `claude-in-chrome`), `telefono` (you publish from the phone, the agent keeps the record) and `postiz` (self-hosted, public API at `/api/public/v1`, `Authorization` header without `Bearer`, multipart media upload, posts with `type` set to `schedule`, known issues [#2557](https://github.com/gitroomhq/postiz-app/issues/2557) and [#2554](https://github.com/gitroomhq/postiz-app/issues/2554)). `postiz` is known but disabled: `BACKEND_ABILITATI` in the script, or the `CALENDARIO_BACKEND_ABILITATI` environment variable, enables it after a 24-hour trial (a reel and a story scheduled 24 hours ahead come out once, on time).
- Batch approval in two ways: in chat, or on Telegram with `approvazione-telegram` (one message per post, media sent before the buttons, the OK bound to the sha256 of text plus media, long texts split and never truncated, a social bot separate from the technical one). The skill says plainly that `chiedi_ok.py` covers text and buttons only.
- Short browser gotchas: the 10 MB `file_upload` limit and the ffmpeg recipe, contenteditable editors, Meta Business Suite story link sticker (it lands in the centre: design stories with a free centre) and Draft.js captions.
- Outreach as part of every content family: a `diffusione` post format (one per family: tags, Collab invites, messages to chosen people, posts in other people's groups, useful comments, resharing on your own channels), the template `modelli/diffusione.md`, and a `SENZA DIFFUSIONE` warning in `calendario.py vista` when a family has content but no outreach card. No automated likes, follows or bulk direct messages.
- Templates `modelli/brief.md`, `modelli/uscita.md` and `modelli/diffusione.md`.
- Skills go from 13 to 14 (README, `TESTING-GUIDE.md`, `scripts/install.sh`, `llms.txt`, `scripts/lib/install-manifest.txt`).

### Changed
- `.claude-plugin/plugin.json`: version 0.9.0.

## [0.8.1] - 2026-12-15

Gaps found while writing an install-from-zero card for an outside person on Windows.

### Added
- `commands/kb-init.md` (`/memoteca:kb-init [codex]`): with the plugin alone, prepares your wiki and KB. Proposes `~/llm-wiki` and `~/memoteca-kb`, never overwrites a non-empty folder (an already valid one is left as it is, so it is safe to rerun), copies the wiki template, creates an empty KB with the folders the commands use (`patterns/`, `project-memories/`, `knowledge-base/`), runs `git init` and a first commit in both, and merges `LLM_WIKI_PATH` and `KB_PATH` into the `env` key of `~/.claude/settings.json` after showing the diff. With `codex` it also appends to `~/.codex/AGENTS.md` and copies the two skills. It asks before every write outside the two new folders, edits the settings with Claude Code's own Edit/Write tool (which asks the user's permission) and also allows the two folders in `permissions.additionalDirectories`. The template is looked up at `${CLAUDE_PLUGIN_ROOT}`, then in the current folder, then in the plugin cache under `~/.claude/plugins/`, because the Claude Code documentation is inconsistent on whether `${CLAUDE_PLUGIN_ROOT}` is expanded in command bodies.
- `scripts/install.sh --uninstall [--yes]` (logic in `scripts/lib/uninstall.sh`): for people moving from the install script to the plugin. It reads `scripts/lib/install-manifest.txt`, the explicit list of every path any release of `install.sh` could copy into `~/.claude` (agents, `README-AGENTI.md`, patterns, workflows, skills file by file, commands, renamed or removed ones included; regenerate with `scripts/lib/gen-install-manifest.sh`). A file is removed only if it is identical to a Memoteca version: the current one, or in a git clone any tag (line endings ignored, since a Windows clone copies CRLF); an edited file is reported as "modificato da te, lo lascio" and stays. It prints a numbered list, asks (or `--yes`), removes by exact path with `rm -f --`, and removes folders only with `rmdir` when they end up empty. It never touches `settings.json`, `CLAUDE.md`, memories, projects, your wiki or your KB. Test: `scripts/test/uninstall.test.sh` (12 checks, temporary home: install, edit a file, add a foreign file, uninstall with `--yes`, only the edited and the foreign file remain; an older-tag file is recognised; the manifest covers what `install.sh` installs from HEAD).
- README (English and Italian): "Switching from the install script to the plugin" with the uninstall, the `/plugin` commands, `/memoteca:kb-init`, and how to update an already installed plugin (`marketplace update` and `plugin update` are two steps; `/reload-plugins` or a new session after).
- Commands go from 5 to 6 (README, `llms.txt`, `TESTING-GUIDE.md`, `scripts/install.sh`, workflow docs).

### Changed
- README (English and Italian), installation: the main path is now the plugin plus `/memoteca:kb-init`; the by-hand steps stay as a shorter alternative. New section "Your wiki and your KB". It explains `LLM_WIKI_PATH` (your wiki) and `KB_PATH` (your stable KB), that the KB is your own copy of the repo (a fork, or a clone with its own remote or none) and never a clone you pull updates into, how to set the variables (`setx` plus a new terminal and a restart of Claude Code on Windows, `export` in the shell profile on macOS and Linux), and that the wiki copy needs `git init` and a first commit because `/kb-ingest` and `/kb-promote` commit in it (a private remote is optional).
- `commands/kb-ingest.md`: when it runs in the session where the work was done, the current conversation is also a source (what was decided, what was solved, what is open), not only `git log` and status files. The quick routes `/kb-ingest lesson "<description>"` and `/kb-ingest decision "<title>"` are documented. The handoff case says its source is the notes, not the conversation.
- `docs/codex.md` and `docs/adattatore-codex.md`: how to start the skills (implicitly, in words, or with `$name`; only the first two were verified), append to an existing global `AGENTS.md` instead of replacing it, add only the `[windows]` section to an existing `config.toml` and how to recognise "blocked by policy", first launch in a repository, skills seen from the next session (deduced).
- `.claude-plugin/plugin.json`: version 0.8.1.

## [0.8.0] - 2026-12-15

An experimental adapter so Codex CLI can read the same KB and wiki, based on one real cross-tool trial.

### Added
- `adapters/codex/`: `AGENTS.md` (global instructions template with `<KB_DIR>` and `<WIKI_DIR>`, KB and wiki read-only for Codex, lessons in `docs/kb-handoff/`), two skills (`kb-query`, `kb-handoff`) to copy into `~/.agents/skills/` or `<repo>/.agents/skills/`, and `config.toml.example` (one commented Windows setting). The plugin does not load this folder.
- `docs/codex.md` and `docs/adattatore-codex.md`: what the adapter is, what was tried (15 December 2026, one Windows 11 machine, Codex CLI 0.177.4, both directions), what was not (subagents, hooks, macOS, Linux, other versions), install, how lessons travel, a Claude Code to Codex table taken from the Codex documentation, Windows gotchas. Linked from the READMEs and `llms.txt`.
- `commands/kb-ingest.md`: `/kb-ingest handoff` reads `docs/kb-handoff/*.md` of the current project, integrates each note following its "Where it goes" section, refuses secrets, commits only the touched files, then removes the consolidated notes.

### Changed
- README, "Does this only work with Claude Code?": reports the cross-tool trial with Codex CLI and links `docs/codex.md`. The repo structure lists `adapters/`.
- `docs/single-source-of-truth.md`, `docs/fonte-unica.md` and `skills/allineamento-github-wiki-kb`: they said `/kb-ingest` does not read `docs/kb-handoff/`; they now point to `/kb-ingest handoff`.
- `.claude-plugin/plugin.json`: version 0.8.0.

## [0.7.0] - 2026-12-14

Standards that arrive by themselves when a session starts, and one rule for slides.

### Added
- `hooks/hooks.json` and `scripts/session-start.mjs`: a `SessionStart` hook (plugin only, not `install.sh`) that looks at the project folder (two levels deep, no network, no git) and injects, as `additionalContext` under "Standard del progetto", only the cards whose markers are present. It reads at most 40 folders, spends at most 150 ms scanning, caps the text at 8000 characters (cards that do not fit are named in one line), and on any error exits 0 without output: it never fails a session.
- `standards/`: the rules that decide which standard applies live in the frontmatter of each card (`quando:` with `file:`, `dir:` and `contains:FILE:REGEX` markers), not in the code. Three example cards: temporary containers and volumes, UI contrast, login with Google and Apple. `standards/README.md` documents the format. Your own cards: a folder in the same format, pointed to by `MEMOTECA_STANDARDS_DIR`; a card with the same `id` replaces the bundled one.
- `scripts/test/plugin/session-start.test.mjs`: 23 node tests (`node --test scripts/test/plugin/session-start.test.mjs`) on temporary projects, subprocess per scenario: markers, glob, depth 2, heavy folders skipped, `contains:` limited to 100 KB, custom cards, size cap, stdin missing or never closed, invalid cwd, speed.
- Node 18 or newer in the PATH is a prerequisite of the plugin (README, `TESTING-GUIDE.md`): without it the hook reports an error at startup and the session goes on. The hook leaves with `process.exitCode`, not `process.exit()`, so a pipe is never cut. `contrasto-ui` no longer fires on `dir:client` or `index.html` alone, `login-social` looks for `passport-google`/`passport-apple` and not bare `passport`, file names match case-insensitively.

### Changed
- `skills/educational-presentation-skill`: new mandatory rule "slides fill the screen". Container width in proportion to the window (`min(92vw, 160rem)`) and not a fixed rem/px cap, base font that scales (`clamp(16px, 0.45vw + 10px, 26px)`), reading width in `ch` only on prose blocks, full-height slides, and a check with screenshots at 390, 1280, 1920 and 2560 px before delivering. The "Responsive con clamp()" principle now says `clamp()` and `vw`.
- `.gitattributes`: `*.mjs` and `standards/*.md` with LF.
- `.claude-plugin/plugin.json`: version 0.7.0 (`marketplace.json` carries no version). README (structure and a new section), `TESTING-GUIDE.md`, `scripts/install.sh` and `llms.txt` describe the hook. Agents stay 14, skills stay 13.

## [0.6.0] - 2026-12-12

One agent and six skills from the author's private knowledge base, generalized for public use.

### Added
- `agents/fable-reasoner.md`: fourth model level, above Opus. Used only when the lead asks: a relaunch when `deep-reasoner` comes back incomplete or wrong, or an independent second opinion before a hard-to-undo action. Never a first attempt. `deep-reasoner` now points to it as its relaunch. `docs/orchestration.md`, `docs/orchestrazione.md`, `docs/README-AGENTI.md`, `workflows/common-tasks.md` and the README describe the new level. Agents go from 13 to 14.
- `skills/valuta-strumento`: a fixed schema to judge an external repo, skill, plugin or service before adopting it (who, license, what it installs, duplicates, recommendation). The register of evaluations is a file of your choice in your wiki.
- `skills/testi-umani`: removes the habits that make prose sound machine-written, with `check.py` (standard library only) that flags invisible characters, em dashes, chatbot vocabulary and formulaic constructions. The author's tone and approved sentences are left to your own `CLAUDE.md`. Rules 1-4 and 6-8 derive from [stop-slop](https://github.com/hardikpandya/stop-slop) by Hardik Pandya (MIT), credited in the skill, the README and `LICENSE`.
- `skills/approvazione-telegram`: an unattended agent asks for an OK on Telegram before an irreversible action. How to create the bot, where to keep token and chat id, the request, buttons and timeout flow, security rules and their limit. `chiedi_ok.py` is a minimal example, standard library only.
- `skills/claude-in-chrome`: with the extension on several browsers or profiles, pick the browser by `deviceId` and never by the "Browser N" name, keep your own table of browsers, what to do when the extension does not answer, when to prefer the built-in browser.
- `skills/image-gen`: AI image generation (logos, icons, hero images, store backgrounds, slide illustrations) with the free flow first: a quote, a mockup, then a prompt to paste into a chat app. A paid API call (Gemini, OpenAI, Recraft) happens only on explicit request and after the user approves the quote. Keys live in environment variables or a personal `.env` outside the repo, never in the skill. Python scripts with tests: 87 pass without network when run with their dependencies (`uv run --no-project --with pytest --with google-genai --with httpx python -m pytest` from `skills/image-gen`).
- `skills/allineamento-github-wiki-kb`: keeps the project repo, the wiki and the KB aligned. A map of where each piece of information goes, the cycle from work to handoff or ingest to a targeted commit, the checks before every push (unknown outgoing commits, files left out, never `git add -A` on a KB, lock), the single control session rule, and the review log update. It points to `docs/single-source-of-truth.md` and `docs/incremental-review-log.md` instead of repeating them.
- `skills/allineamento-github-wiki-kb/scripts/kb-commit.sh`: commit and push only the paths you name, with a lock, an optional secret scan, `fetch` plus `merge --ff-only`, a refusal of cloud sessions on `main`, and a block when `origin/<branch>..HEAD` holds a commit with an unknown prefix. Never stash, never `reset --hard`. Test: `scripts/test/kb-commit.test.sh`, on temporary repositories (a bare remote and two clones).
- `docs/design-skills.md`: for UI, design systems, branding, banners and slides we recommend [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (MIT), installed from the original project and not redistributed, with the install commands from its README. Linked from the READMEs and `llms.txt`.
- Skills go from 7 to 13. `scripts/install.sh`, `TESTING-GUIDE.md` and the READMEs say so.

### Changed
- `.claude-plugin/plugin.json` and `marketplace.json`: version 0.6.0, description with 14 subagents on four model levels.

## [0.5.0] - 2026-12-09

Memoteca installs as a Claude Code plugin, and the project is renamed. The repository moved to thomascasali/memoteca; GitHub redirects the old URLs.

### Plugin
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: the repo root is the plugin (`source: "./"`), so agents, skills and commands stay where they were. Install with `/plugin marketplace add thomascasali/memoteca` and `/plugin install memoteca@memoteca`. Works on Windows, macOS and Linux, no Git Bash needed.
- Names carry the `memoteca:` prefix when installed as a plugin: agents `memoteca:reviewer`, commands `/memoteca:kb-ingest`, skills `memoteca:patterns`. With `scripts/install.sh` they stay unprefixed. `docs/orchestration.md`, `docs/orchestrazione.md` and `docs/README-AGENTI.md` say so.
- New skill `skills/patterns`: gives agents the path to `patterns/` and `workflows/` with `${CLAUDE_SKILL_DIR}`, which works from the plugin and from `~/.claude/skills/`. `agents/backend-dev.md` and `agents/realtime-dev.md` point to it instead of `~/.claude/patterns/`.
- `agents/README-AGENTI.md` moved to `docs/README-AGENTI.md`: a file in `agents/` is read as an agent. `scripts/install.sh`, `scripts/restore.sh` and `scripts/restore-test.sh` follow; `install.sh` still copies it to `~/.claude/README-AGENTI.md`.
- README and `TESTING-GUIDE.md`: the plugin is the main installation (with update steps and what to remove if you used the script first); `scripts/install.sh` is the alternative and on Windows it runs from Git Bash. The wiki template needs a clone of the repo, with PowerShell steps for Windows.
- To update an installed plugin: `/plugin marketplace update memoteca`, then Update now in `/plugin`, or `claude plugin update memoteca@memoteca`. The plugin has a fixed `version`, so a change reaches users only when the version is raised.

- `LICENSE`: third-party credits written as standard copyright lines, so GitHub recognises the license as MIT (it showed "Other"). The terms do not change.
- README: the problem Memoteca solves now comes first, in one sentence.

### Fixed
- `agents/database.md`, `agents/realtime-dev.md`, `skills/educational-presentation-skill/SKILL.md`: the `description` contained `: ` without quotes, which is not valid YAML. Claude Code skipped the two agents (11 of 13 loaded) and showed the skill without its description, so it would not trigger on its own. The values are now in double quotes. Reported by a student installing on Windows 11.

### Added
- `scripts/lib/frontmatter-lint.sh`: checks the frontmatter of agents, commands and skills (unquoted `: `, ` #`, tabs, missing closing `---`). Bash and awk only, no Python. `.githooks/pre-commit` runs it on staged files. Tests: `scripts/test/frontmatter-lint.test.sh`.

## [0.4.1] - 2026-11-05

Fix for a false clean in the secret scanner.

### Fixed
- The scanner skipped any file whose extension was in the binary list (`.doc`, `.pdf`, `.png`, `.db` and similar),
  even a plain text file, so a secret in it was not found. A file without NUL bytes, up to 10 MB, is now always
  scanned, whatever its extension. The extension list only applies to a file that really contains NUL bytes and has no
  UTF-16/UTF-32 BOM; a certain binary signature on a file with NUL still skips it, with a warning.
- Known limit: a file with NUL bytes, no BOM and an extension in the list is skipped without a warning, even if it holds a secret.
- Tests: the extension case is inverted (a text file with a listed extension and a fake key is now reported), the NUL
  cases are added (skipped), plus a UTF-16 file with BOM and a listed extension (scanned).
- Tests passed on Git Bash for Windows and on Ubuntu 22.04 in WSL, not on macOS.

## [0.4.0] - 2026-11-05

Three model tiers, a promotion rule that matches how the toolkit is actually run,
two new guides, and a round of text corrections.

### Agents
- New `quick-worker` (Haiku), the default for small, closed jobs that a test or a command can prove.
  The pool is now 13 subagents (3 orchestrators and 10 specialists); every count in the docs was updated.
- `fast-worker` (Sonnet) is redefined: unknown causes, choices between approaches that matter, wide changes
  across files and tests, and the relaunch when Haiku comes back incomplete, with its work attached.
- `deep-reasoner` (Opus) now covers design, plans and a second opinion before hard-to-undo actions, and is
  the relaunch when Sonnet fails.
- `docs/orchestration.md`, `docs/orchestrazione.md`, `agents/README-AGENTI.md`, `workflows/common-tasks.md`
  and the README describe the three tiers and when to move up.
- `ci-cd` and `mobile-dev`: the release flow is GitHub Actions triggered by a tag. Android runs on a hosted
  `ubuntu-latest` runner with `subosito/flutter-action`; only iOS needs macOS, with `macos-latest` as the
  default and a self-hosted runner as an alternative (never on public repos). The example workflow has a
  `quality` job that both builds need, reads `.flutter-version` into `$GITHUB_ENV` for `flutter-action`,
  signs Android from secrets, and uses a non-bare Android build number, a completed closed-test release
  (`status: draft` for apps still in draft, plus `releaseName`), secrets passed through `env:`, a temporary
  keychain with a signing lock and an `if: always()` cleanup. The workflow was not run: its YAML blocks were only
  parsed. Codemagic stays as an alternative.
- `integrations`: Telegram and Gemini examples are generic; the project-specific example was removed.

### Promotion rule
- The old fixed threshold (seen on 2+ projects, 2+ sessions, verified in production) is replaced by the rule the
  author actually applies, called the promotion exam: at least one of "used by 2+ projects", "a gotcha already
  paid for that would cost an hour or more to hit again", "a declared standard", and in every case verified in
  production or on a real device. Updated in the README, `llms.txt`, `/kb-promote`, `/kb-lint`, `/kb-ingest`,
  the KB-driven workflow docs and the wiki template schema.

### New guides
- `docs/single-source-of-truth.md` and `docs/fonte-unica.md`: which kind of information lives where, and what
  the other places may hold.
- `docs/incremental-review-log.md` and `docs/review-log-incrementale.md`: review only `git diff <last-sha>..HEAD`,
  with a review log kept in the project memory. `project-memories/_template.md` and the example gain a
  "Review log" section; the `project-memories` README and example now keep project state as a link to the wiki page.

### Texts
- Positioning is "knowledge that crosses your projects" and "shared knowledge layer" everywhere; the
  older wording for the toolkit's category is gone, as is the claim about what survives between sessions
  in the README problem list.
- Dated or boasting claims removed (running since a given month, number of projects, "proven on", "years of").
- Named production sites removed from the README; "new" version markers removed.
- Skills: `docker compose up` only on local or staging in `verifica-prima-di-completare`; a red command in
  `debugging-sistematico`, tests that count in `verifica-prima-di-completare`, a recommended answer in
  `brainstorming-design` (ideas adapted from mattpocock/skills, MIT).
- `LICENSE` header updated with the author's name and the Superpowers note.

### Scripts
- Secret scanner `scripts/lib/secret-scan.sh`, with an example pre-commit hook.
- Restore test `scripts/restore-test.sh` and restore script `scripts/restore.sh`.
- The scanner reads files with a NUL byte anywhere on two raw copies, one without the NUL bytes (ASCII text in UTF-16 or
  UTF-32) and one with spaces in their place. With a UTF-16 or UTF-32 BOM it also decodes with `iconv`, and without `iconv`
  the scan stops with exit 2. Rules compare bytes (`LC_ALL=C`), so a Latin-1 byte next to a key still counts as a boundary.
  It treats file and folder names as plain data (`:`, a leading `-`, `$(...)`), follows a symlink given as an argument,
  and tolerates CR line endings and a missing final newline in the scope and allowlist files.
  `wiki/projects/**` and `raw/**` get the prose password rule, also in scans outside a git repository.
  Known limit: an allowlist entry for the first line of a file with a BOM may not match the raw copy, so the file is still
  reported. This gives a false positive, never a false clean; later lines can still be allowlisted.
- Scanner arguments go to `grep` in batches, so a large tree no longer fails with "Argument list too long".
  A failing `find` or `grep`, a path that does not exist (even one among others) or a copy that cannot be written gives
  exit 2 and never a clean result. An existing argument that yields no file read gives a warning.
- Skipped without reading: more binary extensions, case-insensitive (`.jar`, `.wasm`, `.docx` and similar), and, with a
  warning, files with NUL bytes that start with a certain binary signature. A secret inside those files is not found.
  (Corrected in 0.4.1: the extension alone no longer skips a file, see above.)
- `--staged` skips gitlinks (submodules) and also scans type changes. The `gitleaks` report stays in the scanner's work folder,
  which is now removed on HUP, INT and TERM too.
- Tests passed on Git Bash for Windows and on Ubuntu 22.04 in WSL, not on macOS.
- New `.gitattributes` forces LF on `*.sh`, `.githooks/*`, `scripts/lib/*.txt` and `.secret-allowlist*`, so a clone
  with `core.autocrlf=true` keeps working.
- `scripts/backup.sh` stops with a clear message when the target is not a git repository, no longer suggests
  `git add -A`, and points to the secret scanner before the commit.
- CONTRIBUTING has a section on the secret scanner and the pre-commit hook.

## [0.3.2] - 2026-08-26

Repositioning release, no functional changes to commands or agents.

- README, llms.txt and docs now lead with the cross-project angle: Claude
  Code's native auto-memory is per-project and per-machine; this toolkit is
  the layer above it. An earlier claim in the README about what survives
  between sessions was inaccurate and has been removed everywhere.
- `patterns/critical-patterns.md` (30 mixed-quality items, Italian) split
  into `patterns/patterns.md` (16 general patterns, English) and
  `patterns/field-notes-it.md` (the author's own conventions, Italian,
  clearly labeled). Old links to critical-patterns.md no longer resolve.
- install.sh removes the stale `critical-patterns.md` from `~/.claude/patterns/`
  on upgrade.
- README prose cleanup (long dashes, wording that read as machine-written), a link to the interactive
  presentation, and references to earlier internal versions removed.

## [0.3.1] - 2026-08-13

Initial public release.

- Wiki to KB knowledge pipeline with the five `/kb-*` commands and the wiki template.
- 12 orchestrated subagents with valid YAML frontmatter, 6 methodological skills.
- 30 production patterns (split into general and personal files in 0.3.2).
- Documentation in English and Italian.

## Earlier history (before the public release)

## v0.3 — 2026-08-03

### 🌍 English front door
- English is now the primary language: README flipped (EN main; compact Italian section linking the 4 native Italian docs), 4 core docs translated (orchestration, kb-driven workflow, knowledge disaster recovery, 2026 comparison) with cross-links both ways.
- Italian remains first-class: native docs, didactic material, and the reason this project exists.
- Agent/skill content still Italian — EN translations are the most-wanted contribution.

## v0.2.1 — 2026-08-02

### Riposizionamento
- **README**: il toolkit si presenta ora per quello che lo distingue, la pipeline di
  conoscenza wiki→KB (tradizione Karpathy) con promozione a maturità, con
  agenti/pattern/skill come dotazione. Le raccolte di agenti si sono commoditizzate
  nel 2026; la pipeline di conoscenza con promozione a maturità no.
- **Confronto aggiornato al panorama 2026** (`docs/confronto-superpowers.md`): Superpowers
  ~265k ⭐ e attivissimo, categoria dominata da Superpowers/GSD/gstack ("gstack pensa,
  GSD stabilizza, Superpowers esegue"). Posizionamento esplicito: **complementari, non
  alternativi** — loro il metodo di esecuzione, noi il livello di conoscenza condiviso.

## v0.2 — 2026-07-20

La release "il sistema ora funziona davvero".

### 🚨 Fix critico
- **Gli agenti della v0.1 non venivano MAI orchestrati automaticamente**: erano documenti
  senza frontmatter YAML, quindi invisibili a Claude Code. Tutti i 12 agenti ora hanno
  frontmatter valido (`name`/`description`/`model`) e vengono registrati e auto-selezionati
  dal lead. Se usavi la v0.1: reinstalla con `./scripts/install.sh`.

### ✨ Nuovo
- **Sistema di orchestrazione lead + subagent** (`docs/orchestrazione.md`): delega piatta,
  description come criterio di selezione, gate obbligatorio su `reviewer`, gerarchia delle
  leve, standing policy in CLAUDE.md — con la storia vera del frontmatter corrotto.
- **2 agenti orchestratori**: `deep-reasoner` (Opus) e `fast-worker` (Sonnet).
- **Model tier per agente**: esecutori su Sonnet, `reviewer`/`security` su Opus.
- **8 pattern nuovi** (#23–30): multi-tenant single-DB, SSO interno/IdP, sync-selector
  catch-22, page-speed a cache fredda, git/deploy su VPS instabile, firma FEA-OTP per
  esterni senza account, web push FCM HTTP v1 senza SDK, webhook di pagamento idempotenti.
- **Disaster recovery della conoscenza** (`docs/disaster-recovery-conoscenza.md`):
  il principio "2 repo privati + segreti solo nel vault = macchina dev ricostruibile".
- **Censimento retroattivo da transcript** (in `docs/workflow-kb-driven.md`): come
  recuperare mesi di sessioni mai ingerite leggendo i `.jsonl` locali con agenti in parallelo.

### 🔧 Migliorato
- README-AGENTI con sezione orchestrazione; install script allineato ai 12 agenti.
- Anti-pattern nuovo nel workflow KB: "wiki solo in locale" (dalle un remote privato).

## v0.1 — 2026-05

- Release iniziale: 10 agenti-documento, 22 pattern critici, 6 skill metodologiche,
  5 comandi `/kb-*`, template LLM wiki, guide (filosofia, workflow KB-driven,
  confronto Superpowers).
