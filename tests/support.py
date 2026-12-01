import subprocess
from pathlib import Path

from copier import run_copy


def run(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    """在指定测试项目内执行命令，失败时展示工具输出。"""
    result = subprocess.run(
        args, cwd=cwd, capture_output=True, encoding="utf-8", errors="replace"
    )
    if check:
        assert result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}"
    return result


def render(source: Path, project: Path, **answers: str) -> None:
    """用临时模板生成项目，未指定的项目名称按 Copier 的默认规则派生。"""
    data = {
        "repo_owner": "TemplateTest",
        "author_name": "Template Author",
        "author_email": "author@example.invalid",
        **answers,
    }
    run_copy(str(source), project, data=data, defaults=True, quiet=True)
