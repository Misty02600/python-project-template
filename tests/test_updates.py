import shutil
import tomllib
from pathlib import Path

import pytest
import yaml
from copier import run_update

from .support import render, run

pytestmark = pytest.mark.integration


def initialize(project: Path) -> None:
    """为临时仓库设置独立的测试身份。"""
    run("git", "init", "-b", "main", cwd=project)
    run("git", "config", "user.name", "Template Test", cwd=project)
    run("git", "config", "user.email", "template@example.invalid", cwd=project)
    run("git", "config", "commit.gpgsign", "false", cwd=project)


def snapshot(project: Path, message: str) -> None:
    """记录 Copier 三方合并所需的临时仓库状态。"""
    run("git", "add", "-A", cwd=project)
    run("git", "commit", "-m", message, cwd=project)


def test_upgrade_preserves_consumer_files_and_refreshes_lock(
    template_snapshot: Path, tmp_path: Path
) -> None:
    source = template_snapshot
    config_path = source / "copier.yml"
    current = config_path.read_bytes()
    # 起始版本仍管理示例文件，覆盖首次采用新排除规则的升级。
    old_config = yaml.safe_load(current)
    old_config["_exclude"] = [
        p for p in old_config["_exclude"] if "_copier_operation" not in p
    ]
    config_path.write_text(
        yaml.safe_dump(old_config, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    initialize(source)
    snapshot(source, "original template")
    run("git", "-c", "tag.gpgSign=false", "tag", "v1.0.0", cwd=source)

    projects = {}
    for kind in ("application", "cli", "library"):
        project = tmp_path / f"example-{kind}"
        render(source, project, project_kind=kind, python_version="3.13")
        initialize(project)
        if kind == "application":
            run("uv", "lock", cwd=project)
        package = project / "src" / f"example_{kind}"
        readme = project / "README.md"
        if kind == "cli":
            readme.rename(project / "GUIDE.md")
            (package / "cli.py").rename(package / "commands.py")
            (package / "__main__.py").unlink()
            metadata = project / "pyproject.toml"
            metadata.write_text(
                metadata.read_text(encoding="utf-8")
                .replace('readme = "README.md"', 'readme = "GUIDE.md"')
                .replace(".cli:main", ".commands:main"),
                encoding="utf-8",
            )
        else:
            readme.write_text("User documentation\n", encoding="utf-8", newline="\n")
        (package / "__init__.py").write_text(
            '"""Public API."""\n', encoding="utf-8", newline="\n"
        )
        (project / "tests/test_package.py").rename(
            project / "tests/test_installation.py"
        )
        snapshot(project, "customize generated project")
        answers = yaml.safe_load((project / ".copier-answers.yml").read_bytes())
        assert answers["_commit"] == "v1.0.0"
        projects[kind] = (project, answers)

    config_path.write_bytes(current)
    full = source / "full"
    for path in [
        "README.md.jinja",
        "tests/test_package.py.jinja",
        "src/{{ module_name }}/__init__.py",
        "src/{{ module_name }}/cli.py.jinja",
        "src/{{ module_name }}/__main__.py",
    ]:
        with (full / path).open("a", encoding="utf-8") as file:
            file.write("\n# Changed upstream\n")
    pyproject = full / "pyproject.toml.jinja"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "dependencies = []", 'dependencies = ["packaging>=25"]'
        ),
        encoding="utf-8",
    )
    (full / "managed.txt").write_text("new template file\n", encoding="utf-8")
    snapshot(source, "updated template")
    run("git", "-c", "tag.gpgSign=false", "tag", "v2.0.0", cwd=source)

    for kind, (project, before) in projects.items():
        overrides = {"python_version": "3.14"} if kind == "application" else {}
        run_update(project, skip_answered=True, data=overrides, overwrite=True)
        after = yaml.safe_load((project / ".copier-answers.yml").read_bytes())
        assert after == {**before, **overrides, "_commit": "v2.0.0"}
        assert (project / "managed.txt").read_text(
            encoding="utf-8"
        ) == "new template file\n"
        assert not (project / "tests/test_package.py").exists()
        package = project / "src" / before["module_name"]
        assert not list(project.rglob("*.rej"))
        # HEAD 是下游自己的快照。直接比较内容，同时覆盖保留、改名和删除。
        run(
            "git",
            "diff",
            "--exit-code",
            "HEAD",
            "--",
            "src",
            "tests",
            "README.md",
            "GUIDE.md",
            cwd=project,
        )
        if kind == "cli":
            assert not (project / "README.md").exists()
            assert not (package / "cli.py").exists()
            assert not (package / "__main__.py").exists()
            metadata = tomllib.loads(
                (project / "pyproject.toml").read_text(encoding="utf-8")
            )
            assert metadata["project"]["readme"] == "GUIDE.md"
            assert (
                metadata["project"]["scripts"][before["repo_name"]]
                == f"{before['module_name']}.commands:main"
            )
        if kind == "application":
            assert (
                run("uv", "lock", "--check", cwd=project, check=False).returncode != 0
            )
            if shutil.which("just"):
                run("just", "finish-template-update", cwd=project)
            else:
                run("uv", "sync", "--all-groups", "--all-extras", cwd=project)
            run("uv", "lock", "--check", cwd=project)
            lock = tomllib.loads((project / "uv.lock").read_text(encoding="utf-8"))
            app = next(
                pkg for pkg in lock["package"] if pkg["name"] == before["repo_name"]
            )
            assert {"name": "packaging"} in app["dependencies"]
