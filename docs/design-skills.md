# Design skills: what we recommend, and why we do not ship them

> 🇮🇹 Versione italiana: [sotto, in fondo alla pagina](#italiano)

> For UI, design systems, branding, banners and slides, install the skills from `nextlevelbuilder/ui-ux-pro-max-skill` from their own project. Memoteca does not copy them.

## What it is

[ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) is an open source project (MIT license) that gives an AI coding assistant design knowledge: styles, color palettes, font pairings, chart types and per-framework UI guidelines, with a local search script. It also generates a design system (tokens and rules) for a product type.

Memoteca has no design skills of its own. These do the job well, so we point to them.

## Why we do not redistribute them

The project is maintained by others and changes often. A copy inside Memoteca would go stale, and you would not get their fixes. Installing from the original project gives you their updates and keeps credit where it belongs. The MIT license would allow a copy; we choose not to make one.

## How to install

These are the commands written in the project's README, section "Installation", read on 2026-12-12 (project version 2.15.0). Check the README again before you install: the project moves fast.

**As a Claude Code plugin** (the same way as Memoteca). In a Claude Code session:

```
/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
/plugin install ui-ux-pro-max@ui-ux-pro-max-skill
```

Restart Claude Code afterwards. The plugin points to the folder `.claude/skills/` of the repository, which holds seven skills: `ui-ux-pro-max`, `design`, `design-system`, `brand`, `banner-design`, `slides` and `ui-styling`. With the plugin installed, names carry the plugin prefix, as with Memoteca.

**With the GitHub CLI**, from the README:

```bash
gh skill install nextlevelbuilder/ui-ux-pro-max-skill .claude/skills/ui-ux-pro-max
```

**With the project's own CLI**, which the README calls the recommended way. It needs Node and installs a global npm package:

```bash
npm install -g ui-ux-pro-max-cli
cd your-project
uipro init --ai claude
```

For all your projects instead of one, add `--global`: `uipro init --ai claude --global` installs into `~/.claude/skills/`. The package is `ui-ux-pro-max-cli`; the command is `uipro`.

The search script needs Python 3 (standard library only, the README says). A skill that wants to install software must ask you first.

## What you get, and what to check

- The README describes the "basic" repository as UI/UX intelligence: styles, palettes, fonts, charts, stack guidelines and design system generation.
- It describes brand identity, logos, corporate identity programs, banners and slides as a premium extension. The repository nevertheless contains folders named `brand`, `banner-design` and `slides`. After installing, list the skills Claude sees and read what each one does before you rely on it.
- Some of these skills call external image generation services with your own API keys. Keep those keys in environment variables, never in the repository.

## Using them with image-gen

Memoteca's `image-gen` skill generates the pixels: logos, hero images, store backgrounds, slide illustrations. The design skills decide style, palette, layout and text. They fit together:

1. Ask a design skill for the design system or the banner layout: palette, fonts, composition.
2. Pass the palette and style to `image-gen` as the style of the image. It starts free: a quote, a mockup, then a prompt you paste into a chat app. It calls a paid API only after you approve the quote.
3. Put titles and calls to action in HTML or CSS over the generated image, not inside it.

## Italiano

> Per UI, design system, branding, banner e slide consigliamo le skill di `nextlevelbuilder/ui-ux-pro-max-skill`, da installare dal progetto originale. Memoteca non le copia.

### Cos'è

[ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) è un progetto open source (licenza MIT) che dà a un assistente di codice conoscenza di design: stili, palette, abbinamenti di font, tipi di grafico e linee guida UI per framework, con uno script di ricerca locale. Genera anche un design system (token e regole) per un tipo di prodotto.

Memoteca non ha skill di design proprie. Queste fanno bene il lavoro, quindi le indichiamo.

### Perché non le ridistribuiamo

Il progetto è mantenuto da altri e cambia spesso. Una copia dentro Memoteca resterebbe indietro e non avresti le loro correzioni. Installando dal progetto originale ricevi gli aggiornamenti e il merito va a chi lo mantiene. La licenza MIT permetterebbe una copia: scegliamo di non farla.

### Come installarle

Sono i comandi scritti nel README del progetto, sezione "Installation", letti il 2026-12-12 (versione 2.15.0 del progetto). Ricontrolla il README prima di installare: il progetto cambia in fretta.

**Come plugin di Claude Code** (come Memoteca). In una sessione di Claude Code:

```
/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
/plugin install ui-ux-pro-max@ui-ux-pro-max-skill
```

Poi riavvia Claude Code. Il plugin punta alla cartella `.claude/skills/` del repository, che contiene sette skill: `ui-ux-pro-max`, `design`, `design-system`, `brand`, `banner-design`, `slides` e `ui-styling`. Con il plugin i nomi hanno il prefisso del plugin, come per Memoteca.

**Con la GitHub CLI**, dal README:

```bash
gh skill install nextlevelbuilder/ui-ux-pro-max-skill .claude/skills/ui-ux-pro-max
```

**Con la CLI del progetto**, che il README indica come via consigliata. Serve Node e installa un pacchetto npm globale:

```bash
npm install -g ui-ux-pro-max-cli
cd tuo-progetto
uipro init --ai claude
```

Per tutti i progetti invece di uno, aggiungi `--global`: `uipro init --ai claude --global` installa in `~/.claude/skills/`. Il pacchetto è `ui-ux-pro-max-cli`, il comando è `uipro`.

Lo script di ricerca richiede Python 3 (solo libreria standard, dice il README). Una skill che vuole installare software deve chiedertelo prima.

### Cosa ottieni e cosa verificare

- Il README descrive il repository "basic" come intelligenza UI/UX: stili, palette, font, grafici, linee guida per stack e generazione del design system.
- Descrive identità di marca, loghi, programmi di identità aziendale, banner e slide come estensione premium. Il repository però contiene cartelle `brand`, `banner-design` e `slides`. Dopo l'installazione guarda quali skill vede Claude e leggi cosa fa ciascuna prima di fidarti.
- Alcune di queste skill chiamano servizi esterni di generazione di immagini con le tue chiavi API. Tienile in variabili d'ambiente, mai nel repository.

### Insieme a image-gen

La skill `image-gen` di Memoteca genera i pixel: loghi, immagini hero, sfondi per gli store, illustrazioni per slide. Le skill di design decidono stile, palette, impaginazione e testo. Si combinano così:

1. Chiedi a una skill di design il design system o il layout del banner: palette, font, composizione.
2. Passa palette e stile a `image-gen` come stile dell'immagine. Parte gratis: preventivo, mockup, poi un prompt da incollare in una chat. Chiama un'API a pagamento solo dopo il tuo ok al preventivo.
3. Titoli e inviti all'azione vanno in HTML o CSS sopra l'immagine generata, non dentro.
