from pathlib import Path

import yaml


def test_copier_preserves_persisted_answer_keys() -> None:
    config = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "copier.yml").read_bytes()
    )
    assert {
        "author_email",
        "author_name",
        "copyright_year",
        "module_name",
        "project_kind",
        "python_version",
        "repo_name",
        "repo_owner",
    } <= config.keys()
    assert set(config["project_kind"]["choices"].values()) == {
        "application",
        "cli",
        "library",
    }
