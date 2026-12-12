import json

import naming


def test_slugify_basic():
    assert naming.slugify("Logo minimalista Centro Sportivo") == "logo-minimalista-centro-sportivo"


def test_slugify_truncates_and_strips_symbols():
    slug = naming.slugify("Un prompt! con, punteggiatura? e parole extra oltre il limite", max_words=4)
    assert slug == "un-prompt-con-punteggiatura"


def test_slugify_empty_falls_back():
    assert naming.slugify("   ") == "immagine"


def test_next_version_path_never_overwrites(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    p1 = naming.next_version_path(d, "20260927", "logo", "pro", "png")
    p1.write_bytes(b"x")
    p2 = naming.next_version_path(d, "20260927", "logo", "pro", "png")
    assert p1 != p2
    assert p1.name == "20260927-logo-pro-v1.png"
    assert p2.name == "20260927-logo-pro-v2.png"
    assert not p2.exists()


def test_reserve_next_version_writes_bytes_atomically(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    p = naming.reserve_next_version(d, "20260927", "logo", "pro", "png", b"hello")
    assert p.name == "20260927-logo-pro-v1.png"
    assert p.read_bytes() == b"hello"


def test_reserve_next_version_never_overwrites(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    p1 = naming.reserve_next_version(d, "20260927", "logo", "pro", "png", b"first")
    p2 = naming.reserve_next_version(d, "20260927", "logo", "pro", "png", b"second")
    assert p1 != p2
    assert p1.read_bytes() == b"first"
    assert p2.read_bytes() == b"second"


def test_reserve_next_version_retries_on_race(tmp_path, monkeypatch):
    """Un'altra invocazione crea v1 tra il controllo e la open('xb'): deve ripiegare su v2
    invece di sollevare FileExistsError o sovrascrivere."""
    d = tmp_path / "out"
    d.mkdir()

    real_open = open
    calls = {"n": 0}

    def flaky_open(path, mode, *a, **kw):
        if calls["n"] == 0 and str(path).endswith("-v1.png"):
            calls["n"] += 1
            # un'altra invocazione "vince la corsa" e crea v1 per prima
            real_open(path, "wb").write(b"vinto-da-un-altro-processo")
            raise FileExistsError()
        return real_open(path, mode, *a, **kw)

    monkeypatch.setattr(naming, "open", flaky_open, raising=False)
    p = naming.reserve_next_version(d, "20260927", "logo", "pro", "png", b"il-mio-contenuto")

    assert p.name == "20260927-logo-pro-v2.png"
    assert p.read_bytes() == b"il-mio-contenuto"
    assert (d / "20260927-logo-pro-v1.png").read_bytes() == b"vinto-da-un-altro-processo"


def test_sidecar_written_next_to_image(tmp_path):
    img_path = tmp_path / "img-v1.png"
    img_path.write_bytes(b"fake")
    sidecar = naming.write_sidecar(img_path, {"prompt": "ciao", "model": "gemini-3-pro-image"})
    assert sidecar == img_path.with_suffix(".json")
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    assert data["prompt"] == "ciao"
    assert data["model"] == "gemini-3-pro-image"


def test_next_version_skips_slot_whose_sidecar_exists(tmp_path):
    # un .svg v1 (con sidecar v1.json) non deve far finire un .png su v1:
    # il suo sidecar sovrascriverebbe quello dello svg
    (tmp_path / "20260927-logo-fast-v1.svg").write_bytes(b"<svg/>")
    (tmp_path / "20260927-logo-fast-v1.json").write_text("{}", encoding="utf-8")
    path = naming.next_version_path(tmp_path, "20260927", "logo", "fast", "png")
    assert path.name == "20260927-logo-fast-v2.png"
