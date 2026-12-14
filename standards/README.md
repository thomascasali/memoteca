# Standard per contesto

Ogni file `.md` di questa cartella (tranne questo) è una scheda. All'avvio della sessione l'hook `scripts/session-start.mjs` guarda la cartella di lavoro (profondità massima 2: `cartella/a/b/FILE`) e inietta, sotto "Standard del progetto", solo le schede che hanno almeno un marcatore presente. Questo file non viene iniettato.

Una scheda ha un frontmatter con `id` e `quando:` (i marcatori) e un corpo che è il testo della regola:

```
---
id: container-temporanei
quando:
  - file:docker-compose*.yml
  - file:Dockerfile*
---
- **Container e volumi temporanei**: ...
```

Marcatori (basta uno per attivare la scheda):
- `file:NOME` file nella cartella (`*` ammesso, es. `docker-compose*.yml`)
- `dir:NOME` sottocartella
- `contains:FILE:REGEX` il file esiste e contiene la regex (senza distinzione di maiuscole, primi 100 KB). Le virgolette fanno parte della regex: `contains:package.json:"react"` cerca `"react"` tra virgolette, `"react` cerca anche `"react-dom"`.

I nomi dei file (`file:`) si confrontano senza distinzione di maiuscole. I marcatori `file:` e `dir:` valgono in qualsiasi cartella fino a profondità 2, non solo nella radice.

Limiti: niente rete, niente git, al massimo 40 cartelle lette e 150 ms di scansione; cartelle nascoste e `node_modules`, `vendor`, `build`, `dist` non si guardano. Il testo iniettato non supera 8000 caratteri: le schede che non ci stanno vengono nominate in una riga. Se qualcosa va storto l'hook esce senza output e la sessione parte normale.

Schede tue: metti file nello stesso formato in una cartella e imposta `MEMOTECA_STANDARDS_DIR` al suo percorso. Una scheda con lo stesso `id` di una del plugin la sostituisce. Tieni ogni scheda corta: è contesto che si paga a ogni avvio.

Schede incluse:
- `container-temporanei.md` container e volumi di test che non restano in giro. Marcatori: file compose e Dockerfile.
- `contrasto-ui.md` contrasto e accessibilità dell'interfaccia. Marcatori: cartelle `frontend`, `webapp`, `pubspec.yaml`, framework UI in `package.json`.
- `login-social.md` login con Google e Apple. Marcatori: dipendenze di login social in `pubspec.yaml`, `package.json`, `composer.json`.
