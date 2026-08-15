from __future__ import annotations

import json
import re
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEST_REPO_OWNER = "TemplateTest"
pytestmark = pytest.mark.integration


def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, cwd=cwd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        command = " ".join(args)
        pytest.fail(
            f"command failed ({result.returncode}): {command}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def copier(*args: str, cwd: Path | None = None) -> None:
    run(sys.executable, "-m", "copier", *args, cwd=cwd)


def render(
    template: Path,
    destination: Path,
    *,
    project_kind: str = "cli",
    python_version: str = "3.11",
    repo_owner: str = TEST_REPO_OWNER,
    repo_name: str = "example-project",
    module_name: str = "example_project",
    author_name: str = "Template Author",
    author_email: str = "author@example.com",
) -> None:
    copier(
        "copy",
        "--defaults",
        "--data",
        f"project_kind={project_kind}",
        "--data",
        f"python_version={python_version}",
        "--data",
        f"repo_owner={repo_owner}",
        "--data",
        f"repo_name={repo_name}",
        "--data",
        f"module_name={module_name}",
        "--data",
        f"author_name={author_name}",
        "--data",
        f"author_email={author_email}",
        str(template),
        str(destination),
    )


def copy_result(
    template: Path,
    destination: Path,
    *answers: str,
) -> subprocess.CompletedProcess[str]:
    arguments = ["copy", "--defaults"]
    for answer in answers:
        arguments.extend(("--data", answer))
    arguments.extend((str(template), str(destination)))
    return subprocess.run(
        (sys.executable, "-m", "copier", *arguments),
        check=False,
        text=True,
        capture_output=True,
    )


def read_pyproject(project: Path) -> dict[str, Any]:
    with (project / "pyproject.toml").open("rb") as file:
        return tomllib.load(file)


def read_pyrightconfig(project: Path) -> dict[str, Any]:
    return json.loads((project / "pyrightconfig.json").read_text(encoding="utf-8"))


def action_refs(workflow: str, repository: str) -> list[str]:
    return re.findall(
        rf"^\s*(?:-\s+)?uses:\s+{re.escape(repository)}@([^\s#]+)",
        workflow,
        flags=re.MULTILINE,
    )


def assert_action_refs(
    workflow: str,
    repository: str,
    *,
    count: int,
    exact_semver: bool = False,
) -> None:
    refs = action_refs(workflow, repository)
    assert len(refs) == count
    pattern = r"v\d+\.\d+\.\d+" if exact_semver else r"v\d+"
    assert all(re.fullmatch(pattern, ref) for ref in refs)


def assert_pyright_scope(project: Path) -> None:
    base = json.loads((project / "pyright.base.json").read_text(encoding="utf-8"))
    assert base["include"] == ["src"]
    assert "executionEnvironments" not in read_pyrightconfig(project)


def assert_dependency_groups(configuration: dict[str, Any]) -> None:
    groups = configuration["dependency-groups"]
    assert set(groups) == {"dev", "lint", "test", "type"}
    for name in ("lint", "test", "type"):
        assert {"include-group": name} in groups["dev"]
    assert groups["lint"] == ["ruff>=0.15.0,<1.0.0"]
    assert groups["test"] == ["pytest>=9.0.0,<10.0.0"]
    assert groups["type"] == ["basedpyright>=1.39.0,<2.0.0"]


def assert_build_backend(configuration: dict[str, Any], module_name: str) -> None:
    uv_configuration = configuration["tool"]["uv"]
    assert "required-version" not in uv_configuration
    assert uv_configuration["build-backend"] == {"module-name": module_name}


def assert_modern_justfile(path: Path) -> None:
    justfile = path.read_text(encoding="utf-8")
    assert 'set minimum-version := "1.56.0"' in justfile
    assert (
        '[windows]\nset shell := ["pwsh", "-NoProfile", "-CommandWithArgs"]' in justfile
    )
    assert "set default-list" in justfile
    assert "set lazy" in justfile
    assert 'uv := require("uv")' in justfile
    assert '{{ assert(uv != "") }}uv ' in justfile
    assert '[group("quality")]' in justfile
    assert "windows-shell" not in justfile
    assert "\ndefault:\n" not in justfile


def initialize_project_snapshot(project: Path) -> None:
    run("git", "init", "-b", "main", cwd=project)
    run("git", "config", "user.name", "Template Test", cwd=project)
    run("git", "config", "user.email", "template@example.invalid", cwd=project)
    run("git", "config", "commit.gpgsign", "false", cwd=project)
    run("git", "add", ".", cwd=project)
    run("git", "commit", "-m", "test generated snapshot", cwd=project)


def assert_hooks_keep_snapshot_clean(
    project: Path,
    *,
    tracks_uv_lock: bool,
) -> None:
    initialize_project_snapshot(project)
    tracked_lock = run("git", "ls-files", "--", "uv.lock", cwd=project)
    assert bool(tracked_lock.stdout.strip()) is tracks_uv_lock
    if not tracks_uv_lock:
        run("git", "check-ignore", "--quiet", "uv.lock", cwd=project)

    run("uv", "run", "--no-sync", "prek", "run", "--all-files", cwd=project)
    assert run("git", "status", "--short", cwd=project).stdout == ""


def assert_conflict_hook_rejects_markers(project: Path) -> None:
    conflict = project / "unresolved-conflict.txt"
    conflict.write_text(
        "<<<<<<< current\ncurrent\n=======\nincoming\n>>>>>>> template\n",
        encoding="utf-8",
    )
    run("git", "add", conflict.name, cwd=project)

    result = subprocess.run(
        (
            "uv",
            "run",
            "--no-sync",
            "prek",
            "run",
            "check-merge-conflict",
            "--files",
            conflict.name,
        ),
        cwd=project,
        check=False,
        text=True,
        capture_output=True,
    )

    output = (result.stdout + result.stderr).lower()
    assert result.returncode != 0
    assert "hook id: check-merge-conflict" in output
    assert "merge conflict string" in output
    run("git", "reset", "--", conflict.name, cwd=project)
    conflict.unlink()
    assert run("git", "status", "--short", cwd=project).stdout == ""


def assert_rendered_project(
    project: Path,
    *,
    tracks_uv_lock: bool,
    expected_python_version: str,
) -> None:
    assert_modern_justfile(project / "justfile")
    assert (project / ".gitattributes").read_text(encoding="utf-8") == (
        "* text=auto eol=lf\n"
    )
    issue_form = (project / ".github/ISSUE_TEMPLATE/bug-report.yml").read_text(
        encoding="utf-8"
    )
    assert "name: Bug 反馈" in issue_form
    assert "id: describe" in issue_form
    assert "id: reproduction" in issue_form
    assert "id: expected" in issue_form
    assert "id: logs" in issue_form
    assert "description" not in read_pyproject(project)["project"]
    pytest_configuration = (project / "pytest.ini").read_text(encoding="utf-8")
    assert "pythonpath" not in pytest_configuration

    uninstalled_test = subprocess.run(
        (sys.executable, "-m", "pytest", "-q"),
        cwd=project,
        check=False,
        text=True,
        capture_output=True,
    )
    assert uninstalled_test.returncode != 0
    assert "ModuleNotFoundError: No module named 'example_project'" in (
        uninstalled_test.stdout + uninstalled_test.stderr
    )

    assert not (project / "uv.lock").exists()
    if tracks_uv_lock:
        run("uv", "lock", cwd=project)
        run("uv", "sync", "--locked", cwd=project)
    else:
        run("uv", "sync", cwd=project)
    assert (project / "uv.lock").is_file()

    ruff_settings = run(
        "uv", "run", "--no-sync", "ruff", "check", "--show-settings", ".", cwd=project
    ).stdout
    assert (
        f"linter.unresolved_target_version = {expected_python_version}" in ruff_settings
    )
    assert (
        f"formatter.unresolved_target_version = {expected_python_version}"
        in ruff_settings
    )

    run("uv", "run", "--no-sync", "ruff", "check", ".", cwd=project)
    run("uv", "run", "--no-sync", "ruff", "format", "--check", ".", cwd=project)
    run("uv", "run", "--no-sync", "basedpyright", cwd=project)
    run("uv", "run", "--no-sync", "pytest", "-q", cwd=project)
    assert_hooks_keep_snapshot_clean(project, tracks_uv_lock=tracks_uv_lock)


def assert_distribution_license(project: Path) -> None:
    configuration = read_pyproject(project)["project"]
    assert configuration["license"] == "MIT"
    assert configuration["license-files"] == ["LICENSE"]

    run("uv", "build", "--no-sources", cwd=project)
    wheels = list((project / "dist").glob("*.whl"))
    sdists = list((project / "dist").glob("*.tar.gz"))
    assert len(wheels) == 1
    assert len(sdists) == 1

    with zipfile.ZipFile(wheels[0]) as wheel:
        assert wheel.testzip() is None
        wheel_files = wheel.namelist()
        metadata_path = next(
            path for path in wheel_files if path.endswith(".dist-info/METADATA")
        )
        metadata_lines = wheel.read(metadata_path).decode("utf-8").splitlines()
        assert any(path.endswith(".dist-info/licenses/LICENSE") for path in wheel_files)
        assert "License-Expression: MIT" in metadata_lines
        assert "License-File: LICENSE" in metadata_lines

    with tarfile.open(sdists[0], "r:gz") as sdist:
        members = sdist.getmembers()
        assert members
        assert all(
            not PurePosixPath(member.name).is_absolute()
            and ".." not in PurePosixPath(member.name).parts
            for member in members
        )
        assert any(path.endswith("/LICENSE") for path in sdist.getnames())


def assert_ci_workflow(project: Path, *, application: bool) -> None:
    workflow = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert isinstance(yaml.safe_load(workflow), dict)
    assert "{%" not in workflow
    assert "# renovate:" not in workflow
    assert "  ruff:\n" in workflow
    assert "  basedpyright:\n" in workflow
    assert "  test:\n" in workflow
    assert "group: ci-${{ github.workflow }}-${{ github.ref }}" in workflow
    assert "cancel-in-progress: true" in workflow
    locked = "--locked " if application else ""
    assert f"uv sync {locked}--only-group lint" in workflow
    assert f"uv sync {locked}--no-dev --group type" in workflow
    assert f"uv sync {locked}--no-dev --group test" in workflow
    assert_action_refs(workflow, "actions/checkout", count=3)
    assert workflow.count("persist-credentials: false") == 3
    assert_action_refs(workflow, "astral-sh/setup-uv", count=3, exact_semver=True)
    uv_versions = re.findall(r'^\s+version: "(\d+\.\d+\.\d+)"$', workflow, re.MULTILINE)
    assert len(uv_versions) == 3
    assert workflow.count("run: uv run --no-sync pytest") == 1
    assert "uv build" not in workflow
    assert not (project / ".github/workflows/quality.yml").exists()
    assert not (project / ".github/workflows/compatibility.yml").exists()

    if application:
        assert workflow.count("run: uv python install") == 3
        assert "matrix:" not in workflow
        assert "python-version:" not in workflow
    else:
        assert "uv sync --locked" not in workflow
        assert "uv python install" not in workflow
        assert workflow.count('python-version: "3.11"') == 2
        assert 'python-version: ["3.11", "3.12", "3.13", "3.14"]' in workflow
        assert "python-version: ${{ matrix.python-version }}" in workflow


def assert_commitizen_release(project: Path, *, tracks_uv_lock: bool) -> None:
    configuration = read_pyproject(project)["tool"]["commitizen"]
    expected_provider = "uv" if tracks_uv_lock else "pep621"
    assert configuration["version_provider"] == expected_provider
    assert configuration["annotated_tag"] is True

    justfile = (project / "justfile").read_text(encoding="utf-8")
    assert 'shell("git branch --show-current")' in justfile
    assert '== "main"' in justfile
    assert (
        '[confirm("确认在 main 上创建版本提交和 annotated tag，'
        '并整体原子推送到 origin？")]' in justfile
    )
    assert '{{ assert(git != "") }}' in justfile
    assert "uv run cz bump --yes" in justfile
    assert "git push --atomic --follow-tags origin HEAD" in justfile
    assert "push-release:" not in justfile
    assert "git show-ref --verify --quiet" not in justfile
    assert "cz version --project --tag" not in justfile
    assert "scripts/bump.py" not in justfile
    assert not (project / "scripts/bump.py").exists()


def assert_release_workflow(
    project: Path,
    *,
    publishes_to_pypi: bool,
) -> None:
    workflow = (project / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert isinstance(yaml.safe_load(workflow), dict)
    assert "# renovate:" not in workflow
    assert "permissions: {}" in workflow
    assert_action_refs(workflow, "actions/checkout", count=1)
    assert workflow.count("persist-credentials: false") == 1
    expected_setup_uv = 2 if publishes_to_pypi else 1
    assert_action_refs(
        workflow,
        "astral-sh/setup-uv",
        count=expected_setup_uv,
        exact_semver=True,
    )
    uv_versions = re.findall(r'^\s+version: "(\d+\.\d+\.\d+)"$', workflow, re.MULTILINE)
    assert len(uv_versions) == expected_setup_uv
    assert workflow.count("enable-cache: false") == expected_setup_uv
    assert_action_refs(workflow, "actions/upload-artifact", count=1)
    expected_downloads = 2 if publishes_to_pypi else 1
    assert_action_refs(workflow, "actions/download-artifact", count=expected_downloads)
    assert "softprops/action-gh-release" not in workflow
    assert "orhun/git-cliff-action" not in workflow
    assert "${{ github.event.repository.name }}" in workflow
    assert "release-notes.md" in workflow
    assert "{%" not in workflow
    assert 'git cat-file -t "refs/tags/$GITHUB_REF_NAME"' in workflow
    assert 'git merge-base --is-ancestor "$GITHUB_SHA" "origin/main"' in workflow
    assert "uv build --no-sources" in workflow
    assert "TWINE_VERSION" not in workflow
    assert "twine check" not in workflow
    assert "wheel.testzip()" in workflow
    assert 'tarfile.open(sdist_path, "r:gz")' in workflow
    assert "actions/upload-artifact" in workflow
    assert "release-${{ github.sha }}" in workflow
    assert ("uv publish --trusted-publishing always" in workflow) is publishes_to_pypi
    assert ("id-token: write" in workflow) is publishes_to_pypi
    assert ("environment:\n      name: release" in workflow) is publishes_to_pypi
    assert workflow.count("contents: read") == 1
    assert workflow.count("contents: write") == 1
    assert 'gh release create "$RELEASE_TAG"' in workflow
    assert "--verify-tag" in workflow
    assert "Smoke test CLI distributions" not in workflow
    assert "Smoke test library distributions" not in workflow
    assert "uv run --isolated --no-project" not in workflow
    assert "release-artifact/*.whl" in workflow
    assert "release-artifact/*.tar.gz" in workflow
    assert ('python-version: "3.11"' in workflow) is publishes_to_pypi
    assert ("run: uv python install" in workflow) is (not publishes_to_pypi)
    expected_sync = (
        "uv sync --all-groups" if publishes_to_pypi else "uv sync --locked --all-groups"
    )
    assert expected_sync in workflow
    if publishes_to_pypi:
        assert workflow.index("Validate distribution artifacts") < workflow.index(
            "Publish with PyPI Trusted Publishing"
        )
        assert "needs: [validate, publish-pypi]" in workflow
    else:
        assert "publish-pypi:" not in workflow
        assert "needs: [validate, publish-pypi]" not in workflow

    readme = (project / "README.md").read_text(encoding="utf-8")
    assert "just bump" in readme
    assert "just push-release" not in readme
    assert ("Trusted Publisher" in readme) is publishes_to_pypi
    assert ("`release.yml`" in readme) is publishes_to_pypi
    assert ("environment 填写 `release`" in readme) is publishes_to_pypi


def assert_python_gitignore(project: Path, *, tracks_uv_lock: bool) -> None:
    gitignore = (project / ".gitignore").read_text(encoding="utf-8")
    lines = set(gitignore.splitlines())
    assert "github/gitignore Python.gitignore at" in gitignore
    for entry in (
        "*.py[codz]",
        "*.so",
        ".tox/",
        ".nox/",
        "db.sqlite3",
        ".ipynb_checkpoints",
        ".pdm-build/",
        ".env",
        ".mypy_cache/",
        "tempCodeRunnerFile.py",
        ".pypirc",
        ".streamlit/secrets.toml",
        ".basedpyright/",
    ):
        assert entry in lines
    assert ("uv.lock" not in lines) is tracks_uv_lock
    assert "data/" not in lines
    assert "config/" not in lines


def test_cli_profile(template_snapshot: Path, tmp_path: Path) -> None:
    destination = tmp_path / "cli"
    render(template_snapshot, destination, project_kind="cli")

    configuration = read_pyproject(destination)
    assert configuration["project"]["requires-python"] == ">=3.11"
    assert configuration["project"]["scripts"] == {
        "example-project": "example_project.cli:main"
    }
    assert_dependency_groups(configuration)
    assert_build_backend(configuration, "example_project")
    assert read_pyrightconfig(destination)["pythonVersion"] == "3.11"
    assert_pyright_scope(destination)
    assert not (destination / ".python-version").exists()
    assert (destination / "src/example_project/cli.py").is_file()
    assert (destination / "src/example_project/__main__.py").is_file()
    assert (destination / "src/example_project/__init__.py").read_text(
        encoding="utf-8"
    ) == ""
    cli_source = (destination / "src/example_project/cli.py").read_text(
        encoding="utf-8"
    )
    assert "from argparse import ArgumentParser" in cli_source
    assert "parser.parse_args()" in cli_source
    assert "Hello, world!" not in cli_source
    assert not (destination / "src/example_project/py.typed").exists()
    assert_python_gitignore(destination, tracks_uv_lock=False)
    assert_commitizen_release(destination, tracks_uv_lock=False)
    assert_release_workflow(
        destination,
        publishes_to_pypi=True,
    )
    assert_ci_workflow(destination, application=False)
    assert_rendered_project(
        destination,
        tracks_uv_lock=False,
        expected_python_version="3.11",
    )
    cli_help = run(
        "uv", "run", "--no-sync", "example-project", "--help", cwd=destination
    )
    assert "usage:" in cli_help.stdout
    assert_conflict_hook_rejects_markers(destination)
    prek_help = run(
        "uv", "run", "--no-sync", "prek", "update", "--help", cwd=destination
    )
    assert "--cooldown-days" in prek_help.stdout
    assert_distribution_license(destination)


def test_application_profile(template_snapshot: Path, tmp_path: Path) -> None:
    destination = tmp_path / "application"
    render(
        template_snapshot,
        destination,
        project_kind="application",
        python_version="3.13",
    )

    configuration = read_pyproject(destination)
    assert configuration["project"]["requires-python"] == "==3.13.*"
    assert "scripts" not in configuration["project"]
    assert_dependency_groups(configuration)
    assert_build_backend(configuration, "example_project")
    assert read_pyrightconfig(destination)["pythonVersion"] == "3.13"
    assert_pyright_scope(destination)
    assert (destination / ".python-version").read_text(encoding="utf-8") == "3.13\n"
    assert not (destination / "src/example_project/cli.py").exists()
    assert not (destination / "src/example_project/__main__.py").exists()
    assert not (destination / "src/example_project/py.typed").exists()
    assert_python_gitignore(destination, tracks_uv_lock=True)
    assert_commitizen_release(destination, tracks_uv_lock=True)
    assert_release_workflow(
        destination,
        publishes_to_pypi=False,
    )
    assert_ci_workflow(destination, application=True)
    assert_rendered_project(
        destination,
        tracks_uv_lock=True,
        expected_python_version="3.13",
    )
    assert_distribution_license(destination)


def test_application_rejects_python_below_baseline(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    result = subprocess.run(
        (
            sys.executable,
            "-m",
            "copier",
            "copy",
            "--defaults",
            "--data",
            "project_kind=application",
            "--data",
            "python_version=3.10",
            "--data",
            f"repo_owner={TEST_REPO_OWNER}",
            str(template_snapshot),
            str(tmp_path / "invalid-application"),
        ),
        check=False,
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert "3.11" in result.stderr


def test_library_profile(template_snapshot: Path, tmp_path: Path) -> None:
    destination = tmp_path / "library"
    render(template_snapshot, destination, project_kind="library")

    configuration = read_pyproject(destination)
    assert configuration["project"]["requires-python"] == ">=3.11"
    assert "scripts" not in configuration["project"]
    assert_dependency_groups(configuration)
    assert_build_backend(configuration, "example_project")
    assert read_pyrightconfig(destination)["pythonVersion"] == "3.11"
    assert_pyright_scope(destination)
    assert not (destination / ".python-version").exists()
    assert (destination / "src/example_project/py.typed").is_file()
    assert_python_gitignore(destination, tracks_uv_lock=False)
    assert_commitizen_release(destination, tracks_uv_lock=False)
    assert_release_workflow(
        destination,
        publishes_to_pypi=True,
    )
    assert_ci_workflow(destination, application=False)
    assert_rendered_project(
        destination,
        tracks_uv_lock=False,
        expected_python_version="3.11",
    )
    assert_distribution_license(destination)


def test_custom_module_name_builds_and_imports(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    destination = tmp_path / "custom-module"
    render(
        template_snapshot,
        destination,
        project_kind="library",
        module_name="custom_module",
    )

    assert_build_backend(read_pyproject(destination), "custom_module")
    run("uv", "lock", cwd=destination)
    run("uv", "sync", "--locked", cwd=destination)
    run("uv", "build", "--no-sources", cwd=destination)
    result = run(
        "uv",
        "run",
        "--no-sync",
        "python",
        "-c",
        "import custom_module; print(custom_module.__name__)",
        cwd=destination,
    )
    assert result.stdout.strip() == "custom_module"


def test_full_defaults_require_repository_and_author_identity(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    missing_owner = copy_result(
        template_snapshot,
        tmp_path / "missing-repo-owner",
    )
    assert missing_owner.returncode != 0
    assert 'Question "repo_owner" is required' in missing_owner.stderr

    missing_name = copy_result(
        template_snapshot,
        tmp_path / "missing-author-name",
        f"repo_owner={TEST_REPO_OWNER}",
    )
    assert missing_name.returncode != 0
    assert 'Question "author_name" is required' in missing_name.stderr

    missing_email = copy_result(
        template_snapshot,
        tmp_path / "missing-author-email",
        f"repo_owner={TEST_REPO_OWNER}",
        "author_name=Template Author",
    )
    assert missing_email.returncode != 0
    assert 'Question "author_email" is required' in missing_email.stderr


def test_repo_name_defaults_to_destination_folder(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    destination = tmp_path / "derived-project"
    result = copy_result(
        template_snapshot,
        destination,
        f"repo_owner={TEST_REPO_OWNER}",
        "author_name=Template Author",
        "author_email=author@example.com",
    )

    assert result.returncode == 0, result.stderr
    configuration = read_pyproject(destination)
    assert configuration["project"]["name"] == destination.name
    assert configuration["tool"]["uv"]["build-backend"] == {
        "module-name": "derived_project"
    }
    assert (destination / "src/derived_project/__init__.py").is_file()


def test_repo_name_accepts_github_maximum_length(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    repo_name = "a" * 100
    destination = tmp_path / "maximum-repository-name"
    render(
        template_snapshot,
        destination,
        repo_name=repo_name,
        module_name="maximum_repository_name",
    )

    assert read_pyproject(destination)["project"]["name"] == repo_name


def test_repo_name_rejects_values_over_github_limit(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    destination = tmp_path / "repository-name-over-limit"
    result = copy_result(
        template_snapshot,
        destination,
        "project_kind=cli",
        f"repo_owner={TEST_REPO_OWNER}",
        f"repo_name={'a' * 101}",
        "module_name=repository_name_over_limit",
        "author_name=Template Author",
        "author_email=author@example.com",
    )

    assert result.returncode != 0
    assert "1 到 100 位" in result.stderr
    assert not destination.exists()


@pytest.mark.parametrize(
    ("answers", "expected_error"),
    [
        (
            ("author_name=   ",),
            "作者名不能为空",
        ),
        (
            (
                "author_name=Template Author",
                "author_email=not-an-email",
            ),
            "包含单个 @",
        ),
    ],
)
def test_full_profile_rejects_invalid_human_metadata(
    template_snapshot: Path,
    tmp_path: Path,
    answers: tuple[str, ...],
    expected_error: str,
) -> None:
    result = copy_result(
        template_snapshot,
        tmp_path / "invalid-human-metadata",
        f"repo_owner={TEST_REPO_OWNER}",
        *answers,
    )

    assert result.returncode != 0
    assert expected_error in result.stderr


def test_author_identity_is_serialized_as_data(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    author_name = 'Misty "Quoted"; $(Write-Output injected)'
    author_email = "misty+template@example.com"
    destination = tmp_path / "author-identity"
    render(
        template_snapshot,
        destination,
        author_name=author_name,
        author_email=author_email,
    )

    assert read_pyproject(destination)["project"]["authors"] == [
        {"name": author_name, "email": author_email}
    ]


def test_license_year_defaults_to_render_time_and_allows_override(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    default_destination = tmp_path / "default-license-year"
    year_before = datetime.now().year
    default_result = copy_result(
        template_snapshot,
        default_destination,
        f"repo_owner={TEST_REPO_OWNER}",
        "author_name=Template Author",
        "author_email=author@example.com",
    )
    year_after = datetime.now().year
    assert default_result.returncode == 0

    default_license = (default_destination / "LICENSE").read_text(encoding="utf-8")
    rendered_years = {year_before, year_after}
    assert any(
        f"Copyright (c) {year} Template Author" in default_license
        for year in rendered_years
    )

    explicit_destination = tmp_path / "explicit-license-year"
    explicit_result = copy_result(
        template_snapshot,
        explicit_destination,
        f"repo_owner={TEST_REPO_OWNER}",
        "author_name=Template Author",
        "author_email=author@example.com",
        "copyright_year=2024",
    )
    assert explicit_result.returncode == 0

    explicit_license = (explicit_destination / "LICENSE").read_text(encoding="utf-8")
    assert "Copyright (c) 2024 Template Author" in explicit_license
    assert default_license.splitlines()[3:] == explicit_license.splitlines()[3:]


def test_module_name_rejects_python_keyword(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    result = copy_result(
        template_snapshot,
        tmp_path / "keyword-module",
        "project_kind=cli",
        f"repo_owner={TEST_REPO_OWNER}",
        "repo_name=class",
        "module_name=class",
    )

    assert result.returncode != 0
    assert "Python 关键字" in result.stderr


@pytest.mark.parametrize("module_name", ["json", "cgi", "annotationlib", "_json"])
def test_module_name_rejects_supported_standard_library_names(
    template_snapshot: Path,
    tmp_path: Path,
    module_name: str,
) -> None:
    result = copy_result(
        template_snapshot,
        tmp_path / f"stdlib-{module_name}",
        "project_kind=cli",
        f"repo_owner={TEST_REPO_OWNER}",
        "repo_name=stdlib-collision",
        f"module_name={module_name}",
    )

    assert result.returncode != 0
    assert "标准库或内置顶层模块" in result.stderr


def test_github_owner_boundary_renders_valid_urls(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    owner = "a" + "-b" * 19
    destination = tmp_path / "github-owner"
    render(
        template_snapshot,
        destination,
        repo_owner=owner,
    )

    assert len(owner) == 39
    assert read_pyproject(destination)["project"]["urls"] == {
        "Homepage": f"https://github.com/{owner}/example-project",
        "Issues": f"https://github.com/{owner}/example-project/issues",
        "Repository": f"https://github.com/{owner}/example-project.git",
    }


@pytest.mark.parametrize(
    "owner",
    [
        'bad"owner',
        "-owner",
        "owner-",
        "owner--name",
        "owner_name",
        "a" * 40,
    ],
)
def test_full_profile_rejects_invalid_github_owner(
    template_snapshot: Path,
    tmp_path: Path,
    owner: str,
) -> None:
    result = copy_result(
        template_snapshot,
        tmp_path / "invalid-owner",
        f"repo_owner={owner}",
    )

    assert result.returncode != 0
    assert "1 到 39 位" in result.stderr
