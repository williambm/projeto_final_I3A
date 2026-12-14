import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture(autouse=True)
def sem_token_real(monkeypatch, tmp_path):
    """Nenhum teste enxerga o token nem a chave da máquina."""
    monkeypatch.delenv("UNESP_API_KEY", raising=False)
    # nem os registros do Codex
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    monkeypatch.delenv("CODEX_PROVEDOR", raising=False)
    monkeypatch.delenv("LITELLM_URL", raising=False)
    monkeypatch.delenv("GITLAB_TOKEN", raising=False)
    monkeypatch.delenv("GITLAB_URL", raising=False)
