import pytest

import style


def test_apply_style_substitutes_subject(tmp_path):
    styles_dir = tmp_path / "styles"
    styles_dir.mkdir()
    (styles_dir / "flat-illustration.md").write_text(
        "Flat illustration style, bold colors. Subject: {subject}.", encoding="utf-8"
    )
    result = style.apply_style("a cat riding a bike", "flat-illustration", styles_dir)
    assert result == "Flat illustration style, bold colors. Subject: a cat riding a bike."


def test_apply_style_with_explicit_path(tmp_path):
    custom = tmp_path / "my-style.md"
    custom.write_text("Custom: {subject}", encoding="utf-8")
    result = style.apply_style("logo", str(custom), tmp_path / "unused-styles-dir")
    assert result == "Custom: logo"


def test_apply_style_without_placeholder_appends_subject(tmp_path):
    styles_dir = tmp_path / "styles"
    styles_dir.mkdir()
    (styles_dir / "no-placeholder.md").write_text("General mood board style.", encoding="utf-8")
    result = style.apply_style("hero image", "no-placeholder", styles_dir)
    assert result == "General mood board style.\n\nSoggetto: hero image"


def test_apply_style_none_returns_prompt_unchanged(tmp_path):
    assert style.apply_style("just a prompt", None, tmp_path) == "just a prompt"


def test_unknown_style_raises(tmp_path):
    styles_dir = tmp_path / "styles"
    styles_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        style.apply_style("x", "does-not-exist", styles_dir)
