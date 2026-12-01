import json
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest
import yaml

from .support import render, run

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("kind", ["application", "cli", "library"])
def test_generated_project(template_snapshot: Path, tmp_path: Path, kind: str) -> None:
    project = tmp_path / kind
    repo = "a-long-repository-name-for-a-distributable-python-project"
    module = "a_separately_named_python_module_for_the_generated_project"
    application = kind == "application"
    render(
        template_snapshot,
        project,
        project_kind=kind,
        python_version="3.13",
        repo_name=repo,
        module_name=module,
    )

    config = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["project"]["requires-python"] == (
        "==3.13.*" if application else ">=3.11"
    )
    assert config["tool"]["commitizen"]["version_provider"] == (
        "uv" if application else "pep621"
    )
    pyright = json.loads((project / "pyrightconfig.json").read_bytes())
    assert pyright["pythonVersion"] == ("3.13" if application else "3.11")
    assert pyright["include"] == ["src"]
    package = project / "src" / module
    assert (package / "cli.py").exists() == (kind == "cli")
    assert (package / "__main__.py").exists() == (kind == "cli")
    assert (package / "py.typed").exists() == (kind == "library")
    assert (project / ".python-version").exists() == application

    uninstalled = run(sys.executable, "-m", "pytest", cwd=project, check=False)
    assert uninstalled.returncode != 0
    assert f"No module named '{module}'" in uninstalled.stdout
    run("git", "init", cwd=project)
    ignored = run("git", "check-ignore", "-q", "uv.lock", cwd=project, check=False)
    assert ignored.returncode == (1 if application else 0)
    run("uv", "sync", "--all-groups", "--all-extras", cwd=project)
    run("uv", "run", "--no-sync", "ruff", "check", ".", cwd=project)
    run("uv", "run", "--no-sync", "ruff", "format", "--check", ".", cwd=project)
    run("uv", "run", "--no-sync", "basedpyright", cwd=project)
    run("uv", "run", "--no-sync", "pytest", cwd=project)
    if kind == "cli":
        run("uv", "run", "--no-sync", repo, "--help", cwd=project)

    run("uv", "build", "--no-sources", cwd=project)
    (wheel,) = (project / "dist").glob("*.whl")
    (sdist,) = (project / "dist").glob("*.tar.gz")
    with zipfile.ZipFile(wheel) as archive:
        assert f"{module}/__init__.py" in archive.namelist()
        assert any(
            p.endswith(".dist-info/licenses/LICENSE") for p in archive.namelist()
        )
    with tarfile.open(sdist) as archive:
        assert any(p.endswith(f"/src/{module}/__init__.py") for p in archive.getnames())

    assert_workflows(project, application=application)


def assert_workflows(project: Path, *, application: bool) -> None:
    """检查渲染后的 CI 安装策略、版本矩阵与发布权限。"""
    workflows = project / ".github/workflows"
    ci = yaml.safe_load((workflows / "ci.yml").read_bytes())["jobs"]
    test = ci["test"]
    sync_steps = [
        s["run"].split()
        for s in test["steps"]
        if s.get("run", "").startswith("uv sync ")
    ]
    (sync,) = sync_steps
    assert sync[sync.index("--group") + 1] == "test"
    assert "--all-extras" not in sync
    assert ("--locked" in sync) == application
    (type_sync,) = [
        s["run"].split()
        for s in ci["basedpyright"]["steps"]
        if s.get("run", "").startswith("uv sync ")
    ]
    assert "--all-extras" in type_sync
    assert type_sync[type_sync.index("--group") + 1] == "type"
    if application:
        assert "strategy" not in test
    else:
        (setup,) = [
            step
            for step in test["steps"]
            if step.get("uses", "").startswith("astral-sh/setup-uv@")
        ]
        assert setup["with"]["python-version"] == "${{ matrix.python-version }}"
        assert test["strategy"]["matrix"]["python-version"] == [
            "3.11",
            "3.12",
            "3.13",
            "3.14",
        ]
    release = yaml.safe_load((workflows / "release.yml").read_bytes())["jobs"]
    assert release["validate"]["permissions"] == {"contents": "read"}
    assert release["github-release"]["permissions"] == {"contents": "write"}
    assert ("publish-pypi" in release) != application
    if application:
        assert release["github-release"]["needs"] == "validate"
    else:
        assert release["publish-pypi"]["permissions"] == {"id-token": "write"}
        assert release["publish-pypi"]["needs"] == "validate"
        assert release["github-release"]["needs"] == ["validate", "publish-pypi"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("module_name", "class"),
        ("module_name", "json"),
        ("module_name", "annotationlib"),
        ("repo_owner", "a" * 40),
        ("repo_owner", "bad--owner"),
        ("repo_name", "a" * 101),
        ("author_name", " "),
        ("author_email", "invalid"),
        ("python_version", "3.10"),
    ],
)
def test_copier_rejects_invalid_identity(
    template_snapshot: Path, tmp_path: Path, key: str, value: str
) -> None:
    destination = tmp_path / "invalid"
    with pytest.raises(ValueError, match=key):
        render(
            template_snapshot, destination, project_kind="application", **{key: value}
        )
    assert not destination.exists()


def test_derived_names_and_author_metadata(
    template_snapshot: Path, tmp_path: Path
) -> None:
    project = tmp_path / ("example-" + "a" * 92)
    author = 'Template "Author"'
    render(template_snapshot, project, author_name=author, repo_owner="a" + "-b" * 19)
    config = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["project"]["name"] == project.name
    assert config["project"]["authors"][0]["name"] == author
    module = project.name.replace("-", "_")
    assert (project / "src" / module / "__init__.py").is_file()
