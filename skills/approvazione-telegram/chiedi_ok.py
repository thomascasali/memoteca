#!/usr/bin/env python3
"""Chiede l'ok su Telegram prima di un'azione irreversibile e aspetta la risposta.

Uso:  python chiedi_ok.py --azione "Pubblico il post X" [--timeout-min 120]
Uscita: 0 approvato, 1 rifiutato, 2 scaduto senza risposta, 3 errore.
Stampa una riga JSON con l'esito. Solo libreria standard.

Variabili d'ambiente (mai nel repo):
  TELEGRAM_BOT_TOKEN  token del bot, da BotFather
  TELEGRAM_CHAT_ID    id numerico della chat autorizzata
  TELEGRAM_API_BASE   facoltativa, solo per i test (default https://api.telegram.org)
"""
import argparse
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request

BOT_KEY = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
BASE = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")


def esci(codice, esito, **extra):
    print(json.dumps({"esito": esito, **extra}, ensure_ascii=False))
    sys.exit(codice)


def api(metodo, corpo, timeout=15):
    req = urllib.request.Request(
        f"{BASE}/bot{BOT_KEY}/{metodo}",
        data=json.dumps(corpo).encode(),
        headers={"content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            risposta = json.load(r)
    except (urllib.error.URLError, OSError, ValueError) as e:
        # il messaggio d'errore di urllib puo' contenere l'URL, quindi il token
        raise RuntimeError(f"{metodo}: rete ({type(e).__name__})") from None
    if not risposta.get("ok"):
        raise RuntimeError(f"{metodo}: {risposta.get('description')}")
    return risposta["result"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--azione", required=True)
    p.add_argument("--timeout-min", type=float, default=120)
    a = p.parse_args()
    if not BOT_KEY or not CHAT:
        esci(3, "errore", motivo="TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID mancanti")

    try:
        # scarta i clic vecchi: conta solo quello che arriva dopo questa richiesta
        vecchi = api("getUpdates", {"timeout": 0, "offset": -1})
        offset = vecchi[-1]["update_id"] + 1 if vecchi else 0

        rid = secrets.token_hex(6)
        scadenza = time.time() + a.timeout_min * 60
        msg = api("sendMessage", {
            "chat_id": CHAT,
            "text": f"Richiesta di ok\n\n{a.azione}\n\nSenza risposta entro {a.timeout_min:g} minuti non faccio nulla.",
            "reply_markup": {"inline_keyboard": [[
                {"text": "Approva", "callback_data": f"ok:{rid}"},
                {"text": "Rifiuta", "callback_data": f"no:{rid}"},
            ]]},
        })

        def chiudi(testo):
            try:
                api("editMessageText", {"chat_id": CHAT, "message_id": msg["message_id"],
                                        "text": f"{a.azione}\n\n{testo}"})
            except RuntimeError:
                pass

        while time.time() < scadenza:
            attesa = int(max(1, min(50, scadenza - time.time())))
            try:
                agg = api("getUpdates", {"timeout": attesa, "offset": offset,
                                         "allowed_updates": ["callback_query"]}, attesa + 15)
            except RuntimeError:
                time.sleep(5)
                continue
            for u in agg:
                offset = u["update_id"] + 1
                q = u.get("callback_query")
                if not q:
                    continue
                scelta, _, qid = str(q.get("data", "")).partition(":")
                # whitelist: solo la chat autorizzata e solo questa richiesta
                if str(q.get("from", {}).get("id")) != CHAT or qid != rid:
                    try:
                        api("answerCallbackQuery", {"callback_query_id": q["id"],
                                                    "text": "Richiesta non valida o scaduta"})
                    except RuntimeError:
                        pass
                    continue
                api("answerCallbackQuery", {"callback_query_id": q["id"],
                                            "text": "Approvato" if scelta == "ok" else "Rifiutato"})
                if scelta == "ok":
                    chiudi("Approvato.")
                    esci(0, "approvato")
                chiudi("Rifiutato: non faccio nulla.")
                esci(1, "rifiutato")
        chiudi("Nessuna risposta in tempo: non ho fatto nulla.")
        esci(2, "scaduto")
    except RuntimeError as e:
        esci(3, "errore", motivo=str(e).replace(BOT_KEY, "***"))


if __name__ == "__main__":
    main()
