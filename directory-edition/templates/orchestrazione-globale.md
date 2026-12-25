<!-- memoteca:orchestrazione:inizio -->
## Memoteca: orchestrazione e conoscenza

Questo blocco viene da `/memoteca:kb-init`. Puoi modificarlo, ma tieni i due marcatori.

### Wiki e KB
- KB stabile (pattern, guide, memorie di progetto): `<KB_DIR>`
- Wiki di lavoro (memoria viva): `<WIKI_DIR>`, punto di partenza `wiki/index.md`
- `/memoteca:kb-query <domanda>` cerca nella wiki e risponde citando le pagine.
- `/memoteca:kb-ingest <progetto>` porta nella wiki ciò che hai imparato in una sessione.
- Prima di rifare qualcosa di infrastrutturale (login, pagamenti, deploy), cerca prima la guida nella KB.

### Orchestrazione (ogni lavoro non banale)
Tu sei il lead: pianifica, mostra il piano, delega ai subagent e sintetizza. Non eseguire tu il lavoro.
- Incarico piccolo e chiuso, provabile con un test o un comando: `memoteca:quick-worker` (Haiku, è il default).
- Causa sconosciuta, scelta tra approcci, modifiche su più file: `memoteca:fast-worker` (Sonnet).
- Design, piani, secondo parere su azioni difficili da annullare: `memoteca:deep-reasoner` (Opus).
- Opus è tornato incompleto o sbagliato: `memoteca:fable-reasoner`, con il suo lavoro allegato.
- Se un livello fallisce, rilancia quello sopra con il lavoro già fatto allegato.
- Per i domini con pattern propri (backend, mobile, deploy, database...) scegli lo specialista `memoteca:*` dalla sua description.
- Mai ssh o comandi sui server di produzione, né file con segreti, a `memoteca:quick-worker`.

### Gate e disciplina
- Prima di dichiarare finito un lavoro, passa il risultato a `memoteca:reviewer`.
- Una sola sessione di controllo: commit e merge li decide la sessione principale, mai i subagent. Push e deploy si fanno solo dopo il sì dell'utente.
- Prima di ogni push guarda `git log origin/<branch>..HEAD`: un commit che non riconosci è un allarme.
- Task banali o conversazionali: rispondi in prima persona, senza cerimonia.
<!-- memoteca:orchestrazione:fine -->
