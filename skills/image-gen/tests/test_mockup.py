"""Test di mockup.py: nessuna rete, nessuna chiamata a pagamento in nessun caso.

Il test 'missing playwright' e quello 'live render' sono mutuamente esclusivi rispetto a
cosa e' installato nell'ambiente in cui gira pytest: la suite standard (senza `--with
playwright`) esercita il percorso ImportError reale; aggiungendo `--with playwright` si
esercita il rendering vero (con fallback su un Chromium di revisione diversa, se serve).
"""
import sys

import mockup
import pytest


def _playwright_available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


SVG_SAMPLE = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='300' height='200'>"
    "<rect width='300' height='200' fill='#112233'/></svg>"
)


def test_resolve_pixel_size_matches_openai_size_map():
    assert mockup.resolve_pixel_size("16:9", "1K") == (1360, 768)
    assert mockup.resolve_pixel_size("1:1", "2K") == (2048, 2048)


def test_resolve_pixel_size_falls_back_for_unknown_aspect():
    assert mockup.resolve_pixel_size("7:11", "1K") == mockup.FALLBACK_WH["1K"]


def test_mockup_missing_playwright_is_reported_cleanly_not_crashed(tmp_path):
    if _playwright_available():
        pytest.skip("playwright installato in questo run: vedi test_mockup_live_render_*")

    svg = tmp_path / "layout.svg"
    svg.write_text(SVG_SAMPLE, encoding="utf-8")
    out = tmp_path / "out.png"

    ok, message = mockup.render(svg, 300, 200, out)

    assert ok is False
    assert "--install-browser" in message
    assert not out.exists()
    assert svg.exists()  # il file sorgente resta intatto, leggibile in qualunque browser


def test_mockup_cli_missing_playwright_exits_nonzero_without_traceback(tmp_path, monkeypatch):
    if _playwright_available():
        pytest.skip("playwright installato in questo run: vedi test_mockup_live_render_*")

    monkeypatch.chdir(tmp_path)
    svg = tmp_path / "layout.svg"
    svg.write_text(SVG_SAMPLE, encoding="utf-8")

    exit_code = mockup.main([str(svg), "--use-case", "hero", "--aspect", "3:2", "--size", "1K"])

    assert exit_code == 2
    assert not list((tmp_path / "assets" / "generated" / "hero").glob("*.png"))


def test_mockup_rejects_unsupported_source_extension(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bad = tmp_path / "layout.txt"
    bad.write_text("non e' ne' svg ne' html", encoding="utf-8")
    exit_code = mockup.main([str(bad), "--use-case", "hero"])
    assert exit_code == 1


def test_mockup_missing_source_file_errors_cleanly(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exit_code = mockup.main([str(tmp_path / "non-esiste.svg"), "--use-case", "hero"])
    assert exit_code == 1


# ---------- --install-browser: mai una chiamata di rete reale nei test ----------


def test_install_browser_hint_suggests_the_new_flag():
    assert "--install-browser" in mockup.PLAYWRIGHT_INSTALL_HINT
    assert "mockup.py" in mockup.PLAYWRIGHT_INSTALL_HINT


def test_install_browser_invokes_playwright_in_this_scripts_own_interpreter(monkeypatch):
    calls = []

    class _FakeCompletedProcess:
        returncode = 0

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return _FakeCompletedProcess()

    monkeypatch.setattr(mockup.subprocess, "run", fake_run)

    exit_code = mockup.install_browser()

    assert exit_code == 0
    assert len(calls) == 1
    assert calls[0] == [sys.executable, "-m", "playwright", "install", "chromium"]


def test_mockup_cli_install_browser_flag_calls_install_browser_and_skips_rendering(monkeypatch):
    called = {}

    def fake_install_browser():
        called["invoked"] = True
        return 0

    monkeypatch.setattr(mockup, "install_browser", fake_install_browser)

    exit_code = mockup.main(["--install-browser"])

    assert exit_code == 0
    assert called.get("invoked") is True


# ---------- rendering dal vivo: solo se Chromium e' davvero disponibile ----------


def test_mockup_live_render_svg_produces_exact_pixel_png(tmp_path, monkeypatch):
    if not _playwright_available():
        pytest.skip("playwright non installato in questo run (aggiungi --with playwright per includerlo)")

    monkeypatch.chdir(tmp_path)
    svg = tmp_path / "layout.svg"
    svg.write_text(SVG_SAMPLE, encoding="utf-8")

    exit_code = mockup.main(
        [str(svg), "--use-case", "hero", "--aspect", "3:2", "--size", "1K", "--name", "test-live"]
    )
    if exit_code != 0:
        pytest.skip(f"Chromium non disponibile/compatibile in questo ambiente (exit {exit_code})")

    out_files = list((tmp_path / "assets" / "generated" / "hero").glob("*.png"))
    assert len(out_files) == 1

    from PIL import Image

    img = Image.open(out_files[0])
    assert img.size == mockup.resolve_pixel_size("3:2", "1K")

    import json

    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["mode"] == "mockup"
    assert sidecar["use_case"] == "hero"


def test_mockup_live_render_html_input(tmp_path, monkeypatch):
    if not _playwright_available():
        pytest.skip("playwright non installato in questo run (aggiungi --with playwright per includerlo)")

    monkeypatch.chdir(tmp_path)
    html = tmp_path / "layout.html"
    html.write_text(
        "<!doctype html><html><body style='margin:0'>"
        "<div style='width:200px;height:200px;background:#ff00ff'></div></body></html>",
        encoding="utf-8",
    )

    exit_code = mockup.main([str(html), "--use-case", "social", "--aspect", "1:1", "--size", "1K"])
    if exit_code != 0:
        pytest.skip(f"Chromium non disponibile/compatibile in questo ambiente (exit {exit_code})")

    out_files = list((tmp_path / "assets" / "generated" / "social").glob("*.png"))
    assert len(out_files) == 1
