from __future__ import annotations

import re
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
STABLE_ANSWER_KEYS = {
    "author_email",
    "author_name",
    "copyright_year",
    "module_name",
    "project_kind",
    "python_version",
    "repo_name",
    "repo_owner",
}
UNSUPPORTED_UPDATE_IDENTITY_KEYS = {
    "module_name",
    "project_kind",
    "repo_name",
    "repo_owner",
}


def question_block(configuration: str, name: str) -> str:
    match = re.search(
        rf"(?ms)^{re.escape(name)}:\n(?P<body>.*?)(?=^[a-z_][a-z0-9_]*:\n|\Z)",
        configuration,
    )
    assert match is not None
    return match.group("body")


def stored_choice_values(configuration: str, question: str) -> set[str]:
    choices = question_block(configuration, question).split("  choices:\n", 1)[1]
    return set(re.findall(r"^ {4}[^:\n]+:\s*(\S+)\s*$", choices, flags=re.MULTILINE))


def test_copier_answers_schema_keeps_stable_update_identifiers() -> None:
    configuration = (REPOSITORY_ROOT / "copier.yml").read_text(encoding="utf-8")
    question_keys = set(
        re.findall(r"^([a-z][a-z0-9_]*):\n", configuration, flags=re.MULTILINE)
    )

    # New questions remain allowed, but removing or renaming a persisted key requires
    # an explicit answers migration.
    assert STABLE_ANSWER_KEYS <= question_keys
    assert "project_description" not in question_keys
    assert stored_choice_values(configuration, "project_kind") == {
        "application",
        "cli",
        "library",
    }

    assert '  default: "{{ _folder_name }}"' in question_block(
        configuration, "repo_name"
    )


def test_copier_uses_single_full_template_and_standard_answers_file() -> None:
    configuration = (REPOSITORY_ROOT / "copier.yml").read_text(encoding="utf-8")

    assert "_subdirectory: full" in configuration
    assert "_answers_file: .copier-answers.yml" in configuration
    assert "output_mode" not in configuration
    assert "shared-config" not in configuration
    assert ".copier-answers.python.yml" not in configuration


def test_update_contract_keeps_profile_and_identity_answers_unchanged() -> None:
    readmes = (
        (REPOSITORY_ROOT / "README.md").read_text(encoding="utf-8"),
        (REPOSITORY_ROOT / "full/README.md.jinja").read_text(encoding="utf-8"),
    )

    for readme in readmes:
        assert "模板更新不支持修改" in readme
        assert all(f"`{key}`" in readme for key in UNSUPPORTED_UPDATE_IDENTITY_KEYS)
    assert "--data python_version=3.13" in readmes[0]
    assert "--data python_version=3.13" in readmes[1]
