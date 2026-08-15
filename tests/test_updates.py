from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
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


def configure_git(repository: Path) -> None:
    run("git", "init", "-b", "main", cwd=repository)
    run("git", "config", "user.name", "Template Test", cwd=repository)
    run("git", "config", "user.email", "template@example.invalid", cwd=repository)
    run("git", "config", "commit.gpgsign", "false", cwd=repository)
    run("git", "config", "tag.gpgSign", "false", cwd=repository)


def commit_all(repository: Path, message: str) -> None:
    run("git", "add", ".", cwd=repository)
    run("git", "commit", "-m", message, cwd=repository)


def tag_version(repository: Path, version: str) -> None:
    run("git", "tag", "-a", version, "-m", version, cwd=repository)


def answer_value(answers: str, key: str) -> str:
    prefix = f"{key}: "
    value = next(
        (
            line.removeprefix(prefix)
            for line in answers.splitlines()
            if line.startswith(prefix)
        ),
        None,
    )
    assert value is not None
    return value.strip("'\"")


def assert_project_kind_lock_policy(project: Path, project_kind: str) -> None:
    application = project_kind == "application"
    gitignore = set((project / ".gitignore").read_text(encoding="utf-8").splitlines())
    assert ("uv.lock" not in gitignore) is application

    workflow = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert ("uv sync --locked" in workflow) is application

    with (project / "pyproject.toml").open("rb") as file:
        configuration = tomllib.load(file)
    expected_provider = "uv" if application else "pep621"
    assert configuration["tool"]["commitizen"]["version_provider"] == (
        expected_provider
    )


def test_full_projects_survive_two_version_update(
    template_snapshot: Path,
    tmp_path: Path,
) -> None:
    source = template_snapshot
    configure_git(source)
    commit_all(source, "template v0.1.0")
    tag_version(source, "v0.1.0")

    destinations: dict[str, Path] = {}
    application_lock_v1: str | None = None
    for project_kind in ("application", "cli", "library"):
        destination = tmp_path / project_kind
        copier(
            "copy",
            "--defaults",
            "--data",
            f"project_kind={project_kind}",
            "--data",
            "python_version=3.13",
            "--data",
            "repo_owner=TemplateTest",
            "--data",
            f"repo_name=example-{project_kind}",
            "--data",
            f"module_name=example_{project_kind}",
            "--data",
            "author_name=Template Test",
            "--data",
            "author_email=template@example.invalid",
            f"git+{source.as_uri()}",
            str(destination),
        )
        answers_file = destination / ".copier-answers.yml"
        answers = answers_file.read_text(encoding="utf-8")
        assert answer_value(answers, "_src_path") == f"git+{source.as_uri()}"
        assert answer_value(answers, "_commit") == "v0.1.0"
        assert answer_value(answers, "project_kind") == project_kind
        if project_kind == "application":
            run("uv", "lock", cwd=destination)
            application_lock_v1 = (destination / "uv.lock").read_text(encoding="utf-8")

        configure_git(destination)
        commit_all(destination, "generate from template v0.1.0")
        if project_kind == "application":
            assert (
                run(
                    "git", "ls-files", "--error-unmatch", "uv.lock", cwd=destination
                ).stdout.strip()
                == "uv.lock"
            )
            run("git", "cat-file", "-e", "HEAD:uv.lock", cwd=destination)
        readme = destination / "README.md"
        readme.write_text(
            readme.read_text(encoding="utf-8")
            + f"\nConsumer-owned note for {project_kind}.\n",
            encoding="utf-8",
        )
        (destination / "consumer-owned.txt").write_text(
            f"local {project_kind}\n",
            encoding="utf-8",
        )
        commit_all(destination, "add consumer changes")
        destinations[project_kind] = destination

    assert application_lock_v1 is not None

    pyproject_template = source / "full/pyproject.toml.jinja"
    pyproject_v1 = pyproject_template.read_text(encoding="utf-8")
    dependency_input_v1 = "dependencies = []"
    dependency_input_v2 = 'dependencies = ["packaging>=25.0,<27.0"]'
    assert pyproject_v1.count(dependency_input_v1) == 1
    pyproject_template.write_text(
        pyproject_v1.replace(dependency_input_v1, dependency_input_v2),
        encoding="utf-8",
    )
    ruff_base = source / "full/ruff.base.toml"
    ruff_base.write_text(
        ruff_base.read_text(encoding="utf-8") + "\n# template v0.2.0\n",
        encoding="utf-8",
    )
    readme_template = source / "full/README.md.jinja"
    readme_template.write_text(
        "<!-- template v0.2.0 -->\n" + readme_template.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (source / "full/template-added.txt").write_text(
        "added by template v0.2.0\n",
        encoding="utf-8",
    )
    commit_all(source, "template v0.2.0")
    tag_version(source, "v0.2.0")

    for project_kind, destination in destinations.items():
        update_arguments = ["update", "--skip-answered"]
        if project_kind == "application":
            update_arguments.extend(("--data", "python_version=3.14"))
        copier(*update_arguments, str(destination))

        if project_kind == "application":
            lock_path = destination / "uv.lock"
            assert lock_path.read_text(encoding="utf-8") == application_lock_v1
            assert (
                run(
                    "git", "ls-files", "--error-unmatch", "uv.lock", cwd=destination
                ).stdout.strip()
                == "uv.lock"
            )

            stale_lock = subprocess.run(
                ("uv", "lock", "--check"),
                cwd=destination,
                check=False,
                text=True,
                capture_output=True,
            )
            stale_output = (stale_lock.stdout + stale_lock.stderr).lower()
            assert stale_lock.returncode != 0
            assert "lock" in stale_output
            assert "update" in stale_output

            run("uv", "lock", cwd=destination)
            assert lock_path.read_text(encoding="utf-8") != application_lock_v1
            run("uv", "lock", "--check", cwd=destination)

            with lock_path.open("rb") as file:
                refreshed_lock = tomllib.load(file)
            project_lock = next(
                package
                for package in refreshed_lock["package"]
                if package["name"] == "example-application"
            )
            assert {"name": "packaging"} in project_lock["dependencies"]
            assert {
                "name": "packaging",
                "specifier": ">=25.0,<27.0",
            } in project_lock["metadata"]["requires-dist"]

            run(
                "uv", "sync", "--locked", "--no-dev", "--group", "test", cwd=destination
            )
            run("uv", "run", "--no-sync", "pytest", "-q", cwd=destination)

        readme = (destination / "README.md").read_text(encoding="utf-8")
        assert "<!-- template v0.2.0 -->" in readme
        assert f"Consumer-owned note for {project_kind}." in readme
        assert "<<<<<<<" not in readme
        assert (destination / "consumer-owned.txt").read_text(
            encoding="utf-8"
        ) == f"local {project_kind}\n"
        assert (destination / "template-added.txt").read_text(
            encoding="utf-8"
        ) == "added by template v0.2.0\n"
        assert "# template v0.2.0" in (destination / "ruff.base.toml").read_text(
            encoding="utf-8"
        )
        answers = (destination / ".copier-answers.yml").read_text(encoding="utf-8")
        assert answer_value(answers, "_src_path") == f"git+{source.as_uri()}"
        assert answer_value(answers, "_commit") == "v0.2.0"
        assert answer_value(answers, "project_kind") == project_kind
        assert answer_value(answers, "repo_owner") == "TemplateTest"
        assert answer_value(answers, "repo_name") == f"example-{project_kind}"
        assert answer_value(answers, "module_name") == f"example_{project_kind}"
        assert (destination / ".python-version").exists() is (
            project_kind == "application"
        )
        if project_kind == "application":
            assert answer_value(answers, "python_version") == "3.14"
            assert (destination / ".python-version").read_text(
                encoding="utf-8"
            ) == "3.14\n"
        assert (destination / f"src/example_{project_kind}/cli.py").exists() is (
            project_kind == "cli"
        )
        assert (destination / f"src/example_{project_kind}/__main__.py").exists() is (
            project_kind == "cli"
        )
        assert (destination / f"src/example_{project_kind}/py.typed").exists() is (
            project_kind == "library"
        )
        assert_project_kind_lock_policy(destination, project_kind)
        run("git", "diff", "--check", cwd=destination)
        conflict_markers = subprocess.run(
            ("git", "grep", "-n", "-E", "^(<<<<<<<|=======|>>>>>>>)"),
            cwd=destination,
            check=False,
            text=True,
            capture_output=True,
        )
        assert conflict_markers.returncode == 1, conflict_markers.stdout
        assert not list(destination.rglob("*.rej"))
