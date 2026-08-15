from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_controller_repository_keeps_its_uv_lock() -> None:
    assert (REPOSITORY_ROOT / "uv.lock").is_file()
    ignored = set(
        (REPOSITORY_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    )
    assert "uv.lock" not in ignored
    with (REPOSITORY_ROOT / "pyproject.toml").open("rb") as file:
        configuration = tomllib.load(file)
    assert "required-version" not in configuration["tool"]["uv"]


def test_root_renovate_tracks_template_tools_but_not_action_seeds() -> None:
    configuration = json.loads(
        (REPOSITORY_ROOT / ".github/renovate.json").read_text(encoding="utf-8")
    )
    assert "github-actions" not in configuration
    assert "enabledManagers" not in configuration
    custom_manager = next(
        manager
        for manager in configuration["customManagers"]
        if manager["description"] == "Update uv versions in Jinja workflow templates"
    )
    assert custom_manager["customType"] == "regex"
    assert custom_manager["managerFilePatterns"] == [
        r"/^full/\.github/workflows/.+\.ya?ml\.jinja$/"
    ]
    assert custom_manager["matchStrings"] == [
        r'version:\s+"(?<currentValue>[^"]+)"\{# renovate: '
        r"datasource=(?<datasource>\S+) depName=(?<depName>\S+) "
        r"versioning=(?<versioning>\S+) #\}"
    ]

    annotation = (
        "{# renovate: datasource=github-releases depName=astral-sh/uv versioning=npm #}"
    )
    workflows = "\n".join(
        (REPOSITORY_ROOT / path).read_text(encoding="utf-8")
        for path in (
            "full/.github/workflows/ci.yml.jinja",
            "full/.github/workflows/release.yml.jinja",
        )
    )
    assert workflows.count(annotation) == 5

    generated_configuration = json.loads(
        (REPOSITORY_ROOT / "full/.github/renovate.json").read_text(encoding="utf-8")
    )
    assert "github-actions" not in generated_configuration
    assert "enabledManagers" not in generated_configuration


def test_template_release_accepts_only_stable_semver_tags() -> None:
    workflow = (REPOSITORY_ROOT / ".github/workflows/release.yml").read_text(
        encoding="utf-8"
    )

    pattern_match = re.search(r"stable_version_pattern='([^']+)'", workflow)
    assert pattern_match is not None
    stable_version_pattern = re.compile(pattern_match.group(1))

    for version in ("0.1.0", "1.2.3", "10.20.30"):
        assert stable_version_pattern.fullmatch(version)
    for version in (
        "1",
        "1.2",
        "01.2.3",
        "1.02.3",
        "1.2.03",
        "1.2.3-rc.1",
        "1.2.3+build.5",
    ):
        assert stable_version_pattern.fullmatch(version) is None

    assert 'tag_version="${GITHUB_REF_NAME#v}"' in workflow
    assert 'project_version="$(python -c' in workflow
    assert 'tag_object_type="$(git cat-file' in workflow
    assert 'git merge-base --is-ancestor "$GITHUB_SHA" "origin/main"' in workflow
    assert "DEFAULT_BRANCH" not in workflow
    assert "GH_REPO: ${{ github.repository }}" in workflow
    assert "permissions: {}" in workflow
    assert workflow.count("contents: read") == 1
    assert workflow.count("contents: write") == 1
    assert "needs: validate" in workflow
    assert workflow.index("- name: Verify stable release tag") < workflow.index(
        "- name: Create GitHub release"
    )


def test_actions_use_readable_version_tags() -> None:
    root_workflow = (REPOSITORY_ROOT / ".github/workflows/ci.yml").read_text(
        encoding="utf-8"
    )
    root_release = (REPOSITORY_ROOT / ".github/workflows/release.yml").read_text(
        encoding="utf-8"
    )
    generated_workflows = "\n".join(
        (REPOSITORY_ROOT / path).read_text(encoding="utf-8")
        for path in (
            "full/.github/workflows/ci.yml.jinja",
            "full/.github/workflows/release.yml.jinja",
        )
    )
    all_workflows = "\n".join((root_workflow, root_release, generated_workflows))
    action_refs = re.findall(
        r"^\s*(?:-\s+)?uses:\s+([^@\s]+)@([^\s#]+)",
        all_workflows,
        re.MULTILINE,
    )
    assert action_refs
    for repository, ref in action_refs:
        pattern = r"v\d+\.\d+\.\d+" if repository == "astral-sh/setup-uv" else r"v\d+"
        assert re.fullmatch(pattern, ref)


def test_template_repository_uses_mit_license() -> None:
    license_text = (REPOSITORY_ROOT / "LICENSE").read_text(encoding="utf-8")
    readme = (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8")

    assert license_text.startswith("MIT License\n")
    assert "Copyright (c) 2026 Misty02600" in license_text
    assert "Permission is hereby granted, free of charge" in license_text
    assert "[MIT License](LICENSE)" in readme


def test_copier_requires_repository_owner_instead_of_assuming_template_owner() -> None:
    configuration = (REPOSITORY_ROOT / "copier.yml").read_text(encoding="utf-8")
    repo_owner = configuration[configuration.index("repo_owner:\n") :]
    repo_owner = repo_owner[: repo_owner.index("\nrepo_name:\n")]

    assert "default:" not in repo_owner
    assert "Misty02600" not in repo_owner


def test_readme_copier_commands_are_cross_shell_single_lines() -> None:
    readme = (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8")
    console_blocks = re.findall(r"```console\n(.*?)```", readme, flags=re.DOTALL)
    copier_commands = [
        line
        for block in console_blocks
        for line in block.splitlines()
        if "copier copy" in line or "copier update" in line
    ]

    assert copier_commands == [
        'uvx --from "copier>=9.17,<10" copier copy --data project_kind=library '
        "https://github.com/Misty02600/python-project-template.git my-library",
        'uvx --from "copier>=9.17,<10" copier update --skip-answered '
        "--data python_version=3.13",
    ]
    assert all(
        not line.endswith("\\")
        for block in console_blocks
        for line in block.splitlines()
    )


def test_repository_and_generated_projects_enforce_lf() -> None:
    for path in (".gitattributes", "full/.gitattributes"):
        assert (REPOSITORY_ROOT / path).read_text(encoding="utf-8") == (
            "* text=auto eol=lf\n"
        )


def test_root_readme_describes_single_step_bump_push() -> None:
    readme = (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8")

    assert "`just bump`" in readme
    assert "git push --atomic --follow-tags origin HEAD" in readme
    assert "`just push-release`" not in readme


def test_root_renovate_leaves_generated_dependency_versions_to_leaf_repositories() -> (
    None
):
    configuration = json.loads(
        (REPOSITORY_ROOT / ".github/renovate.json").read_text(encoding="utf-8")
    )
    assert all(
        r"full/pyproject\.toml\.jinja" not in pattern
        for manager in configuration["customManagers"]
        for pattern in manager["managerFilePatterns"]
    )
    template = (REPOSITORY_ROOT / "full/pyproject.toml.jinja").read_text(
        encoding="utf-8"
    )
    assert "renovate: datasource=pypi" not in template


def test_leaf_renovate_owns_generated_action_and_hook_versions() -> None:
    root_configuration = json.loads(
        (REPOSITORY_ROOT / ".github/renovate.json").read_text(encoding="utf-8")
    )
    generated_configuration = json.loads(
        (REPOSITORY_ROOT / "full/.github/renovate.json").read_text(encoding="utf-8")
    )

    assert "github-actions" not in root_configuration
    assert "pre-commit" not in root_configuration
    assert generated_configuration["pre-commit"] == {"enabled": True}
    assert "enabledManagers" not in generated_configuration
    jinja_workflows = "\n".join(
        (REPOSITORY_ROOT / path).read_text(encoding="utf-8")
        for path in (
            "full/.github/workflows/ci.yml.jinja",
            "full/.github/workflows/release.yml.jinja",
        )
    )
    hook_seeds = (REPOSITORY_ROOT / "full/.pre-commit-config.yaml").read_text(
        encoding="utf-8"
    )
    assert "uses:" in jinja_workflows
    assert "rev:" in hook_seeds


def test_renovate_scopes_dependency_update_policies() -> None:
    root_configuration = json.loads(
        (REPOSITORY_ROOT / ".github/renovate.json").read_text(encoding="utf-8")
    )
    generated_configuration = json.loads(
        (REPOSITORY_ROOT / "full/.github/renovate.json").read_text(encoding="utf-8")
    )
    for configuration in (root_configuration, generated_configuration):
        assert configuration["automergeType"] == "pr"
        assert configuration["automergeStrategy"] == "rebase"
        assert configuration["platformAutomerge"] is False

    python_rule = {
        "description": "Keep Python runtime updates coordinated across project files",
        "matchPackageNames": ["python"],
        "enabled": False,
    }
    uv_separation_rule = {
        "description": "Keep uv patch updates separate from compatibility migrations",
        "matchPackageNames": ["astral-sh/uv"],
        "separateMinorPatch": True,
    }
    uv_patch_rule = {
        "description": "Automerge uv patch updates after required checks pass",
        "matchPackageNames": ["astral-sh/uv"],
        "matchUpdateTypes": ["patch"],
        "automerge": True,
    }
    uv_migration_rule = {
        "description": "Require manual review for uv compatibility migrations",
        "matchPackageNames": ["astral-sh/uv"],
        "matchUpdateTypes": ["minor", "major"],
        "automerge": False,
    }
    controller_pep621_rule = {
        "description": "Refresh uv locks without narrowing PEP 621 dependency ranges",
        "matchManagers": ["pep621"],
        "rangeStrategy": "update-lockfile",
    }
    generated_pep621_rule = {
        "description": (
            "Refresh existing uv locks for in-range updates and replace out-of-range "
            "PEP 621 constraints"
        ),
        "matchManagers": ["pep621"],
        "rangeStrategy": "update-lockfile",
    }
    assert "pre-commit" not in root_configuration
    assert generated_configuration["pre-commit"] == {"enabled": True}

    for configuration in (
        root_configuration,
        generated_configuration,
    ):
        assert python_rule in configuration["packageRules"]
        assert uv_separation_rule in configuration["packageRules"]
        assert uv_patch_rule in configuration["packageRules"]
        assert uv_migration_rule in configuration["packageRules"]
        assert "rangeStrategy" not in configuration
        assert "lockFileMaintenance" not in configuration
        assert "autoApprove" not in configuration
        assert "automerge" not in configuration

    assert controller_pep621_rule in root_configuration["packageRules"]
    assert [
        rule
        for rule in root_configuration["packageRules"]
        if rule.get("automerge") is True
    ] == [uv_patch_rule]
    assert [
        rule
        for rule in generated_configuration["packageRules"]
        if rule.get("automerge") is True
    ] == [uv_patch_rule]
    assert generated_pep621_rule in generated_configuration["packageRules"]
    assert all(
        rule.get("matchFileNames") != ["full/pyproject.toml.jinja"]
        for rule in root_configuration["packageRules"]
    )


def test_bug_issue_form_keeps_simple_report_fields() -> None:
    issue_form_path = REPOSITORY_ROOT / "full/.github/ISSUE_TEMPLATE/bug-report.yml"
    form = yaml.safe_load(issue_form_path.read_text(encoding="utf-8"))
    assert isinstance(form, dict)
    assert form["name"] == "Bug 反馈"
    assert form["title"] == "Bug: 出现异常"
    assert form["description"] == "提交 Bug 反馈以帮助我们改进代码"
    assert form["labels"] == ["bug"]
    body = form.get("body")
    assert isinstance(body, list)
    assert all(isinstance(section, dict) for section in body)
    assert all(section.get("type") == "textarea" for section in body)
    assert [section.get("id") for section in body] == [
        "describe",
        "reproduction",
        "expected",
        "logs",
    ]
    sections = {section["id"]: section for section in body}
    assert sections["describe"]["validations"]["required"] is True
    assert sections["reproduction"]["validations"]["required"] is False
    assert sections["logs"]["attributes"]["label"] == "截图或日志"
