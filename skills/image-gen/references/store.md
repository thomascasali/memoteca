# Sfondi per screenshot store (App Store / Play Store)

**Provider di default**: OpenAI tier pro. Uno sfondo store va spesso ripetuto su 5-8 screenshot
con la stessa identita' visiva: genera un unico sfondo (o una piccola famiglia di varianti dello
stesso stile) e riusalo, invece di generarne uno diverso per ogni screenshot.

## Testo: fuori dall'immagine, sempre

Le didascalie sopra ogni screenshot ("Prenota in 10 secondi", "Tutti i tuoi campi in un'app")
vanno in un layer HTML/CSS separato dallo sfondo AI, esattamente come per i banner. Un modello di
generazione immagini non rende in modo affidabile il copy in italiano, e la revisione testi va
fatta con `testi-umani`/`copywriting`, non rigenerando l'immagine.

## Formato

- `--aspect 9:16` per screenshot verticali (la maggioranza dei dispositivi target).
- `--size 2K` minimo: gli screenshot store vengono visti a piena risoluzione nello store, non
  solo in miniatura.

## Prompt

- Descrivi solo lo sfondo/l'ambientazione, non il device: il mockup del telefono/tablet con lo
  screenshot reale dentro va composto dopo, in HTML/CSS o con lo strumento di mockup del progetto.
- Mantieni lo stesso mood (luce, palette) su tutta la serie: se il primo sfondo approvato ha
  funzionato, riusa lo stesso `--style` per i successivi invece di descriverlo di nuovo da zero.
