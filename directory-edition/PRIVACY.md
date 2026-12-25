# Privacy policy of Memoteca, directory edition

Last updated: 24 December 2026. It covers the Memoteca plugin distributed through the Claude plugin directory (the `directory-edition` folder of <https://github.com/thomascasali/memoteca>). The author is Thomas Casali.

## In short

- The plugin sends no data to the author. The author only sees what you choose to post, for example in a public GitHub issue. The plugin has no server, no telemetry and no executable code of its own: it is a set of text instructions for Claude Code.
- The plugin does store data on your own computer, mainly in a wiki and a knowledge base that you choose where to put. Those files can contain personal data.
- Some tasks you ask for reach other services. They are listed below.

## What it reads

When you run a command or ask for a task, Claude may read:

- the current conversation, to summarise a work session into the wiki
- your project files and their git history, for any task you ask for
- server logs, databases and API responses, when you ask for work on them; these may contain personal data of your own users
- pages open in your signed in Chrome profile, if you use the Claude in Chrome extension
- the wiki and the knowledge base
- the git name and email configured on your computer, during `/memoteca:kb-init`

## What it stores, and where

The plugin's own notes are files on your disk:

- **The wiki and the knowledge base**: session notes, project status, decisions, lessons and patterns. If names, contacts or other personal data appear in your sessions or project files, they can end up here. The commands tell Claude not to copy passwords, tokens and keys, but this is an instruction followed by a model, not a guarantee: check what is written before you share those folders.
- **Git history**: both folders are local git repositories. Each commit carries the git name and email you use there. If you have none, `/memoteca:kb-init` asks for them and sets them only inside those two folders.
- **Your settings**: the plugin does not write them. `/memoteca:kb-init` shows an optional text for your `settings.json` (two variables and two folder permissions) and one for your global `CLAUDE.md` (a block of instructions); they are stored only if you paste them yourself.
- **Handoff notes**: short notes in the `docs/kb-handoff/` folder of a project, when a session cannot write to the wiki. They can be committed to that project.
- **A table of your browsers**: if you use the Claude in Chrome skill with more than one browser, their profile, computer and device ID, in your knowledge base.

The agents and skills also create and change files in your projects when you ask them to.

## What can leave your computer

The folders that `/memoteca:kb-init` creates have no remote copy. Data can leave your computer in these cases:

- **Claude itself.** What Claude reads during a session is processed by the model provider under your own account and its terms, as with any use of Claude Code. The plugin does not change that.
- **Git remotes.** `git fetch` and `git push` to the remotes of your repositories. The alignment and deployment skills, the CI and DevOps agents, `kb-ingest`, the task workflow and the field notes tell Claude to propose a push and wait for your confirmation. Deployments, database migrations and commands that change a server are proposed too, with a separate confirmation. With the example CI workflows, a single push to `main` starts the deployment (in the Laravel example, the database migrations too): Claude tells you so before asking for your confirmation. If the wiki or the knowledge base has a remote, including one that existed before `/memoteca:kb-init`, a confirmed push sends their content there.
- **GitHub and web pages.** Requests to the GitHub API and to public pages, when you ask to evaluate a tool.
- **Your own servers and APIs.** `ssh` and `curl` to the addresses you give, for deployment, database and review tasks.
- **Your Chrome profile.** If you have the Claude in Chrome extension, Claude can act on sites where you are signed in.
- **Package registries, app stores and other services.** The agents and skills contain examples for package managers, the App Store and Google Play, Stripe, SumUp, Gmail SMTP, Resend, Google Sheets, Google and Apple sign in, Firebase, Telegram, Gemini, Pusher, Codemagic, Let's Encrypt, AWS SES, Google Drive, Google's public STUN servers (in the WebRTC example), CocoaPods and Docker image registries. They are contacted only if you run or approve that work, with your own accounts.
- **Presentations.** Lessons made with the presentation skill load libraries and fonts from unpkg and Google Fonts when opened, so those services see the address of whoever opens them, and can be published to GitHub Pages if you ask.

Each of these services has its own privacy policy. Claude Code asks for your permission according to the settings you choose.

## How long data is kept

The plugin sends nothing to the author, so the author keeps nothing. The files on your computer stay until you delete them. Uninstalling the plugin does not remove the wiki or the knowledge base, nor anything you pasted into `settings.json` or the global `CLAUDE.md`: delete them by hand if you no longer want them. Text removed from the wiki can remain in its git history. Copies pushed to remotes or sent to other services stay there under their own terms.

## Children

The plugin is a tool for software development and is not intended for people under 18. Lessons made with the presentation skill may be opened by students, including minors: their browsers contact the CDNs above, and the example of a multiplayer game handles player names. Whoever publishes a lesson is responsible for that use.

## Changes and contact

Changes to this page are visible in the history of the repository. For questions, open an issue at <https://github.com/thomascasali/memoteca/issues>. Issues are public: do not include personal data.
