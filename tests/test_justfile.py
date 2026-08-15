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

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
NORMALIZED_TEMPLATE_SOURCE = (
    "https://github.com/TemplateFork/python-project-template.git"
)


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


def test_new_recipe_locks_only_applications_before_initial_commit() -> None:
    recipe = (REPOSITORY_ROOT / "justfile").read_text(encoding="utf-8")
    application_guard = recipe.index('$env:kind -eq "application"')
    lock = recipe.index("uv lock --project")
    initialize = recipe.index(" init -b main")
    commit = recipe.index(' commit -m "chore: initialize repository"')

    assert application_guard < lock < initialize < commit


def test_new_recipe_exports_and_validates_untrusted_parameters() -> None:
    recipe = (REPOSITORY_ROOT / "justfile").read_text(encoding="utf-8")

    assert (
        'new $name $visibility="public" $kind="cli" '
        '$python_version="3.11" $module="" $owner="" '
        '$parent=(justfile_directory() / ".."):' in recipe
    )
    for parameter in (
        "name",
        "visibility",
        "kind",
        "python_version",
        "module",
        "owner",
        "parent",
    ):
        assert f"{{{{ {parameter} }}}}" not in recipe
        assert f"$env:{parameter}" in recipe

    assert (
        '[arg("name", pattern=\''
        "[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?"
        "')]" in recipe
    )
    assert '[arg("description"' not in recipe
    assert "[arg(\"visibility\", pattern='public|private')]" in recipe
    assert '[arg("kind", pattern=' in recipe
    assert '[arg("python_version", pattern=' in recipe
    assert '[arg("module", long="module", help=' in recipe
    assert '[arg("owner", long="owner", help=' in recipe
    assert '[arg("parent", long="parent", help=' in recipe


def test_new_recipe_keeps_template_source_separate_from_repository_owner() -> None:
    recipe = (REPOSITORY_ROOT / "justfile").read_text(encoding="utf-8")

    assert "template_source :=" not in recipe
    assert "export template_repository := justfile_directory()" in recipe
    assert '[arg("template_source"' not in recipe
    assert '[arg("source"' not in recipe
    assert "$env:template_source" not in recipe
    assert "git -C $template_root rev-parse --show-toplevel" in recipe
    assert "git -C $template_root remote get-url origin" in recipe
    assert "remote.origin.url" not in recipe
    assert '$source = "https://github.com/$owner/$repository.git"' in recipe
    assert '$env:GIT_TERMINAL_PROMPT = "0"' in recipe
    assert "git ls-remote $source HEAD" in recipe
    assert "git ls-remote --tags" not in recipe
    assert "Sort-Object Version -Descending" not in recipe
    assert "copier copy --defaults --data" in recipe
    assert "--vcs-ref" not in recipe
    assert '("repo_owner=" + $repo_owner)' in recipe
    assert "$template_source $target" in recipe
    assert 'gh repo create ($repo_owner + "/" + $env:name)' in recipe


@pytest.mark.integration
@pytest.mark.skipif(shutil.which("just") is None, reason="just is required")
def test_new_recipe_limits_pwsh_requirement_to_new(tmp_path: Path) -> None:
    recipe = (REPOSITORY_ROOT / "justfile").read_text(encoding="utf-8")
    new_recipe = recipe[recipe.index("# 生成项目") : recipe.index("# 运行模板测试")]

    assert 'pwsh := require("pwsh")' in recipe
    assert '[script("pwsh", "-NoProfile", "-File")]' in new_recipe
    version_check = new_recipe.index("$PSVersionTable.PSVersion")
    stop_errors = new_recipe.index('$ErrorActionPreference = "Stop"')
    stop_native_errors = new_recipe.index(
        "$PSNativeCommandUseErrorActionPreference = $true"
    )
    first_side_effect = new_recipe.index("Resolve-Path")
    assert version_check < stop_errors < stop_native_errors < first_side_effect
    assert "just new 需要 PowerShell 7.4 或更高版本；当前版本" in new_recipe
    assert "$PSNativeCommandUseErrorActionPreference = $false" in new_recipe

    missing_command = "codex-test-missing-pwsh"
    assert shutil.which(missing_command) is None
    probe = recipe.replace(
        'pwsh := require("pwsh")',
        f'pwsh := require("{missing_command}")',
    )
    for dependency in ("uv", "uvx", "git", "gh"):
        probe = probe.replace(
            f'{dependency} := require("{dependency}")',
            f'{dependency} := "{dependency}"',
        )
    probe_justfile = tmp_path / "justfile"
    probe_justfile.write_text(probe, encoding="utf-8")

    unrelated = subprocess.run(
        ("just", "--justfile", str(probe_justfile), "--dry-run", "test"),
        check=False,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    assert unrelated.returncode == 0, unrelated.stderr
    assert "uv run pytest" in unrelated.stdout + unrelated.stderr

    target = tmp_path / "new-requires-pwsh"
    dependent = subprocess.run(
        (
            "just",
            "--justfile",
            str(probe_justfile),
            "--dry-run",
            "new",
            target.name,
            "--parent",
            str(tmp_path),
        ),
        check=False,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    assert dependent.returncode != 0
    assert f"could not find executable `{missing_command}`" in dependent.stderr
    assert not target.exists()


@pytest.mark.integration
@pytest.mark.skipif(shutil.which("just") is None, reason="just is required")
def test_new_recipe_rejects_unsupported_visibility_before_body(
    tmp_path: Path,
) -> None:
    target = tmp_path / "visibility-probe"

    def dry_run(visibility: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            (
                "just",
                "--justfile",
                str(REPOSITORY_ROOT / "justfile"),
                "--dry-run",
                "new",
                target.name,
                visibility,
                "--parent",
                str(tmp_path),
            ),
            cwd=REPOSITORY_ROOT,
            check=False,
            text=True,
            encoding="utf-8",
            capture_output=True,
        )

    for visibility in ("public", "private"):
        result = dry_run(visibility)
        assert result.returncode == 0, result.stderr

    for visibility in ("internal", "Public", "typo"):
        result = dry_run(visibility)
        assert result.returncode != 0
        assert "does not match pattern `public|private`" in result.stderr

    assert not target.exists()


@pytest.mark.integration
@pytest.mark.skipif(shutil.which("just") is None, reason="just is required")
def test_new_recipe_enforces_github_repository_name_limit(tmp_path: Path) -> None:
    def dry_run(name: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            (
                "just",
                "--justfile",
                str(REPOSITORY_ROOT / "justfile"),
                "--dry-run",
                "new",
                name,
                "--parent",
                str(tmp_path),
            ),
            cwd=REPOSITORY_ROOT,
            check=False,
            text=True,
            encoding="utf-8",
            capture_output=True,
        )

    maximum_name = "a" * 100
    accepted = dry_run(maximum_name)
    assert accepted.returncode == 0, accepted.stderr

    rejected = dry_run("a" * 101)
    assert rejected.returncode != 0
    assert "does not match pattern" in rejected.stderr
    assert not (tmp_path / maximum_name).exists()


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
    if shutil.which("pwsh") is None or shutil.which("just") is None:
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
    target.mkdir()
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


def assert_successful_target(
    harness: NewRecipeHarness,
    target: Path,
    *arguments: str,
    project_kind: str = "cli",
    repo_owner: str | None = None,
    module_name: str | None = None,
) -> None:
    result = harness.invoke("new", *arguments)
    assert result.returncode == 0, result.stderr

    calls = harness.read_calls()
    resolved_owner = (
        repo_owner if repo_owner is not None else harness.environment["STUB_GH_LOGIN"]
    )
    preflight_count = 3
    identity_lookup_count = 0 if repo_owner is not None else 1
    expected_tools = (
        ["git"] * preflight_count
        + ([] if repo_owner is not None else ["gh"])
        + [
            "git",
            "git",
            "uvx",
            "git",
            "git",
            "git",
            "gh",
        ]
    )
    if project_kind == "application":
        expected_tools.insert(preflight_count + identity_lookup_count + 3, "uv")
    assert [call["tool"] for call in calls] == expected_tools
    target_text = str(target.resolve())
    assert all(call["target"] == target_text for call in calls)
    template_repository = str(harness.template.resolve())
    assert [call["arguments"] for call in calls[:preflight_count]] == [
        [
            "-C",
            template_repository,
            "rev-parse",
            "--show-toplevel",
        ],
        ["-C", template_repository, "remote", "get-url", "origin"],
        ["ls-remote", NORMALIZED_TEMPLATE_SOURCE, "HEAD"],
    ]
    assert calls[2]["git_terminal_prompt"] == "0"
    call_offset = preflight_count
    if repo_owner is None:
        assert calls[call_offset]["arguments"] == [
            "api",
            "user",
            "--jq",
            ".login",
        ]
        call_offset += 1
    git_directory = str(target.resolve() / ".git")
    assert calls[call_offset]["arguments"] == [
        "--git-dir",
        git_directory,
        "config",
        "--get",
        "user.name",
    ]
    assert calls[call_offset + 1]["arguments"] == [
        "--git-dir",
        git_directory,
        "config",
        "--get",
        "user.email",
    ]
    copier_arguments = calls[call_offset + 2]["arguments"]
    assert copier_arguments[-1] == target_text
    assert copier_arguments[-2] == NORMALIZED_TEMPLATE_SOURCE
    assert "--vcs-ref" not in copier_arguments
    assert f"project_kind={project_kind}" in copier_arguments
    assert f"repo_owner={resolved_owner}" in copier_arguments
    expected_module = module_name or target.name.lower().replace("-", "_").replace(
        ".", "_"
    )
    assert f"module_name={expected_module}" in copier_arguments
    assert not any(
        argument.startswith("project_description=") for argument in copier_arguments
    )
    assert f"repo_owner={harness.environment['STUB_GIT_NAME']}" not in copier_arguments
    assert f"author_name={harness.environment['STUB_GIT_NAME']}" in copier_arguments
    assert f"author_email={harness.environment['STUB_GIT_EMAIL']}" in copier_arguments
    first_git_side_effect = call_offset + 3
    if project_kind == "application":
        assert calls[first_git_side_effect]["arguments"] == [
            "lock",
            "--project",
            target_text,
        ]
        first_git_side_effect += 1
    else:
        assert all(call["tool"] != "uv" for call in calls)

    git_calls = calls[first_git_side_effect : first_git_side_effect + 3]
    assert all(call["arguments"][1] == target_text for call in git_calls)
    create_repository = calls[first_git_side_effect + 3]
    assert create_repository["arguments"][:3] == [
        "repo",
        "create",
        f"{resolved_owner}/{target.name}",
    ]
    source = create_repository["arguments"].index("--source")
    assert create_repository["arguments"][source + 1] == target_text
    assert "--description" not in create_repository["arguments"]


@pytest.mark.integration
@pytest.mark.parametrize("parent_kind", ["default", "absolute", "relative"])
def test_new_recipe_uses_requested_parent(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    parent_kind: str,
) -> None:
    if parent_kind == "default":
        target = tmp_path / "default-project"
        arguments = (target.name,)
    elif parent_kind == "absolute":
        parent = tmp_path / "projects with spaces"
        parent.mkdir()
        target = parent / "absolute-project"
        arguments = (target.name, "--parent", str(parent))
    else:
        parent = new_recipe_harness.template / "relative projects"
        parent.mkdir()
        target = parent / "relative-project"
        arguments = (target.name, "--parent", parent.name)

    assert_successful_target(new_recipe_harness, target, *arguments)


@pytest.mark.integration
def test_new_recipe_explicit_owner_overrides_gh_login(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "organization-project"
    owner = "Explicit-Organization"

    assert_successful_target(
        new_recipe_harness,
        target,
        target.name,
        "--owner",
        owner,
        "--parent",
        str(parent),
        repo_owner=owner,
    )


@pytest.mark.integration
def test_new_recipe_allows_repository_and_module_names_to_differ(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    target = tmp_path / "123-tool"

    assert_successful_target(
        new_recipe_harness,
        target,
        target.name,
        "--module",
        "tool_123",
        module_name="tool_123",
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("origin", "project_name"),
    [
        (
            "https://github.com/TemplateFork/python-project-template.git",
            "https-origin",
        ),
        (
            "git@github.com:TemplateFork/python-project-template.git",
            "scp-origin",
        ),
        (
            "ssh://git@github.com/TemplateFork/python-project-template.git",
            "ssh-origin",
        ),
    ],
)
def test_new_recipe_normalizes_supported_fetch_origins(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    origin: str,
    project_name: str,
) -> None:
    target = tmp_path / project_name
    new_recipe_harness.environment["STUB_TEMPLATE_ORIGIN"] = origin

    assert_successful_target(
        new_recipe_harness,
        target,
        target.name,
        "--owner",
        "Explicit-Owner",
        repo_owner="Explicit-Owner",
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    ("environment_variable", "value", "expected_error", "expected_call_count"),
    [
        (
            "STUB_GIT_REPOSITORY",
            "false",
            "justfile 所在目录不是可用的 Git 仓库",
            1,
        ),
        (
            "STUB_TEMPLATE_ORIGIN",
            "",
            "模板仓库缺少 fetch origin",
            2,
        ),
        (
            "STUB_TEMPLATE_ORIGIN",
            "https://gitlab.com/TemplateFork/python-project-template.git",
            "fetch origin 必须是受支持的持久 github.com HTTPS 或 SSH",
            2,
        ),
        (
            "STUB_REMOTE_ACCESS",
            "false",
            "无法访问模板仓库的规范化 HTTPS 来源",
            3,
        ),
    ],
)
def test_new_recipe_rejects_invalid_template_source_before_render(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    environment_variable: str,
    value: str,
    expected_error: str,
    expected_call_count: int,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "invalid-template-source"
    new_recipe_harness.environment[environment_variable] = value

    result = new_recipe_harness.invoke(
        "new",
        target.name,
        "--owner",
        "Explicit-Owner",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert expected_error in result.stderr
    calls = new_recipe_harness.read_calls()
    assert len(calls) == expected_call_count
    assert all(call["tool"] == "git" for call in calls)
    assert not target.exists()


@pytest.mark.integration
def test_new_recipe_rejects_justfile_outside_repository_root_before_render(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "nested-template"
    new_recipe_harness.environment["STUB_GIT_ROOT"] = str(
        new_recipe_harness.template.parent.resolve()
    )

    result = new_recipe_harness.invoke(
        "new",
        target.name,
        "--owner",
        "Explicit-Owner",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert "justfile 必须位于模板 Git 仓库根目录" in result.stderr
    calls = new_recipe_harness.read_calls()
    assert len(calls) == 1
    assert calls[0]["arguments"][-2:] == ["rev-parse", "--show-toplevel"]
    assert not target.exists()


@pytest.mark.integration
def test_new_recipe_stops_when_gh_login_cannot_be_resolved(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "missing-gh-login"
    new_recipe_harness.environment["STUB_GH_LOGIN"] = ""

    result = new_recipe_harness.invoke(
        "new",
        target.name,
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert "无法从 GitHub CLI 读取当前登录账号" in result.stderr
    calls = new_recipe_harness.read_calls()
    assert [call["tool"] for call in calls] == ["git", "git", "git", "gh"]
    assert calls[-1]["arguments"] == ["api", "user", "--jq", ".login"]
    assert not target.exists()


@pytest.mark.integration
def test_new_recipe_rejects_invalid_explicit_owner_before_tools(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "invalid-owner"

    result = new_recipe_harness.invoke(
        "new",
        target.name,
        "--owner",
        "owner--name",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert "GitHub 仓库所有者必须使用 1 到 39 位" in result.stderr
    assert new_recipe_harness.read_calls() == []
    assert not target.exists()


@pytest.mark.integration
def test_new_recipe_locks_application_before_repository_creation(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "application-project"

    assert_successful_target(
        new_recipe_harness,
        target,
        target.name,
        "private",
        "application",
        "3.13",
        "--parent",
        str(parent),
        project_kind="application",
    )


@pytest.mark.integration
def test_new_recipe_stops_after_tool_failure(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "failed-uv"
    new_recipe_harness.environment["STUB_FAIL_TOOL"] = "uv"

    result = new_recipe_harness.invoke(
        "new",
        target.name,
        "private",
        "application",
        "3.13",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert [call["tool"] for call in new_recipe_harness.read_calls()] == [
        "git",
        "git",
        "git",
        "gh",
        "git",
        "git",
        "uvx",
        "uv",
    ]


@pytest.mark.integration
@pytest.mark.parametrize("parent_kind", ["missing", "file"])
def test_new_recipe_rejects_invalid_parent_before_tools(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    parent_kind: str,
) -> None:
    parent = tmp_path / parent_kind
    if parent_kind == "file":
        parent.write_text("not a directory", encoding="utf-8")

    result = new_recipe_harness.invoke(
        "new",
        "invalid-parent",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert "父目录不存在或不是目录" in result.stderr
    assert new_recipe_harness.read_calls() == []


@pytest.mark.integration
def test_new_recipe_rejects_existing_target_before_tools(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    target = parent / "existing-project"
    target.mkdir()

    result = new_recipe_harness.invoke("new", target.name, "--parent", str(parent))

    assert result.returncode != 0
    assert "目标目录已存在" in result.stderr
    assert new_recipe_harness.read_calls() == []


@pytest.mark.integration
@pytest.mark.parametrize(
    ("missing_variable", "expected_error", "expected_git_calls"),
    [
        ("STUB_GIT_NAME", "Git user.name", 1),
        ("STUB_GIT_EMAIL", "Git user.email", 2),
    ],
)
def test_new_recipe_requires_git_identity_before_render(
    new_recipe_harness: NewRecipeHarness,
    tmp_path: Path,
    missing_variable: str,
    expected_error: str,
    expected_git_calls: int,
) -> None:
    parent = tmp_path / "projects"
    parent.mkdir()
    new_recipe_harness.environment[missing_variable] = ""

    result = new_recipe_harness.invoke(
        "new",
        missing_variable.lower(),
        "--owner",
        "Explicit-Owner",
        "--parent",
        str(parent),
    )

    assert result.returncode != 0
    assert expected_error in result.stderr
    calls = new_recipe_harness.read_calls()
    assert len(calls) == expected_git_calls + 3
    assert all(call["tool"] == "git" for call in calls)
    assert not (parent / missing_variable.lower()).exists()


@pytest.mark.integration
@pytest.mark.skipif(
    shutil.which("pwsh") is None or shutil.which("just") is None,
    reason="pwsh and just are required",
)
def test_pwsh_script_preserves_exported_recipe_parameters(tmp_path: Path) -> None:
    capture_script = tmp_path / "capture.py"
    capture_script.write_text(
        "import json\nimport sys\nprint(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8",
    )
    python = str(Path(sys.executable)).replace("'", "''")
    probe_justfile = tmp_path / "justfile"
    probe_justfile.write_text(
        "\n".join(
            (
                'set minimum-version := "1.56.0"',
                "",
                '[script("pwsh", "-NoProfile", "-File")]',
                "probe $name $module $visibility $kind $python_version:",
                f"    & '{python}' capture.py $env:name $env:module "
                "$env:visibility $env:kind $env:python_version",
                "",
            )
        ),
        encoding="utf-8",
    )

    module = "他说 \"hello\"; $(Write-Output injected) 'single'"
    result = subprocess.run(
        (
            "just",
            "--justfile",
            str(probe_justfile),
            "--working-directory",
            str(tmp_path),
            "probe",
            "review-example",
            module,
            "private",
            "library",
            "3.12",
        ),
        check=False,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [
        "review-example",
        module,
        "private",
        "library",
        "3.12",
    ]


def test_justfiles_use_current_stable_syntax() -> None:
    root = REPOSITORY_ROOT / "justfile"
    generated = REPOSITORY_ROOT / "full/justfile"

    assert_modern_justfile(root)
    assert_modern_justfile(generated)

    root_recipe = root.read_text(encoding="utf-8")
    assert 'uvx := require("uvx")' in root_recipe
    assert 'git := require("git")' in root_recipe
    assert 'gh := require("gh")' in root_recipe
    assert (
        '[confirm("确认在 main 上创建模板版本提交和 annotated tag，'
        '并整体原子推送到 origin？")]' in root_recipe
    )
    assert 'shell("git branch --show-current") == "main"' in root_recipe
    assert 'error("bump 只能在 main 分支执行")' in root_recipe
    assert "git push --atomic --follow-tags origin HEAD" in root_recipe
    assert "push-release:" not in root_recipe

    generated_recipe = generated.read_text(encoding="utf-8")
    assert '[group("release")]' in generated_recipe
    assert "uv run prek update --cooldown-days 7" in generated_recipe
    assert "prek auto-update" not in generated_recipe
    assert (
        '[confirm("确认在 main 上创建版本提交和 annotated tag，'
        '并整体原子推送到 origin？")]' in generated_recipe
    )
    assert "git push --atomic --follow-tags origin HEAD" in generated_recipe
    assert "push-release:" not in generated_recipe


def test_generated_template_update_has_a_resumable_validation_phase() -> None:
    recipe = (REPOSITORY_ROOT / "full/justfile").read_text(encoding="utf-8")
    update_start = recipe.index("update-template:")
    finish_start = recipe.index("finish-template-update:")
    hooks_start = recipe.index("# 安装 pre-commit")
    update_recipe = recipe[update_start:finish_start]
    finish_recipe = recipe[finish_start:hooks_start]

    assert 'shell("git status --porcelain --untracked-files=normal")' in recipe
    assert "copier update --skip-answered" in update_recipe
    assert "--vcs-ref" not in update_recipe
    assert "select_copier_template_ref.py" not in recipe
    assert "just finish-template-update" in update_recipe

    ordered_commands = (
        "git diff --check",
        "git diff --cached --check",
        "'*.rej'",
        "uv lock",
        "uv sync --locked --all-groups",
        "uv run --no-sync prek run --all-files",
        "uv run --no-sync ruff check .",
        "uv run --no-sync ruff format --check .",
        "uv run --no-sync basedpyright",
        "uv run --no-sync pytest",
    )
    positions = [finish_recipe.index(command) for command in ordered_commands]
    assert positions == sorted(positions)
