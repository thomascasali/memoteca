import json

import import_image


def test_import_copies_without_touching_the_original(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = tmp_path / "downloads" / "chatgpt-output.png"
    src.parent.mkdir()
    src.write_bytes(b"contenuto-immagine-originale")
    original_mtime = src.stat().st_mtime

    exit_code = import_image.main([str(src), "--use-case", "icon", "--name", "icona-palestra", "--source", "chatgpt"])
    assert exit_code == 0

    # l'originale esiste ancora, identico, mai spostato ne' cancellato
    assert src.exists()
    assert src.read_bytes() == b"contenuto-immagine-originale"
    assert src.stat().st_mtime == original_mtime

    out_files = list((tmp_path / "assets" / "generated" / "icon").glob("*-manual-v1.png"))
    assert len(out_files) == 1
    assert out_files[0].read_bytes() == b"contenuto-immagine-originale"
    assert out_files[0] != src


def test_import_writes_sidecar_with_source_and_prompt_from_handoff(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    handoff_dir = tmp_path / "assets" / "generated" / "logo"
    handoff_dir.mkdir(parents=True)
    handoff_md = handoff_dir / "20260928-logo-palestra-handoff-v1.md"
    handoff_md.write_text("# handoff", encoding="utf-8")
    handoff_md.with_suffix(".json").write_text(
        json.dumps({"mode": "handoff", "prompt": "logo minimalista per palestra"}), encoding="utf-8"
    )

    src = tmp_path / "img.png"
    src.write_bytes(b"bytes")

    exit_code = import_image.main(
        [
            str(src),
            "--use-case",
            "logo",
            "--source",
            "gemini",
            "--handoff",
            str(handoff_md),
        ]
    )
    assert exit_code == 0

    out_files = list((tmp_path / "assets" / "generated" / "logo").glob("*-manual-v1.png"))
    assert len(out_files) == 1
    sidecar = json.loads(out_files[0].with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["mode"] == "manual-import"
    assert sidecar["source"] == "gemini"
    assert sidecar["prompt"] == "logo minimalista per palestra"
    assert sidecar["original_file"] == str(src.resolve())
    assert sidecar["handoff"] == str(handoff_md.resolve())


def test_import_missing_file_errors_cleanly(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exit_code = import_image.main([str(tmp_path / "non-esiste.png"), "--use-case", "icon"])
    assert exit_code == 1


def test_import_never_overwrites_across_multiple_calls(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = tmp_path / "img.png"
    src.write_bytes(b"v1")

    import_image.main([str(src), "--use-case", "icon", "--name", "stesso-slug"])
    src.write_bytes(b"v2")
    import_image.main([str(src), "--use-case", "icon", "--name", "stesso-slug"])

    out_files = sorted((tmp_path / "assets" / "generated" / "icon").glob("*.png"))
    assert len(out_files) == 2
    assert out_files[0].read_bytes() == b"v1"
    assert out_files[1].read_bytes() == b"v2"
