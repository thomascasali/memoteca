import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import keys  # noqa: E402
import model_cache  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_model_cache(tmp_path, monkeypatch):
    """Nessun test deve leggere/scrivere la cache reale dell'utente su disco."""
    fake_dir = tmp_path / "model-cache"
    monkeypatch.setattr(model_cache, "cache_dir", lambda: fake_dir)


@pytest.fixture(autouse=True)
def _isolated_claude_env(tmp_path, monkeypatch):
    """Nessun test deve leggere il vero ~/.claude/.env della macchina che esegue i test."""
    monkeypatch.setattr(keys, "CLAUDE_ENV_PATH", tmp_path / "no-such-claude-env" / ".env")
