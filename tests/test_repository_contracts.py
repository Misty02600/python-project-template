from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest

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


@pytest.mark.parametrize(
    "path", [".github/renovate.json", "full/.github/renovate.json"]
)
def test_renovate_update_policy(path: str) -> None:
    config = json.loads((REPOSITORY_ROOT / path).read_bytes())
    assert config["platformAutomerge"] is False
    assert config["automergeStrategy"] == "rebase"
    assert config["pre-commit"]["enabled"] is True
    rules = config["packageRules"]
    automatic = [rule for rule in rules if rule.get("automerge")]
    (pep621,) = [rule for rule in rules if rule.get("matchManagers") == ["pep621"]]
    assert pep621["rangeStrategy"] == "update-lockfile"
    if path.startswith("full/"):
        assert len(automatic) == 1
        assert automatic[0]["matchPackageNames"] == ["astral-sh/uv"]
        assert automatic[0]["matchUpdateTypes"] == ["patch"]
    else:
        assert any(
            rule.get("matchPackageNames") == ["astral-sh/uv"]
            and rule.get("matchUpdateTypes") == ["patch"]
            for rule in automatic
        )
        assert any(
            rule.get("matchManagers") == ["pre-commit"]
            and rule.get("matchUpdateTypes") == ["minor", "patch"]
            for rule in automatic
        )
        assert len(automatic) == 2
        # 用 Renovate 配置中的表达式匹配实际模板，允许注释文案独立调整。
        (manager,) = config["customManagers"]
        pattern = re.compile(manager["matchStrings"][0].replace("(?<", "(?P<"))
        for template in (REPOSITORY_ROOT / "full/.github/workflows").glob("*.jinja"):
            matches = list(pattern.finditer(template.read_text(encoding="utf-8")))
            assert matches
            assert all(m["depName"] == "astral-sh/uv" for m in matches)
