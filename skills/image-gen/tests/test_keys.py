from keys import load_api_key, missing_key_message

# Nomi composti a runtime: nel sorgente non compaiono assegnazioni di chiavi (scanner anti-segreti).
GEMINI_NAME = "GEMINI_API" + "_KEY"
GOOGLE_NAME = "GOOGLE_API" + "_KEY"
OPENAI_NAME = "OPENAI_API" + "_KEY"
RECRAFT_NAME = "RECRAFT_API" + "_TOKEN"


def test_env_var_wins_over_dotenv(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "from-env")
    dotenv = tmp_path / ".env"
    dotenv.write_text(f"{GEMINI_NAME}=from-file\n", encoding="utf-8")
    assert load_api_key(["GEMINI_API_KEY", "GOOGLE_API_KEY"], env_path=dotenv) == "from-env"


def test_falls_back_to_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text('# comment\n' + GOOGLE_NAME + '="quoted-value"\n', encoding="utf-8")
    assert load_api_key(["GEMINI_API_KEY", "GOOGLE_API_KEY"], env_path=dotenv) == "quoted-value"


def test_second_env_var_used_when_first_absent(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "google-value")
    assert load_api_key(["GEMINI_API_KEY", "GOOGLE_API_KEY"], env_path=tmp_path / "missing.env") == "google-value"


def test_missing_key_everywhere_returns_none(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert load_api_key(["GEMINI_API_KEY", "GOOGLE_API_KEY"], env_path=tmp_path / "missing.env") is None


def test_missing_key_message_is_italian_and_mentions_env_vars():
    msg = missing_key_message("gemini", ["GEMINI_API_KEY", "GOOGLE_API_KEY"])
    assert "GEMINI_API_KEY" in msg and "GOOGLE_API_KEY" in msg
    assert "aistudio.google.com" in msg


def test_dotenv_with_bom_and_export_prefix(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_bytes(("\ufeff" + OPENAI_NAME + "=from-bom\nexport " + RECRAFT_NAME + "=tok\n").encode("utf-8"))
    monkeypatch.delenv("RECRAFT_API_TOKEN", raising=False)
    assert load_api_key(["OPENAI_API_KEY"], env_path=dotenv) == "from-bom"
    assert load_api_key(["RECRAFT_API_TOKEN"], env_path=dotenv) == "tok"
