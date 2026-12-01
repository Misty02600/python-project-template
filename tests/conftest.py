from __future__ import annotations

import shutil
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolate_generated_project_python(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UV_PYTHON", raising=False)


@pytest.fixture
def template_snapshot(tmp_path: Path) -> Path:
    snapshot = tmp_path / "template-source"
    snapshot.mkdir()
    shutil.copy2(REPOSITORY_ROOT / "copier.yml", snapshot)
    shutil.copytree(REPOSITORY_ROOT / "full", snapshot / "full")
    return snapshot
