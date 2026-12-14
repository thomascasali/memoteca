---
id: contrasto-ui
titolo: Contrasto e accessibilità UI
quando:
  - dir:frontend
  - dir:client
  - dir:webapp
  - file:index.html
  - file:pubspec.yaml
  - contains:package.json:"(vue|react|vite|svelte|next|nuxt|@angular/core)"
---
- **Contrasto e accessibilità UI** (app e webapp): testo normale almeno 4.5:1 sullo sfondo, testo grande e
  componenti d'interfaccia (bordi, icone, focus) almeno 3:1, in tema chiaro e scuro. Mai testo grigio chiaro su
  bianco né testo su immagine senza velo. Lo stato non si comunica col solo colore. Il focus da tastiera è sempre
  visibile. Controlla i valori con uno strumento, non a occhio, prima del rilascio.
