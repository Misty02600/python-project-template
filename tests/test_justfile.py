from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from .support import render, run

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
NORMALIZED_TEMPLATE_SOURCE = (
    "https://github.com/TemplateFork/python-project-template.git"
)


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(shutil.which("just") is None, reason="just is required"),
]


@dataclass(frozen=True)
class NewRecipeHarness:
    template: Path
    environment: dict[str, str]
    call_log: Path

    def invoke(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ("just", "--justfile", str(self.template / "justfile"), *arguments),
            cwd=self.template,
            env=self.environment,
            check=False,
            text=True,
            encoding="utf-8",
            capture_output=True,
        )

    def read_calls(self) -> list[dict[str, Any]]:
        if not self.call_log.exists():
            return []
        return [
            json.loads(line)
            for line in self.call_log.read_text(encoding="utf-8").splitlines()
        ]


@pytest.fixture
def new_recipe_harness(tmp_path: Path) -> NewRecipeHarness:
    """创建隔离的 `just new` 外部工具桩环境。

    Returns:
        可调用 recipe 并读取外部工具调用记录的测试支撑对象。
    """
    if sys.platform != "win32":
        pytest.skip("Windows pwsh contract")
    if shutil.which("pwsh") is None:
        pytest.skip("pwsh and just are required")

    template = tmp_path / "template"
    template.mkdir()
    shutil.copy2(REPOSITORY_ROOT / "justfile", template / "justfile")

    bin_directory = tmp_path / "bin"
    bin_directory.mkdir()
    call_log = tmp_path / "calls.jsonl"
    capture_script = tmp_path / "capture.py"
    capture_script.write_text(
        """from __future__ import annotations

import json
import os
import sys
from pathlib import Path

tool, *arguments = sys.argv[1:]
target = (Path(os.environ["parent"]) / os.environ["name"]).resolve()
with Path(os.environ["CALL_LOG"]).open("a", encoding="utf-8") as file:
    file.write(
        json.dumps(
            {
                "tool": tool,
                "arguments": arguments,
                "target": str(target),
                "git_terminal_prompt": os.environ.get("GIT_TERMINAL_PROMPT"),
            }
        )
        + "\\n"
    )
if tool == os.environ.get("STUB_FAIL_TOOL"):
    raise SystemExit(23)
if tool == "git" and arguments[-2:] == ["rev-parse", "--show-toplevel"]:
    if os.environ.get("STUB_GIT_REPOSITORY") != "true":
        raise SystemExit(1)
    print(os.environ.get("STUB_GIT_ROOT", os.environ["template_repository"]))
elif tool == "git" and arguments[-3:] == ["remote", "get-url", "origin"]:
    origin = os.environ.get("STUB_TEMPLATE_ORIGIN", "")
    if not origin:
        raise SystemExit(1)
    print(origin)
elif tool == "git" and arguments[:1] == ["ls-remote"]:
    if os.environ.get("STUB_REMOTE_ACCESS") != "true":
        raise SystemExit(1)
elif tool == "git" and "config" in arguments:
    variable = arguments[-1]
    environment_name = {
        "user.name": "STUB_GIT_NAME",
        "user.email": "STUB_GIT_EMAIL",
    }[variable]
    value = os.environ.get(environment_name, "")
    if not value:
        raise SystemExit(1)
    print(value)
if tool == "gh" and arguments == ["api", "user", "--jq", ".login"]:
    login = os.environ.get("STUB_GH_LOGIN", "")
    if not login:
        raise SystemExit(1)
    print(login)
if tool == "uvx":
    target.mkdir(exist_ok=True)
""",
        encoding="utf-8",
    )
    python = str(Path(sys.executable)).replace("'", "''")
    capture = str(capture_script).replace("'", "''")
    for tool in ("uvx", "uv", "git", "gh"):
        (bin_directory / f"{tool}.ps1").write_text(
            f"& '{python}' '{capture}' '{tool}' @args\nexit $LASTEXITCODE\n",
            encoding="utf-8",
        )

    environment = os.environ.copy()
    environment["PATH"] = f"{bin_directory}{os.pathsep}{environment['PATH']}"
    environment["PATHEXT"] = f".PS1;{environment['PATHEXT']}"
    environment["CALL_LOG"] = str(call_log)
    environment["STUB_GIT_NAME"] = 'Misty "Quoted"; $(Write-Output injected)'
    environment["STUB_GIT_EMAIL"] = "misty+template@example.com"
    environment["STUB_GH_LOGIN"] = "Authenticated-Owner"
    environment["STUB_GIT_REPOSITORY"] = "true"
    environment["STUB_TEMPLATE_ORIGIN"] = (
        "git@github.com:TemplateFork/python-project-template.git"
    )
    environment["STUB_REMOTE_ACCESS"] = "true"
    return NewRecipeHarness(template, environment, call_log)


@pytest.mark.parametrize(
    ("kind", "origin", "parent_kind"),
    [
        ("cli", NORMALIZED_TEMPLATE_SOURCE, "default"),
        (
            "application",
            "git@github.com:TemplateFork/python-project-template.git",
            "relative",
        ),
        (
            "library",
            "ssh://git@github.com/TemplateFork/python-project-template.git",
            "absolute",
        ),
    ],
)
def test_new_creates_requested_project(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    kind: str,
    origin: str,
    parent_kind: str,
) -> None:
    harness = new_recipe_harness
    harness.environment["STUB_TEMPLATE_ORIGIN"] = origin
    parent = tmp_path
    args = ["new", "example-tool", "private", kind, "3.13"]
    owner = harness.environment["STUB_GH_LOGIN"]
    module = "example_tool"
    if parent_kind != "default":
        parent = harness.template / "project space"
        parent.mkdir()
        args += ["--parent", parent.name if parent_kind == "relative" else str(parent)]
        owner = "Explicit-Owner"
        module = "custom_module"
        args += ["--module", module, "--owner", owner]
    result = harness.invoke(*args)
    assert result.returncode == 0, result.stderr
    target = str(parent / "example-tool")
    calls = harness.read_calls()
    assert all(call["target"] == target for call in calls)
    assert calls[2]["arguments"] == ["ls-remote", NORMALIZED_TEMPLATE_SOURCE, "HEAD"]
    assert calls[2]["git_terminal_prompt"] == "0"
    gh = [call["arguments"] for call in calls if call["tool"] == "gh"]
    assert gh[:-1] == (
        [["api", "user", "--jq", ".login"]] if parent_kind == "default" else []
    )
    assert gh[-1] == [
        "repo",
        "create",
        f"{owner}/example-tool",
        "--private",
        "--source",
        target,
        "--remote",
        "origin",
        "--push",
    ]
    init_index = next(
        i
        for i, call in enumerate(calls)
        if call["tool"] == "git"
        and call["arguments"] == ["-C", target, "init", "-b", "main"]
    )
    copy_index = next(i for i, call in enumerate(calls) if call["tool"] == "uvx")
    assert init_index < copy_index
    copy_call = calls[copy_index]["arguments"]
    assert copy_call[-2:] == [NORMALIZED_TEMPLATE_SOURCE, target]
    assert {
        "project_kind=" + kind,
        "module_name=" + module,
        "repo_owner=" + owner,
        "author_name=" + harness.environment["STUB_GIT_NAME"],
        "author_email=" + harness.environment["STUB_GIT_EMAIL"],
    } <= set(copy_call)
    after_copy = [c["arguments"] for c in calls[copy_index + 1 : -1]]
    assert after_copy == (
        [["lock", "--project", target]] if kind == "application" else []
    ) + [
        ["-C", target, "add", "."],
        ["-C", target, "commit", "-m", "chore: initialize repository"],
    ]


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("STUB_GIT_REPOSITORY", "false"),
        ("STUB_GIT_ROOT", "elsewhere"),
        ("STUB_TEMPLATE_ORIGIN", ""),
        ("STUB_TEMPLATE_ORIGIN", "https://gitlab.com/owner/project"),
        ("STUB_REMOTE_ACCESS", "false"),
        ("STUB_GH_LOGIN", ""),
        ("STUB_GIT_NAME", ""),
        ("STUB_GIT_EMAIL", ""),
    ],
)
def test_new_rejects_incomplete_preflight(
    new_recipe_harness: NewRecipeHarness, tmp_path: Path, variable: str, value: str
) -> None:
    new_recipe_harness.environment[variable] = value
    assert new_recipe_harness.invoke("new", "example").returncode != 0
    assert all(c["tool"] in ("git", "gh") for c in new_recipe_harness.read_calls())
    assert not (tmp_path / "example").exists()


@pytest.mark.parametrize(
    "arguments",
    [
        ("example", "internal"),
        ("a" * 101,),
        ("example", "--owner", "bad--owner"),
        ("example", "--parent", "missing"),
        ("example", "--parent", "justfile"),
        ("template",),
    ],
)
def test_new_rejects_invalid_target_before_tools(
    new_recipe_harness: NewRecipeHarness, arguments: tuple[str, ...]
) -> None:
    assert new_recipe_harness.invoke("new", *arguments).returncode != 0
    assert new_recipe_harness.read_calls() == []


def test_failed_lock_stops_before_git_init(
    new_recipe_harness: NewRecipeHarness,
) -> None:
    new_recipe_harness.environment["STUB_FAIL_TOOL"] = "uv"
    result = new_recipe_harness.invoke("new", "example", "private", "application")
    assert result.returncode != 0
    assert new_recipe_harness.read_calls()[-1]["arguments"][0] == "lock"


def test_pr_branch_guard_and_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shutil.copy2(REPOSITORY_ROOT / "full/justfile", tmp_path / "justfile")
    # 真实执行 Just 的分支判断，用本地 gh 替身记录命令。
    if os.name == "nt":
        stub = tmp_path / "gh.cmd"
        stub.write_text("@echo off\necho %*>>gh.log\n", encoding="ascii")
    else:
        stub = tmp_path / "gh"
        stub.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> gh.log\n', encoding="ascii")
        stub.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    run("git", "init", "-b", "main", cwd=tmp_path)
    rejected = run("just", "pr", cwd=tmp_path, check=False)
    assert rejected.returncode != 0
    assert "不能在 main 分支向 main 创建 PR" in rejected.stderr
    log = tmp_path / "gh.log"
    assert not log.exists()
    run("git", "switch", "-c", "feature", cwd=tmp_path)
    run("just", "pr", cwd=tmp_path)
    assert log.read_text(encoding="ascii").splitlines() == [
        "pr create --base main --fill",
        "pr view --web",
    ]


@pytest.mark.parametrize("staged", [True, False])
def test_finish_stops_at_reject_files(tmp_path: Path, staged: bool) -> None:
    shutil.copy2(REPOSITORY_ROOT / "full/justfile", tmp_path / "justfile")
    run("git", "init", cwd=tmp_path)
    (tmp_path / "example.rej").touch()
    if staged:
        run("git", "add", "example.rej", cwd=tmp_path)
    result = run("just", "finish-template-update", cwd=tmp_path, check=False)
    assert result.returncode != 0
    assert "example.rej" in result.stderr
    assert "uv sync --all-groups" not in result.stderr


def test_finish_refreshes_stale_lock_without_fixing_source(
    template_snapshot: Path, tmp_path: Path
) -> None:
    project = tmp_path / "my-app"
    render(
        template_snapshot, project, project_kind="application", python_version="3.13"
    )
    run("git", "init", cwd=project)
    run("uv", "lock", cwd=project)
    metadata = project / "pyproject.toml"
    with metadata.open("a", encoding="utf-8") as file:
        file.write('\n[project.optional-dependencies]\nparser = ["packaging"]\n')
    assert run("uv", "lock", "--check", cwd=project, check=False).returncode != 0

    source = project / "src/my_app/__init__.py"
    source.write_bytes(b"import os\n")
    run("git", "add", ".", cwd=project)
    result = run("just", "finish-template-update", cwd=project, check=False)
    assert result.returncode != 0
    assert "F401" in result.stdout
    assert source.read_bytes() == b"import os\n"
    run("uv", "lock", "--check", cwd=project)
