import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import calendario  # noqa: E402

SCHEDA = """---
progetto: {progetto}
piattaforma: instagram
account: "@prova"
formato: reel
quando: {quando}
stato: {stato}
backend: browser-nativo
famiglia: lancio
asset: [assets/reel.mp4]
---

# Titolo

## Didascalia

```testo
Prima riga.

Seconda riga con #hashtag
```

## Note

Testo libero che non entra nell'impronta.
"""


@pytest.fixture
def repo(tmp_path):
    social = tmp_path / "miaapp" / "docs" / "social"
    (social / "uscite").mkdir(parents=True)
    (social / "assets").mkdir()
    (social / "assets" / "reel.mp4").write_bytes(b"video-finto")
    return tmp_path / "miaapp"


def nuova(repo, nome="2099-01-12-instagram-prova.md", stato="bozza", quando="2099-01-12T18:30+01:00",
          progetto="miaapp"):
    f = repo / "docs" / "social" / "uscite" / nome
    f.write_text(SCHEDA.format(stato=stato, quando=quando, progetto=progetto), encoding="utf-8")
    return f


def run(*args):
    return calendario.main([str(a) for a in args])


def test_impronta_ignora_le_note_ma_non_il_testo(repo):
    f = nuova(repo)
    prima, _ = calendario.impronta(f)
    f.write_text(f.read_text(encoding="utf-8").replace("Testo libero", "Altro testo"), encoding="utf-8")
    assert calendario.impronta(f)[0] == prima
    f.write_text(f.read_text(encoding="utf-8").replace("Prima riga.", "Prima riga!"), encoding="utf-8")
    assert calendario.impronta(f)[0] != prima


def test_impronta_cambia_se_cambia_l_asset(repo):
    f = nuova(repo)
    prima, _ = calendario.impronta(f)
    (repo / "docs" / "social" / "assets" / "reel.mp4").write_bytes(b"altro-video")
    assert calendario.impronta(f)[0] != prima


def test_impronta_stabile_con_crlf_e_spazi_finali(repo):
    f = nuova(repo)
    prima, _ = calendario.impronta(f)
    t = f.read_text(encoding="utf-8").replace("Prima riga.", "Prima riga.   ").replace("\n", "\r\n")
    f.write_bytes(t.encode("utf-8"))
    assert calendario.impronta(f)[0] == prima


def test_approva_poi_controlla_pronta(repo, capsys):
    f = nuova(repo)
    assert run("approva", f, "--chi", "Redattore", "--data", "2099-01-10") == 0
    campi, _, _ = calendario.leggi(f)
    assert campi["stato"] == "approvato"
    assert "2099-01-10 Redattore impronta=" in campi["approvato"]
    assert run("controlla", f) == 0
    assert "PRONTA" in capsys.readouterr().out


def test_testo_cambiato_dopo_l_ok_fa_decadere_l_approvazione(repo, capsys):
    f = nuova(repo)
    run("approva", f, "--chi", "Redattore")
    f.write_text(f.read_text(encoding="utf-8").replace("Seconda riga", "Seconda frase"), encoding="utf-8")
    assert run("controlla", f) == 1
    assert "APPROVAZIONE DECADUTA" in capsys.readouterr().out
    assert run("imposta", f, "stato=programmato") == 1


def test_bozza_non_si_programma_e_approvato_non_si_imposta_a_mano(repo):
    f = nuova(repo)
    assert run("imposta", f, "stato=programmato") == 1
    assert run("imposta", f, "stato=approvato") == 1
    assert run("imposta", f, "approvato=2099-01-01 Redattore impronta=0000000000000000") == 1
    assert run("controlla", f) == 1


def test_imposta_preserva_il_corpo_e_aggiunge_campi(repo):
    f = nuova(repo)
    run("approva", f, "--chi", "Redattore")
    corpo_prima = f.read_text(encoding="utf-8").split("---", 2)[2]
    assert run("imposta", f, "stato=programmato", "link=https://www.instagram.com/p/abc/") == 0
    campi, _, _ = calendario.leggi(f)
    assert campi["stato"] == "programmato"
    assert campi["link"] == "https://www.instagram.com/p/abc/"
    assert f.read_text(encoding="utf-8").split("---", 2)[2] == corpo_prima
    assert run("controlla", f) == 0


def test_asset_mancante_blocca_approvazione(repo):
    f = nuova(repo)
    (repo / "docs" / "social" / "assets" / "reel.mp4").unlink()
    assert run("approva", f, "--chi", "Redattore") == 1


def test_vista_multi_progetto_ordinata_per_data(tmp_path, capsys):
    a = tmp_path / "a"
    b = tmp_path / "b"
    for r in (a, b):
        (r / "docs" / "social" / "uscite").mkdir(parents=True)
        (r / "docs" / "social" / "assets").mkdir()
        (r / "docs" / "social" / "assets" / "reel.mp4").write_bytes(b"x")
    nuova(a, "x.md", quando="2099-02-01T10:00+01:00", progetto="miaapp")
    nuova(b, "y.md", quando="2099-01-01T10:00+01:00", progetto="altraapp")
    run("vista", a, b)
    out = capsys.readouterr().out.splitlines()
    righe = [r for r in out if r.startswith("| ") and "Quando" not in r]
    assert "altraapp" in righe[0] and "miaapp" in righe[1]


def test_vista_segnala_ritardo_e_finestra(repo, capsys):
    nuova(repo, "vecchia.md", quando="2000-01-01T10:00+01:00")
    nuova(repo, "futura.md", quando="2099-01-01T10:00+01:00")
    run("vista", repo, "--da", "1999-12-01", "--a", "2000-02-01")
    out = capsys.readouterr().out
    assert "vecchia.md" in out and "IN RITARDO" in out
    assert "futura.md" not in out


def test_lotto_html_escapa_il_testo(repo, tmp_path):
    f = nuova(repo)
    f.write_text(f.read_text(encoding="utf-8").replace("Prima riga.", "Prima <b>riga</b>."), encoding="utf-8")
    out = tmp_path / "lotto.html"
    assert run("lotto", repo, "--da", "2099-01-01", "--a", "2099-01-31", "--out", out) == 0
    pagina = out.read_text(encoding="utf-8")
    assert "Prima &lt;b&gt;riga&lt;/b&gt;." in pagina
    assert "<video" in pagina


def test_lotto_numera_dopo_l_ordinamento_per_data(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    for r in (a, b):
        (r / "docs" / "social" / "uscite").mkdir(parents=True)
        (r / "docs" / "social" / "assets").mkdir()
        (r / "docs" / "social" / "assets" / "reel.mp4").write_bytes(b"x")
    nuova(a, "a1.md", quando="2099-01-03T10:00+01:00", progetto="app-a")
    nuova(b, "b1.md", quando="2099-01-01T10:00+01:00", progetto="app-b")
    nuova(a, "a2.md", quando="2099-01-02T10:00+01:00", progetto="app-a")
    out = tmp_path / "lotto.html"
    assert run("lotto", a, b, "--da", "2099-01-01", "--a", "2099-01-31", "--out", out) == 0
    pagina = out.read_text(encoding="utf-8")
    teste = re.findall(r"<h2>(\d+)\. \w+ (\d\d/\d\d)", pagina)
    assert teste == [("1", "01/01"), ("2", "02/01"), ("3", "03/01")]


@pytest.mark.parametrize("chi", ['Ann "Z"', "Ann\nZ", "Ann\rZ"])
def test_approva_rifiuta_chi_con_virgolette_o_a_capo(repo, chi, capsys):
    f = nuova(repo)
    prima = f.read_bytes()
    assert run("approva", f, "--chi", chi) == 1
    assert "rifiutato" in capsys.readouterr().err
    assert f.read_bytes() == prima


def test_frontmatter_rotto_e_segnalato(repo):
    f = repo / "docs" / "social" / "uscite" / "rotta.md"
    f.write_text("senza frontmatter\n", encoding="utf-8")
    assert calendario.problemi(f)


def test_il_modello_di_scheda_si_legge():
    modello = Path(__file__).resolve().parent.parent / "modelli" / "uscita.md"
    campi, righe, fine = calendario.leggi(modello)
    assert campi["stato"] == "bozza"
    assert campi["formato"] in calendario.FORMATI
    assert len(calendario.blocchi_testo(righe, fine)) == 3


# --- casi di regressione ---------------------------------------

def test_transizioni_pubblicato_richiede_ok_valido(repo):
    f = nuova(repo)
    assert run("imposta", f, "stato=pubblicato") == 1          # bozza -> pubblicato
    run("approva", f, "--chi", "Redattore")
    f.write_text(f.read_text(encoding="utf-8").replace("Prima riga.", "Prima riga?"), encoding="utf-8")
    assert run("imposta", f, "stato=pubblicato") == 1          # impronta decaduta
    f.write_text(f.read_text(encoding="utf-8").replace("Prima riga?", "Prima riga."), encoding="utf-8")
    assert run("imposta", f, "stato=programmato") == 0
    assert run("imposta", f, "stato=pubblicato", "link=https://x.test/p") == 0
    assert run("imposta", f, "stato=misurato") == 0
    assert run("imposta", f, "stato=bozza") == 1               # misurato e' finale


def test_annullato_non_va_a_pubblicato(repo):
    f = nuova(repo, stato="annullato")
    assert run("imposta", f, "stato=pubblicato") == 1
    assert run("imposta", f, "stato=programmato") == 1
    assert run("imposta", f, "stato=bozza") == 0


def test_tabella_transizioni_coerente():
    for da, verso in calendario.TRANSIZIONI.items():
        assert da in calendario.STATI
        assert verso <= set(calendario.STATI)
        assert "approvato" not in verso
    assert "pubblicato" not in calendario.TRANSIZIONI["annullato"]


@pytest.mark.parametrize("campo,nuovo", [("progetto", "altraapp"), ("piattaforma", "facebook"),
                                         ("account", "@altro"), ("formato", "post")])
def test_destinazione_nell_impronta(repo, campo, nuovo, capsys):
    f = nuova(repo)
    run("approva", f, "--chi", "Redattore")
    assert run("controlla", f) == 0
    calendario.scrivi_campi(f, {campo: nuovo})
    assert run("controlla", f) == 1
    assert "APPROVAZIONE DECADUTA" in capsys.readouterr().out


@pytest.mark.parametrize("fence", ["```text", "```Testo", "``` testo", "```testi", "```TXT"])
def test_fence_simile_e_un_errore(repo, fence):
    f = nuova(repo)
    f.write_text(f.read_text(encoding="utf-8").replace("```testo", fence, 1), encoding="utf-8")
    assert any("simile" in p for p in calendario.problemi(f))
    assert run("approva", f, "--chi", "Redattore") == 1


def test_altri_fence_sono_ammessi(repo):
    f = nuova(repo)
    f.write_text(f.read_text(encoding="utf-8") + "\n```bash\necho ciao\n```\n", encoding="utf-8")
    assert calendario.problemi(f) == []


def test_chiave_duplicata_rifiutata(repo):
    f = nuova(repo)
    t = f.read_text(encoding="utf-8").replace("stato: bozza\n", "stato: bozza\nstato: approvato\n")
    f.write_text(t, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicata"):
        calendario.leggi(f)
    assert run("approva", f, "--chi", "Redattore") == 1


def test_bom_utf8_letto(repo):
    f = nuova(repo)
    f.write_bytes(b"\xef\xbb\xbf" + f.read_bytes())
    campi, _, _ = calendario.leggi(f)
    assert campi["progetto"] == "miaapp"
    assert run("approva", f, "--chi", "Redattore") == 0
    assert run("controlla", f) == 0


def test_scheda_corrotta_non_ferma_lotto_e_controlla(repo, tmp_path, capsys):
    nuova(repo)
    rotta = repo / "docs" / "social" / "uscite" / "rotta.md"
    rotta.write_text("---\nstato: bozza\n", encoding="utf-8")
    out = tmp_path / "lotto.html"
    assert run("lotto", repo, "--da", "2099-01-01", "--a", "2099-01-31", "--out", out) == 0
    pagina = out.read_text(encoding="utf-8")
    assert "SCHEDA ILLEGGIBILE" in pagina and "Prima riga." in pagina
    assert run("controlla", rotta) == 1
    assert "NON PRONTA: SCHEDA ILLEGGIBILE" in capsys.readouterr().out


def test_scrittura_atomica_non_lascia_temporanei(repo):
    f = nuova(repo)
    run("approva", f, "--chi", "Redattore")
    run("imposta", f, "link=https://x.test/p")
    assert [p.name for p in f.parent.iterdir()] == [f.name]


def test_postiz_rifiutato_finche_non_abilitato(repo, capsys, monkeypatch):
    monkeypatch.delenv("CALENDARIO_BACKEND_ABILITATI", raising=False)
    f = nuova(repo)
    calendario.scrivi_campi(f, {"backend": "postiz"})
    run("approva", f, "--chi", "Redattore")
    assert calendario.problemi(f) == []          # backend noto
    assert run("controlla", f) == 1
    assert "non abilitato" in capsys.readouterr().out


def test_postiz_abilitato_con_variabile_d_ambiente(repo, monkeypatch):
    monkeypatch.setenv("CALENDARIO_BACKEND_ABILITATI", "postiz")
    f = nuova(repo)
    calendario.scrivi_campi(f, {"backend": "postiz"})
    run("approva", f, "--chi", "Redattore")
    assert run("controlla", f) == 0


def test_postiz_abilitato_nell_insieme(repo, monkeypatch):
    monkeypatch.delenv("CALENDARIO_BACKEND_ABILITATI", raising=False)
    monkeypatch.setattr(calendario, "BACKEND_ABILITATI", calendario.BACKEND_ABILITATI | {"postiz"})
    f = nuova(repo)
    calendario.scrivi_campi(f, {"backend": "postiz"})
    run("approva", f, "--chi", "Redattore")
    assert run("controlla", f) == 0


def test_backend_sconosciuto_non_abilitato(repo, capsys, monkeypatch):
    monkeypatch.delenv("CALENDARIO_BACKEND_ABILITATI", raising=False)
    f = nuova(repo)
    calendario.scrivi_campi(f, {"backend": "inventato"})
    run("approva", f, "--chi", "Redattore")
    assert run("controlla", f) == 1
    assert "non abilitato" in capsys.readouterr().out


def test_impronta_indipendente_dal_separatore(repo):
    f = nuova(repo)
    prima, _ = calendario.impronta(f)
    calendario.scrivi_campi(f, {"asset": "[assets\\reel.mp4]"})
    dopo, mancanti = calendario.impronta(f)
    assert mancanti == [] and dopo == prima


def test_vista_da_config_scrive_vista_md(tmp_path, capsys):
    a = tmp_path / "repo-a"
    (a / "docs" / "social" / "uscite").mkdir(parents=True)
    (a / "docs" / "social" / "assets").mkdir()
    (a / "docs" / "social" / "assets" / "reel.mp4").write_bytes(b"x")
    nuova(a, "x.md")
    sessione = tmp_path / "sessione"
    sessione.mkdir()
    cfg = sessione / "progetti.txt"
    cfg.write_text("# repo seguiti\n../repo-a\n\n", encoding="utf-8")
    run("vista", "--config", cfg)
    vista = (sessione / "VISTA.md").read_text(encoding="utf-8")
    assert "x.md" in vista and "miaapp" in vista


# --- altri casi di regressione --------------------------------------------------

@pytest.mark.parametrize("stato", ["programmato", "pubblicato"])
@pytest.mark.parametrize("campo", ["account=@altro", "piattaforma=facebook", "formato=post",
                                   "progetto=altro", "asset=[assets/altro.mp4]"])
def test_stato_con_ok_e_campo_impronta_nella_stessa_chiamata(repo, stato, campo):
    f = nuova(repo)
    run("approva", f, "--chi", "Redattore")
    prima = f.read_bytes()
    assert run("imposta", f, f"stato={stato}", campo) == 1
    assert f.read_bytes() == prima


@pytest.mark.parametrize("coppia", ["link=https://x.test/p\nstato: pubblicato", "link=a\rb",
                                    "li\nnk=x", "stato\r=bozza"])
def test_a_capo_in_chiavi_e_valori_rifiutati(repo, coppia):
    f = nuova(repo)
    prima = f.read_bytes()
    assert run("imposta", f, coppia) == 1
    assert f.read_bytes() == prima


@pytest.mark.parametrize("fence", ["````testo", "~~~testo", "~~~ testo", "````text"])
def test_fence_quattro_backtick_o_tilde_errore(repo, fence):
    f = nuova(repo)
    f.write_text(f.read_text(encoding="utf-8").replace("```testo", fence, 1), encoding="utf-8")
    assert any("simile" in p for p in calendario.problemi(f))


def test_config_repo_mancante_e_virgolette(tmp_path, capsys):
    a = tmp_path / "repo a"
    (a / "docs" / "social" / "uscite").mkdir(parents=True)
    (a / "docs" / "social" / "assets").mkdir()
    (a / "docs" / "social" / "assets" / "reel.mp4").write_bytes(b"x")
    nuova(a, "x.md")
    cfg = tmp_path / "progetti.txt"
    cfg.write_text(f'"{a}"\n\'{tmp_path / "non-esiste"}\'\n', encoding="utf-8")
    assert run("vista", "--config", cfg) == 1
    vista = (tmp_path / "VISTA.md").read_text(encoding="utf-8")
    assert "x.md" in vista
    assert "ERRORE" in vista and "non-esiste" in vista


def test_config_inesistente_o_non_utf8_exit_2(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        run("vista", "--config", tmp_path / "manca.txt")
    assert e.value.code == 2
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe\x00perc\xe9orso\n")
    with pytest.raises(SystemExit) as e:
        run("vista", "--config", bad)
    assert e.value.code == 2
    assert "uso:" in capsys.readouterr().err


def test_vista_segnala_famiglia_senza_diffusione(repo, capsys):
    nuova(repo, "reel.md")
    run("vista", repo)
    assert "SENZA DIFFUSIONE" in capsys.readouterr().out


def test_vista_famiglia_con_diffusione_non_segnala(repo, capsys):
    nuova(repo, "reel.md")
    d = nuova(repo, "diffusione.md")
    calendario.scrivi_campi(d, {"formato": "diffusione"})
    run("vista", repo)
    assert "SENZA DIFFUSIONE" not in capsys.readouterr().out
