---
id: container-temporanei
titolo: Container e volumi temporanei
quando:
  - file:docker-compose*.yml
  - file:docker-compose*.yaml
  - file:compose*.yml
  - file:compose*.yaml
  - file:Dockerfile*
---
- **Container e volumi temporanei** (test, compose usa e getta, `docker run` di servizio): chiusura garantita
  (`trap` in shell, `try/finally` nel codice di test), `docker compose down -v --remove-orphans` a fine uso,
  nome progetto univoco (`-p`), `--rm` su ogni `docker run` e `docker compose run`. Chi crea un volume lo
  elimina. Prima di dichiarare finito controlla con `docker ps -a` e `docker volume ls` che non resti niente.
