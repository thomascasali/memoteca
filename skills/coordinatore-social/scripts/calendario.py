#!/usr/bin/env python3
"""Calendario editoriale: le schede uscita sono l'unica fonte, la vista si genera.

Ogni uscita e' un file `docs/social/uscite/AAAA-MM-GG-<piattaforma>-<slug>.md` nel repo
del progetto, con un frontmatter piatto (chiave: valore) e i testi da pubblicare in
blocchi ```testo. Questo script non scrive testi: legge, controlla e aggiorna i campi.

Uso:
  calendario.py vista [DIR ...] [--config FILE] [--out FILE] [--da AAAA-MM-GG] [--a AAAA-MM-GG] [--stato S]
  calendario.py impronta FILE
  calendario.py approva FILE --chi NOME [--data AAAA-MM-GG]
  calendario.py controlla FILE
  calendario.py imposta FILE chiave=valore [chiave=valore ...]
  calendario.py lotto [DIR ...] [--config FILE] --da AAAA-MM-GG --a AAAA-MM-GG --out FILE.html

DIR e' la radice del repo del progetto (cerca docs/social/uscite), oppure la cartella
social o la cartella uscite. --config legge un file con un percorso di repo per riga
(righe vuote e # ignorate); con --config e senza --out la vista va in VISTA.md accanto
al file di configurazione.

L'impronta copre progetto, piattaforma, account, formato, i blocchi ```testo (con il
titolo della sezione) e i byte degli asset: se cambia dopo l'ok, l'approvazione decade.
Protegge dalle modifiche involontarie, non da chi edita la scheda a mano.
Solo stdlib. Uscita 0 = tutto ok, 1 = problemi trovati, 2 = uso sbagliato.
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import sys
import tempfile
from pathlib import Path

STATI = ["idea", "bozza", "approvato", "programmato", "pubblicato", "misurato", "annullato"]
PIATTAFORME = {"instagram", "facebook", "linkedin", "x", "tiktok", "youtube"}
FORMATI = {"post", "carosello", "reel", "story", "thread", "commento", "video", "diffusione"}
# Ogni famiglia con contenuti propri ha anche una scheda "diffusione" (tag, inviti, gruppi, commenti).
FORMATI_CONTENUTO = {"post", "carosello", "reel", "story", "thread", "video"}
# Backend abilitati. `postiz` e' noto ma NON abilitato: lo si abilita solo dopo una prova
# a 24 ore riuscita (vedi SKILL.md, "Backend postiz"). Due modi, a scelta:
#   - aggiungerlo qui sotto a BACKEND_ABILITATI;
#   - impostare la variabile d'ambiente CALENDARIO_BACKEND_ABILITATI="postiz" (elenco
#     separato da virgole), che si somma all'insieme qui sotto senza toccare lo script.
BACKEND_ABILITATI = {"browser-nativo", "browser-diretto", "telefono"}
BACKEND_NOTI_EXTRA = {"postiz"}


def backend_abilitati():
    extra = {b.strip() for b in os.environ.get("CALENDARIO_BACKEND_ABILITATI", "").split(",") if b.strip()}
    return BACKEND_ABILITATI | extra


def backend_noti():
    return backend_abilitati() | BACKEND_NOTI_EXTRA


# campi del frontmatter che entrano nell'impronta
CAMPI_IMPRONTA = ["progetto", "piattaforma", "account", "formato"]
# stati che richiedono un'approvazione valida (impronta uguale a quella approvata)
STATI_APPROVATI = {"approvato", "programmato"}
# campi che solo `approva` puo' scrivere
CAMPI_RISERVATI = {"approvato"}

# Transizioni ammesse con `imposta`. Verso "approvato" si passa solo con `approva`
# (da bozza, approvato o programmato). Gli stati marcati in RICHIEDE_OK vogliono
# un'approvazione con impronta valida al momento del passaggio.
TRANSIZIONI = {
    "idea": {"bozza", "annullato"},
    "bozza": {"idea", "annullato"},
    "approvato": {"programmato", "pubblicato", "bozza", "annullato"},
    "programmato": {"pubblicato", "bozza", "annullato"},
    "pubblicato": {"misurato"},
    "misurato": set(),
    "annullato": {"bozza"},
}
APPROVABILI = {"bozza", "approvato", "programmato"}
RICHIEDE_OK = {"programmato", "pubblicato"}

FENCE_TESTO = "```testo"
# fence che somigliano a quello dei testi ma non lo sono: errore, non blocco ignorato
FENCE_SIMILE = re.compile(r"^(`{3,}|~{3,})\s*(te?xt\w*|tes\w*|txt)\s*$", re.IGNORECASE)


# --- lettura -----------------------------------------------------------------

def cartella_uscite(base):
    base = Path(base)
    for cand in (base / "docs" / "social" / "uscite", base / "uscite"):
        if cand.is_dir():
            return cand
    if base.is_dir() and base.name == "uscite":
        return base
    raise SystemExit(f"nessuna cartella uscite sotto {base}")


def cartella_social(scheda):
    """Gli asset sono relativi a docs/social/ (la cartella sopra uscite/)."""
    p = Path(scheda).resolve().parent
    return p.parent if p.name == "uscite" else p


def leggi(path):
    testo = Path(path).read_bytes().decode("utf-8-sig")
    righe = testo.splitlines(keepends=True)
    if not righe or righe[0].strip() != "---":
        raise ValueError(f"{Path(path).name}: manca il frontmatter (prima riga ---)")
    fine = next((i for i in range(1, len(righe)) if righe[i].strip() == "---"), None)
    if fine is None:
        raise ValueError(f"{Path(path).name}: frontmatter non chiuso")
    campi = {}
    for r in righe[1:fine]:
        s = r.strip()
        if not s or s.startswith("#"):
            continue
        if ":" not in s:
            raise ValueError(f"{Path(path).name}: riga di frontmatter senza ':' -> {s}")
        k, v = s.split(":", 1)
        k = k.strip()
        if k in campi:
            raise ValueError(f"{Path(path).name}: chiave duplicata nel frontmatter: {k}")
        campi[k] = valore(v.strip())
    return campi, righe, fine


def valore(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
    return v


def blocchi_testo(righe, fine):
    """[(titolo sezione, testo normalizzato)] dei blocchi ```testo nel corpo."""
    out, titolo, dentro, buf = [], "", False, []
    for n, r in enumerate(righe[fine + 1:], fine + 2):
        s = r.rstrip("\r\n")
        if dentro:
            if s.strip() == "```":
                out.append((titolo, normalizza("\n".join(buf))))
                dentro, buf = False, []
            else:
                buf.append(s)
        elif s.strip() == FENCE_TESTO:
            dentro = True
        elif FENCE_SIMILE.match(s.strip()):
            raise ValueError(f"riga {n}: fence '{s.strip()}' simile a ```testo ma diverso: "
                             f"usa esattamente ```testo")
        elif s.startswith("## "):
            titolo = s[3:].strip()
    if dentro:
        raise ValueError("blocco ```testo non chiuso")
    return out


def normalizza(t):
    righe = [r.rstrip() for r in t.replace("\r\n", "\n").split("\n")]
    while righe and not righe[0]:
        righe.pop(0)
    while righe and not righe[-1]:
        righe.pop()
    return "\n".join(righe)


def lista(v):
    if not v:
        return []
    return v if isinstance(v, list) else [v]


def impronta(path):
    campi, righe, fine = leggi(path)
    h = hashlib.sha256()
    for k in CAMPI_IMPRONTA:
        h.update(f"{k}={campi.get(k, '')}\n".encode("utf-8"))
    for titolo, t in blocchi_testo(righe, fine):
        h.update(f"## {titolo}\n{t}\n\0".encode("utf-8"))
    mancanti = []
    social = cartella_social(path)
    for a in lista(campi.get("asset")):
        a = a.replace("\\", "/")
        f = social / a
        if f.is_file():
            h.update(f"asset:{a}\n".encode("utf-8") + hashlib.sha256(f.read_bytes()).digest())
        else:
            mancanti.append(a)
            h.update(f"MANCANTE:{a}\n".encode("utf-8"))
    return h.hexdigest()[:16], mancanti


def quando(campi):
    q = campi.get("quando", "")
    if not q:
        return None
    try:
        d = dt.datetime.fromisoformat(q.replace(" ", "T", 1) if "T" not in q else q)
    except ValueError:
        return None
    if d.tzinfo is not None:
        d = d.astimezone().replace(tzinfo=None)
    return d


def impronta_approvata(campi):
    m = re.search(r"impronta=([0-9a-f]{16})", campi.get("approvato", ""))
    return m.group(1) if m else None


def ok_valido(path, campi):
    """None se l'approvazione e' registrata e l'impronta coincide, altrimenti il motivo."""
    approvata = impronta_approvata(campi)
    if not approvata:
        return "nessuna approvazione registrata"
    imp, mancanti = impronta(path)
    if mancanti:
        return f"ASSET MANCANTE: {', '.join(mancanti)}"
    if approvata != imp:
        return "APPROVAZIONE DECADUTA: testo, asset o destinazione cambiati dopo l'ok"
    return None


# --- controlli ---------------------------------------------------------------

def problemi(path, adesso=None):
    """Elenco dei problemi di una scheda (vuoto = coerente)."""
    adesso = adesso or dt.datetime.now()
    out = []
    try:
        campi, righe, fine = leggi(path)
        testi = blocchi_testo(righe, fine)
    except (ValueError, UnicodeDecodeError) as e:
        return [f"SCHEDA ILLEGGIBILE: {e}"]
    stato = campi.get("stato", "")
    if stato not in STATI:
        out.append(f"stato sconosciuto: '{stato}'")
    if campi.get("piattaforma") not in PIATTAFORME:
        out.append(f"piattaforma sconosciuta: '{campi.get('piattaforma', '')}'")
    if campi.get("formato") not in FORMATI:
        out.append(f"formato sconosciuto: '{campi.get('formato', '')}'")
    if campi.get("backend") and campi.get("backend") not in backend_noti():
        out.append(f"backend sconosciuto: '{campi.get('backend')}'")
    q = quando(campi)
    if campi.get("quando") and q is None:
        out.append(f"quando non leggibile: '{campi.get('quando')}'")
    if stato in ("idea", "annullato"):
        return out
    if not testi and stato != "bozza":
        out.append("nessun blocco ```testo")
    imp, mancanti = impronta(path)
    for a in mancanti:
        out.append(f"ASSET MANCANTE: {a}")
    approvata = impronta_approvata(campi)
    if stato in STATI_APPROVATI:
        if not approvata:
            out.append("stato approvato/programmato senza approvazione registrata")
        elif approvata != imp:
            out.append("APPROVAZIONE DECADUTA: testo, asset o destinazione cambiati dopo l'ok")
    if q and q < adesso and stato in ("bozza", "approvato"):
        out.append("IN RITARDO: data passata e non ancora programmato")
    if stato == "pubblicato" and not campi.get("link") and campi.get("formato") != "story":
        out.append("SENZA LINK: pubblicato senza link al contenuto")
    if stato == "pubblicato" and q and q < adesso - dt.timedelta(days=7) and not campi.get("misura"):
        out.append("DA MISURARE: uscito da oltre 7 giorni")
    return out


# --- scrittura -----------------------------------------------------------------

def scrivi_atomico(path, dati):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(dati)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def scrivi_campi(path, nuovi):
    campi, righe, fine = leggi(path)
    eol = "\r\n" if righe[0].endswith("\r\n") else "\n"
    for k, v in nuovi.items():
        riga = f"{k}: {v}{eol}"
        idx = next((i for i in range(1, fine) if re.match(rf"^{re.escape(k)}\s*:", righe[i])), None)
        if idx is None:
            righe.insert(fine, riga)
            fine += 1
        else:
            righe[idx] = riga
    scrivi_atomico(path, "".join(righe).encode("utf-8"))


# --- comandi -----------------------------------------------------------------

def errore_uso(msg):
    print(f"errore: {msg}\nuso: calendario.py vista [DIR ...] [--config FILE] [--out FILE] ...",
          file=sys.stderr)
    raise SystemExit(2)


def repo_da_config(path):
    try:
        righe = Path(path).read_bytes().decode("utf-8-sig").splitlines()
    except OSError as e:
        errore_uso(f"file di configurazione non leggibile: {path} ({e.strerror})")
    except UnicodeDecodeError:
        errore_uso(f"file di configurazione non in UTF-8: {path}")
    base = Path(path).resolve().parent
    out = []
    for r in righe:
        r = r.strip()
        if len(r) >= 2 and r[0] == r[-1] and r[0] in "\"'":
            r = r[1:-1].strip()
        if r and not r.startswith("#"):
            p = Path(r)
            out.append(p if p.is_absolute() else base / p)
    return out


def elenco_dir(args):
    dirs = list(args.dir or [])
    if getattr(args, "config", None):
        dirs += repo_da_config(args.config)
    if not dirs:
        raise SystemExit("indica almeno un repo o --config")
    return dirs


def schede(dirs, errori=None):
    """Schede dei repo indicati. Con `errori` (lista), un repo senza cartella uscite
    finisce li' e gli altri proseguono; senza, interrompe."""
    out = []
    for d in dirs:
        try:
            cart = cartella_uscite(d)
        except SystemExit as e:
            if errori is None:
                raise
            errori.append((Path(d), str(e)))
            continue
        out.extend(sorted(cart.glob("*.md")))
    return out


def in_finestra(campi, da, a):
    q = quando(campi)
    if q is None:
        return da is None and a is None
    if da and q.date() < da:
        return False
    if a and q.date() > a:
        return False
    return True


def data(s):
    return dt.date.fromisoformat(s) if s else None


def cmd_vista(args):
    righe, peggio, mancanti = [], 0, []
    trovate = schede(elenco_dir(args), mancanti)
    con_diffusione = set()
    for f in trovate:
        try:
            c, _, _ = leggi(f)
        except (ValueError, UnicodeDecodeError):
            continue
        if c.get("formato") == "diffusione" and c.get("stato") != "annullato":
            con_diffusione.add((c.get("progetto"), c.get("famiglia")))
    for d, msg in mancanti:
        righe.append((dt.datetime.min, f"| ? | {d.name} | ? | ? | ERRORE | | {d} | {msg} |"))
        peggio = 1
    for f in trovate:
        try:
            campi, _, _ = leggi(f)
        except (ValueError, UnicodeDecodeError) as e:
            righe.append((dt.datetime.max, f"| ? | ? | ? | ? | ERRORE | | {f.name} | {e} |"))
            peggio = 1
            continue
        if not in_finestra(campi, data(args.da), data(args.a)):
            continue
        if args.stato and campi.get("stato") != args.stato:
            continue
        q = quando(campi)
        avvisi = problemi(f)
        if (campi.get("formato") in FORMATI_CONTENUTO
                and campi.get("stato") not in ("idea", "annullato", "misurato")
                and (campi.get("progetto"), campi.get("famiglia")) not in con_diffusione):
            avvisi.append("SENZA DIFFUSIONE: la famiglia non ha una scheda diffusione")
        peggio = peggio or (1 if avvisi else 0)
        righe.append((q or dt.datetime.max, "| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            q.strftime("%a %d/%m %H:%M") if q else "senza data",
            campi.get("progetto", "?"), campi.get("piattaforma", "?"), campi.get("formato", "?"),
            campi.get("stato", "?"), campi.get("famiglia", ""), f.name, "; ".join(avvisi))))
    testo = ["| Quando | Progetto | Piattaforma | Formato | Stato | Famiglia | Scheda | Avvisi |",
             "|---|---|---|---|---|---|---|---|"]
    testo += [r for _, r in sorted(righe, key=lambda x: x[0])]
    testo = "\n".join(testo) + "\n"
    print(testo, end="")
    out = args.out or (Path(args.config).resolve().parent / "VISTA.md" if args.config else None)
    if out:
        intestazione = (f"# Vista d'insieme delle uscite\n\nGenerata il {dt.datetime.now():%d/%m/%Y %H:%M} "
                        f"da calendario.py: non modificare a mano, si rigenera.\n\n")
        scrivi_atomico(out, (intestazione + testo).encode("utf-8"))
    return peggio


def cmd_impronta(args):
    try:
        imp, mancanti = impronta(args.file)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"SCHEDA ILLEGGIBILE: {e}", file=sys.stderr)
        return 1
    print(imp)
    for a in mancanti:
        print(f"ASSET MANCANTE: {a}", file=sys.stderr)
    return 1 if mancanti else 0


def cmd_approva(args):
    try:
        campi, righe, fine = leggi(args.file)
        testi = blocchi_testo(righe, fine)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"rifiutato: SCHEDA ILLEGGIBILE: {e}", file=sys.stderr)
        return 1
    stato = campi.get("stato")
    if stato not in APPROVABILI:
        print(f"rifiutato: stato '{stato}' (si approva una bozza)", file=sys.stderr)
        return 1
    if not testi:
        print("rifiutato: nessun blocco ```testo da approvare", file=sys.stderr)
        return 1
    imp, mancanti = impronta(args.file)
    if mancanti:
        print(f"rifiutato: asset mancanti {mancanti}", file=sys.stderr)
        return 1
    for val in (args.chi, args.data or ""):
        if re.search(r'[\n\r"]', val):
            print(f"rifiutato: valore non valido (a capo o virgolette): {val!r}", file=sys.stderr)
            return 1
    giorno = args.data or dt.date.today().isoformat()
    nuovi = {"approvato": f"\"{giorno} {args.chi} impronta={imp}\""}
    # un'uscita programmata con un'impronta diversa torna ad approvato: va riprogrammata
    if stato == "bozza" or (stato == "programmato" and impronta_approvata(campi) != imp):
        nuovi["stato"] = "approvato"
    scrivi_campi(args.file, nuovi)
    print(f"approvato {Path(args.file).name} impronta={imp}")
    return 0


def cmd_controlla(args):
    try:
        campi, _, _ = leggi(args.file)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"NON PRONTA: SCHEDA ILLEGGIBILE: {e}")
        return 1
    errori = [p for p in problemi(args.file) if not p.startswith(("IN RITARDO", "DA MISURARE"))]
    if campi.get("stato") not in STATI_APPROVATI:
        errori.append(f"stato '{campi.get('stato')}': si programma solo un'uscita approvato o programmato")
    abilitati = backend_abilitati()
    if campi.get("backend") not in abilitati:
        errori.append(f"backend '{campi.get('backend', '')}' non abilitato (abilitati: "
                      f"{', '.join(sorted(abilitati))})")
    if errori:
        print("NON PRONTA: " + "; ".join(dict.fromkeys(errori)))
        return 1
    imp, _ = impronta(args.file)
    print(f"PRONTA impronta={imp}")
    return 0


def cmd_imposta(args):
    nuovi = {}
    for kv in args.coppie:
        if "=" not in kv:
            print(f"formato chiave=valore: {kv}", file=sys.stderr)
            return 2
        k, v = kv.split("=", 1)
        if "\n" in kv or "\r" in kv or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            print(f"rifiutato: chiave o valore non validi (a capo o caratteri vietati): {kv!r}",
                  file=sys.stderr)
            return 1
        if k in CAMPI_RISERVATI:
            print(f"'{k}' si scrive solo con il comando approva", file=sys.stderr)
            return 1
        nuovi[k] = f"\"{v}\"" if (": " in v or " #" in v) else v
    try:
        campi, _, _ = leggi(args.file)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"rifiutato: SCHEDA ILLEGGIBILE: {e}", file=sys.stderr)
        return 1
    if "stato" in nuovi:
        da, a = campi.get("stato"), nuovi["stato"]
        if a not in STATI:
            print(f"stato sconosciuto: {a}", file=sys.stderr)
            return 1
        if a == "approvato":
            print("lo stato approvato si scrive solo con il comando approva", file=sys.stderr)
            return 1
        if a != da and a not in TRANSIZIONI.get(da, set()):
            print(f"rifiutato: transizione {da} -> {a} non ammessa", file=sys.stderr)
            return 1
        if a in RICHIEDE_OK:
            tocca = [k for k in nuovi if k in CAMPI_IMPRONTA or k == "asset"]
            if tocca:
                print(f"rifiutato: stato={a} insieme a {', '.join(tocca)} (cambia l'impronta): "
                      f"prima la modifica, poi una nuova approvazione", file=sys.stderr)
                return 1
            motivo = ok_valido(args.file, campi)
            if motivo:
                print(f"rifiutato: {motivo}", file=sys.stderr)
                return 1
    elif any(k in CAMPI_IMPRONTA or k == "asset" for k in nuovi) and campi.get("stato") in STATI_APPROVATI:
        print("avviso: il campo cambia l'impronta, l'approvazione decade", file=sys.stderr)
    scrivi_campi(args.file, nuovi)
    print(f"aggiornato {Path(args.file).name}: {', '.join(nuovi)}")
    return 0


SEGNA_N = "\x00N\x00"  # numero d'ordine: si assegna dopo l'ordinamento per data


def sezione_lotto(n, f):
    try:
        campi, righe, fine = leggi(f)
        testi_sez = blocchi_testo(righe, fine)
    except (ValueError, UnicodeDecodeError) as e:
        return None, (f"<section><h2>{n}. {html.escape(f.name)}</h2>"
                      f"<p class=err>SCHEDA ILLEGGIBILE: {html.escape(str(e))}</p></section>")
    return campi, (campi, testi_sez)


def cmd_lotto(args):
    pezzi = []
    mancanti = []
    trovate = schede(elenco_dir(args), mancanti)
    for d, msg in mancanti:
        pezzi.append((dt.datetime.min, f"<section><h2>ERRORE: {html.escape(str(d))}</h2>"
                                       f"<p class=err>{html.escape(msg)}</p></section>"))
    for f in trovate:
        campi, dati = sezione_lotto(SEGNA_N, f)
        if campi is None:
            pezzi.append((dt.datetime.min, dati))
            continue
        _, testi_sez = dati
        if campi.get("stato") in ("idea", "annullato") or not in_finestra(campi, data(args.da), data(args.a)):
            continue
        q = quando(campi)
        social = cartella_social(f)
        media = []
        for a in lista(campi.get("asset")):
            p = (social / a.replace("\\", "/")).resolve()
            uri = p.as_uri() if p.exists() else ""
            ext = p.suffix.lower()
            if not uri:
                media.append(f"<p class=err>ASSET MANCANTE: {html.escape(a)}</p>")
            elif ext in (".mp4", ".mov", ".webm"):
                media.append(f"<video src='{uri}' controls preload=metadata></video>")
            elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
                media.append(f"<img src='{uri}' alt='{html.escape(a)}'>")
            else:
                media.append(f"<p><a href='{uri}'>{html.escape(a)}</a></p>")
        testi = "".join(f"<h4>{html.escape(t)}</h4><pre>{html.escape(x)}</pre>" for t, x in testi_sez)
        avvisi = problemi(f)
        pezzi.append((q or dt.datetime.max, f"""<section>
<h2>{SEGNA_N}. {html.escape(q.strftime('%a %d/%m %H:%M') if q else 'senza data')} ·
{html.escape(campi.get('progetto', ''))} · {html.escape(campi.get('piattaforma', ''))} ·
{html.escape(campi.get('account', ''))} · {html.escape(campi.get('formato', ''))} · {html.escape(campi.get('stato', ''))}</h2>
<p class=meta>{html.escape(f.name)} · famiglia {html.escape(campi.get('famiglia', ''))}</p>
{''.join(f'<p class=err>{html.escape(x)}</p>' for x in avvisi)}
<div class=media>{''.join(media)}</div>{testi}</section>"""))
    pezzi.sort(key=lambda x: x[0])
    num = 0
    for i, (k, p) in enumerate(pezzi):
        if SEGNA_N in p:
            num += 1
            pezzi[i] = (k, p.replace(SEGNA_N, str(num), 1))
    corpo = "\n".join(p for _, p in pezzi) or "<p>Nessuna uscita nel periodo.</p>"
    pagina = f"""<!DOCTYPE html><html lang=it><meta charset=utf-8>
<title>Lotto {args.da} - {args.a}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em;color:#111;background:#fafafa}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:1em;margin:1em 0}}
.media{{display:flex;gap:.5em;flex-wrap:wrap}}img,video{{max-height:480px;max-width:100%;border:1px solid #ccc}}
pre{{white-space:pre-wrap;background:#f2f2f2;padding:.8em;border-radius:6px;font-size:15px}}
.meta{{color:#555;font-size:13px}}.err{{color:#a00000;font-weight:600}}</style>
<h1>Lotto da approvare: {args.da} - {args.a}</h1>
{corpo}
</html>
"""
    scrivi_atomico(args.out, pagina.encode("utf-8"))
    print(f"scritto {args.out} ({len(pezzi)} uscite)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vista")
    v.add_argument("dir", nargs="*")
    v.add_argument("--config")
    v.add_argument("--out")
    v.add_argument("--da")
    v.add_argument("--a")
    v.add_argument("--stato", choices=STATI)
    i = sub.add_parser("impronta")
    i.add_argument("file")
    ap_ = sub.add_parser("approva")
    ap_.add_argument("file")
    ap_.add_argument("--chi", required=True)
    ap_.add_argument("--data")
    c = sub.add_parser("controlla")
    c.add_argument("file")
    s = sub.add_parser("imposta")
    s.add_argument("file")
    s.add_argument("coppie", nargs="+")
    lo = sub.add_parser("lotto")
    lo.add_argument("dir", nargs="*")
    lo.add_argument("--config")
    lo.add_argument("--da", required=True)
    lo.add_argument("--a", required=True)
    lo.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return {"vista": cmd_vista, "impronta": cmd_impronta, "approva": cmd_approva,
            "controlla": cmd_controlla, "imposta": cmd_imposta, "lotto": cmd_lotto}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
