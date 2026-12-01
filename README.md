# 🐍 python-project-template

[![Python >= 3.11](https://img.shields.io/badge/Python-%E2%89%A53.11-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml) [![Copier >= 9.17](https://img.shields.io/badge/Copier-%E2%89%A59.17-6F42C1?style=flat-square)](copier.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-2EA44F?style=flat-square)](LICENSE)

用于创建现代 Python 项目的 [Copier](https://copier.readthedocs.io/) 模板，支持 `application`、`cli` 和 `library` 三种交付方式。

## 项目类型

| 类型          | 适用场景                            | Python 策略                             | 发布方式              |
| ------------- | ----------------------------------- | --------------------------------------- | --------------------- |
| `application` | Web、worker、bot 等自行部署的应用   | 指定一个 CPython 次版本，提交 `uv.lock` | GitHub Release        |
| `cli`         | 通过 PyPI、`uvx` 或 pipx 安装的命令 | 测试 Python 3.11–3.14                   | PyPI + GitHub Release |
| `library`     | 被其他项目导入的 Python 包          | 测试 Python 3.11–3.14                   | PyPI + GitHub Release |

三种类型都采用可安装的 `src/<module>/` 布局，并预置 uv、Ruff、BasedPyright、pytest、Prek、Commitizen、GitHub Actions 和 Renovate。

生成项目在 `ruff.toml` 和 `pyrightconfig.json` 中分别配置 Ruff 和 BasedPyright，pytest 配置位于 `pyproject.toml`。

## 快速开始

使用 `just new` 前需要安装：

- [Just](https://just.systems/) 1.56.0 或更高版本；
- [uv](https://docs.astral.sh/uv/)；
- Git 与已登录的 [GitHub CLI](https://cli.github.com/)；
- PowerShell 7.4 或更高版本。

克隆模板后，在仓库根目录创建一个默认的 public CLI：

```console
git clone https://github.com/Misty02600/python-project-template.git
cd python-project-template
just new my-cli
```

创建 private application，并指定 Python、仓库所有者和目标目录：

```console
just new my-app private application 3.13 --owner my-org --parent ../projects
```

`just new` 会渲染项目、创建初始提交、创建 GitHub 仓库并推送 `main`。仓库名必须使用 1 到 100 位受 GitHub 支持的字符。入口不收集项目简介，也不会在包元数据、CLI 帮助或 GitHub 仓库中写入占位描述；维护者应在明确项目用途后自行补充。使用 `just --show new` 查看全部参数，使用 `just --list` 查看模板仓库的其他命令。

如果只想渲染文件，也可以直接调用 Copier：

```console
uvx --from "copier>=9.17,<10" copier copy --data project_kind=library https://github.com/Misty02600/python-project-template.git my-library
```

## 工作流

| 命令          | 用途                             |
| ------------- | -------------------------------- |
| `just sync`   | 创建 `.venv` 并同步依赖          |
| `just format` | 自动修复并格式化代码             |
| `just lint`   | 检查 lint 与格式                 |
| `just check`  | 运行静态类型检查                 |
| `just test`   | 运行测试                         |
| `just pr`     | 从当前工作分支向 main 创建 PR 并在浏览器中打开 |
| `just hooks`  | 安装提交 hooks                   |
| `just bump`   | 创建版本提交和 annotated tag，并立即整体原子推送到 `origin` |

模板发布新版本后，在干净的生成项目工作树中运行：

```console
just update-template
```

直接使用 Copier 时，Application 可以显式调整部署 Python 次版本：

```console
uvx --from "copier>=9.17,<10" copier update --skip-answered --data python_version=3.13
```

README、包初始化文件、CLI 入口和示例测试只在创建项目时生成。项目可以修改、移动或删除这些文件，后续模板更新会保留这些改动。重命名 README 或 CLI 模块时，需要同步调整 `pyproject.toml` 中的 `readme` 或 `[project.scripts]`。

模板更新不支持修改 `project_kind`、`repo_owner`、`repo_name` 或 `module_name` 等项目 profile
与身份答案；需要改变这些内容时，按项目迁移处理，而不是把它们作为普通 Copier update。

CLI 和 library 首次发布前，需要在 PyPI 配置 Trusted Publisher，并在 GitHub 创建名为 `release` 的 environment。Renovate 配置也需要为每个仓库实际启用 Hosted Renovate 后才会生效。

## 维护模板

日常修改先运行快速契约测试：

```console
just test-fast
```

修改 Copier 问答、模板文件、工具链、CI 或发布逻辑后运行完整测试：

```console
just test
```

`just test` 会尝试运行全部控制层测试；实际解析或执行 Just recipe 的 integration 测试只在本地存在
Just 和所需 PowerShell 时运行。模板控制仓库 CI 不安装 Just，因此远端门禁覆盖静态契约、渲染、更新、
构建和生成项目质量，完整的创建入口编排由工具齐全的本地测试覆盖。

模板改动合并到 `main` 且完整测试通过后，发布根模板版本：

```console
just bump
```

根 `.cz.toml` 使用现有 uv 项目的版本作为模板版本。`just bump` 会先验证当前分支是
`main`，再通过 `uvx` 临时运行 Commitizen，同步更新根 `pyproject.toml` 与 `uv.lock`，创建版本提交和
`vX.Y.Z` annotated tag，随后立即执行 `git push --atomic --follow-tags origin HEAD`，整体推送当前提交
与可达 annotated tags。远端 tag 会进入 Copier 的版本选择，并在只读预检通过后由独立的最小
`contents: write` job 创建 GitHub Release；已经公开的 tag 不应移动。

根与生成项目的常规 GitHub Actions 使用可读 major tag，`setup-uv` 使用上游发布的精确 semver tag。
生成项目在无发布权限的 job 中重新执行质量检查和构建，确认发行目录只有一个 wheel 和一个 sdist，再通过
artifact 把同一份产物交给后续 jobs；只有 CLI/library 会在 `release` environment 中申请 PyPI OIDC，
Application 不发布 PyPI。

Fork 这份模板时，通常需要同时检查 `copier.yml`、`full/`、生成项目 README、workflows 和对应测试。

详细设计与维护边界见：

- [架构概览](docs/architecture/README.md)
- [版本与发布流程](docs/architecture/flows/version-and-release.md)
- [架构决策记录](docs/adr/README.md)

## License

本模板采用 [MIT License](LICENSE)。
