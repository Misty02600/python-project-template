# Architecture Overview

## 系统一句话

`python-project-template` 是单一、独立的 Copier 模板控制仓库：一套问答从唯一的 `full/` 模板源码生成
application、CLI 或 library 完整项目；它本身不是 Python 包，也不向其他模板提供共享配置输出。

## 公开生成入口

```mermaid
flowchart LR
    A["copier.yml\n固定 full/ 模板源码"] --> B{"project_kind"}
    B --> C["application\n所有者部署"]
    B --> D["cli\n命令行发行包"]
    B --> E["library\nimport API"]
```

分类只依据交付方式，不再叠加“是否有 CLI 入口”之类的第二维度：

| 输出 | 对外交付 | Python 承诺 | `uv.lock` 与 CI | 默认发布 |
|---|---|---|---|---|
| `application` | Web、worker、bot 等由所有者部署 | 一个 Copier 选择的次版本 | 提交；CI 使用 `--locked` | GitHub Release |
| `cli` | PyPI、`uvx`、pipx、pip 安装的命令 | 3.11–3.14 消费者兼容 | 忽略本地产物；CI fresh resolve | PyPI + GitHub Release |
| `library` | 被其他项目 import | 3.11–3.14 消费者兼容 | 忽略本地产物；CI fresh resolve | PyPI + GitHub Release |

三种完整项目都使用可安装的 `src` 布局和 build system。Application 不预设入口并提交每个
生成项目自己的 `uv.lock`；CLI 提供 console script，library 提供 `py.typed`，两者只把
PEP 621 依赖范围作为发行与消费者契约，uv 在本地生成的 lock 被忽略。测试先同步安装项目，
pytest 不通过路径注入暴露未安装源码。lock 分层理由见
[ADR-0008](../adr/0008-profile-specific-uv-lock-policy.md)。

## 源码模块

```text
python-project-template/
├── copier.yml       # 问答、固定源码目录和条件文件
├── full/            # 三种完整项目的唯一模板源码
├── tests/           # 渲染、所有权和更新契约
└── docs/            # 当前事实、长期决策、计划与临时审查
```

这些是主要实现位置，不再为每个目录或配置维护重复的逐文件说明；实现细节以源码和测试为准。

## 最重要的所有权规则

本仓库是一个完整模板来源，每个生成文件只有一个模板所有者。

- `full/` 拥有项目元数据、README、源码、测试、开发工具、CI、release 与 Renovate 配置；
- 生成项目在 `ruff.toml` 和 `pyrightconfig.json` 中分别配置 Ruff 和 BasedPyright，pytest 配置位于 `pyproject.toml`。
- README、包初始化文件、CLI 入口和示例测试由下游接手维护。Copier 在更新时排除这些路径；
- 生成项目只提交标准 `.copier-answers.yml`；`just update-template` 让 Copier 从该来源按默认规则选择
  更新版本；
- 默认 update 保留已经保存的 answers，不重新询问路由和 profile；不支持通过模板更新修改
  `project_kind`、`repo_owner`、`repo_name` 或 `module_name`。Application 可以显式修改 `python_version`；
  profile 与身份变化必须作为项目迁移单独处理；
- application、CLI 与 library 都由真实渲染和两版本 Copier update 测试保护。

当前边界见 [ADR-0014](../adr/0014-single-independent-copier-template.md)，它替代了
[ADR-0001](../adr/0001-template-model-and-ownership.md) 的两层模板模型；answers 演进规则见
[ADR-0011](../adr/0011-compatible-copier-answers-evolution.md) 与
[ADR-0023](../adr/0023-keep-project-identity-out-of-template-update.md)。

## 身份与来源边界

| 身份 | 当前来源 | 用在哪里 | 维护边界 |
|---|---|---|---|
| Copier 模板来源 | 根 `justfile` 所在 Git 仓库的 fetch `origin`；受支持的 GitHub HTTPS/SSH URL 规范化为公开 HTTPS | `just new` 让 Copier 按默认规则选择版本；来源作为 `_src_path` 写入 answers | 只使用远端已发布内容，不包含未 push 的本地修改；后续 update 仍由生成项目入口负责 |
| 生成仓库 `repo_owner` | `just new --owner`；省略时读取 `gh` 当前登录账号 | 生成项目 URL 与 `gh repo create` 的目标 | 每次生成的调用者决定；组织或其他 owner 必须显式指定 |
| 项目作者 | 最终目标路径会生效的 Git `user.name` / `user.email` | 包作者、许可证和 Git 提交元数据 | 只表示作者，不用于推断 GitHub owner |

直接交互生成项目时由调用者回答 `repo_owner` 和作者信息；`--defaults` 自动调用者必须用 `--data`
显式提供。模板来源、生成仓库 owner 和作者身份不能相互推导；当前来源发现策略见
[ADR-0015](../adr/0015-derive-template-source-from-fetch-origin.md)，身份分离边界延续自
[ADR-0010](../adr/0010-separate-template-source-repository-owner-and-author.md)。

项目简介不属于创建身份或模板更新协议。根 `just new` 与 Copier 都不采集简介，生成项目不会预置
PEP 621 `project.description`、CLI 帮助描述或 GitHub 仓库描述；这些面向用户的文案由项目维护者在明确
实际用途后分别补充。见 [ADR-0017](../adr/0017-defer-project-description.md)。

## 自动化边界

- 根 `just new` 负责渲染、按 profile 决定是否生成已跟踪 lock、初始提交和首次 GitHub push；
  它先验证 Git、justfile 就是 Git 仓库根目录、fetch origin、受支持的 GitHub URL、规范化 HTTPS 远端
  可访问性；它不自行枚举 tag，版本由 Copier 默认规则选择。远端探测禁用终端认证提示，来源预检失败
  都发生在目标目录创建前；
  只有 application 在首次提交前生成 `uv.lock`，CLI/library 的后续 uv 命令可以产生被忽略的
  本地 lock；默认创建同级项目，也可用 `--parent`
  选择已存在的父目录，最终目录名仍由 1 到 100 字符的 repository name 唯一决定；生成仓库 owner 默认来自 `gh`
  当前登录账号，也可用 `--owner` 显式指定有权限的组织或其他账号；只接受 `public/private`
  visibility；package 作者读取目标路径生效的 Git identity，缺失时在渲染前失败；
  该 recipe 在所有平台独立使用 pwsh 7.4+，不改变 Unix 上其他 recipes 的默认 shell；首次质量检查交给 CI；
- 根 `.cz.toml` 使用 Commitizen 的 `uv` version provider，把现有根 `pyproject.toml` 和 `uv.lock`
  中的版本作为模板版本来源。维护者在 `main` 上运行根 `just bump`；随后通过 `uvx` 创建版本提交和
  stable `vX.Y.Z` annotated tag，并使用 `git push --atomic --follow-tags origin HEAD` 整体推送当前提交
  与可达 annotated tags。远端 tag 本身立即进入 Copier 选版，根 release
  先在只读 job 中校验 stable 名称、项目版本、tag object 与 main ancestry，再由独立 `contents: write`
  job 创建 GitHub Release；公开 tag 永久保留且不得移动，错误内容使用更高 patch 修复；
- 生成项目 CI 把 Ruff、BasedPyright、pytest 分成独立 jobs；BasedPyright 默认只检查发行源码 `src`，
  类型检查、模板更新收尾和 release 验证安装所有可共同安装的 extras。存在互斥 extras 的叶子项目必须
  显式选择兼容组合或拆分检查；
- 模板控制仓库 CI 通过 pytest 真实渲染三种完整 profile，并解析生成 workflow 的 YAML、验证 job 结构、
  权限和关键命令；不运行 actionlint 或 zizmor，也不维护额外 manifest 扫描链；
- 模板控制仓库 CI 不安装 Just。CI 运行渲染、构建和升级测试；实际验证
  Just 参数解析、PowerShell 导出和创建编排的 integration 测试只在工具可用的本地完整测试中运行；
- 常规 Action 使用可读 major tag；setup-uv 使用上游存在的精确 semver tag。uv 工具固定到明确版本；uv
  资产校验沿用 setup-uv 的可选上游默认，仓库不额外维护 checksum；
- 生成项目的 `just bump` 只允许 main；命令复用 Commitizen 创建版本 commit 与 annotated tag，并
  整体原子推送 HEAD 与可达 annotated tags。Application 使用 `uv` provider 同步已提交 lock，
  CLI/library 使用 `pep621` provider 只更新项目元数据；
- release 的只读 `validate` job 按相同 profile lock 策略重新运行 Ruff、BasedPyright、pytest，构建一个
  wheel 与一个 sdist，确认发行目录只有这两个文件，再通过 artifact 传递结果。CLI/library 后续在 `release` environment
  中只用 `id-token: write` 执行 PyPI Trusted Publishing；GitHub Release 由独立且只有 `contents: write`
  的 job 创建。Application 跳过 PyPI，但会把检查后的 Python 发行包附加到 GitHub Release；
- 每个生成仓库的 Hosted Renovate 持续维护自己的第三方依赖；模板控制仓库只提供初始依赖结构和
  兼容范围，不用 custom manager 自动提高 Jinja 中的依赖版本。模板只有在配置兼容性或初始可用性
  确实要求时才修改依赖声明。统一的 PEP 621 `update-lockfile` 策略只刷新已经存在的 lock；
  CLI/library 没有已跟踪 lock 时不会因此新增一个。项目自身版本仍由 Commitizen 管理。
  模板不为 lock 刷新引入自托管 Renovate 或写权限更新机器人；application 的模板更新由维护者运行
  `just update-template` 按 Copier 默认规则选择远端版本，冲突解决或接手 Renovate PR 后用 `just finish-template-update`
  完成 lock 与质量检查，再合并。依赖版本所有权见
  [ADR-0009](../adr/0009-leaf-owned-dependency-updates.md)；
- 模板源码中的 pre-commit hook `rev` 由根 Renovate 维护（`minor`/`patch` 自动合并）；Action `uses` ref
  作为初始 seed，成为最终项目 active 配置后，由该项目 Renovate 持续维护具体版本。根仓库真正执行的 workflows
  仍由根 Renovate 维护，模板仍拥有 steps、permissions、inputs 和 hook args 等结构。详细 actor scope 见
  [ADR-0012](../adr/0012-leaf-owned-hook-and-action-versions.md)；
- uv patch 与 minor/major 分流：patch PR 在完整 CI 通过后通过 rebase 自动合并，不产生额外 merge
  commit；根与生成配置都设置 `platformAutomerge: false`，由 Renovate 确认状态检查完成后执行合并，
  不把正确性依赖在仓库可能尚未配置的 required checks 上。根与 Jinja workflow 中的 uv 工具版本
  精确固定，并由根 Renovate 检测；minor/major PR 只负责提示，必须由维护者协调相关 lock、build
  backend 和测试后人工合并。完整边界见 [ADR-0013](../adr/0013-coordinate-uv-minor-upgrades.md) 和
  [ADR-0025](../adr/0025-remove-uv-required-version-gate.md)。

生成项目的默认类型检查范围与 optional dependency 安装边界见
[ADR-0027](../adr/0027-type-check-source-with-compatible-extras.md)。

Copier 默认选版边界见 [ADR-0016](../adr/0016-use-copier-default-version-selection.md)。
单步 bump 与远端发布入口见 [ADR-0022](../adr/0022-use-single-step-whole-bump-push.md)，最小权限
发布链见 [ADR-0020](../adr/0020-stage-least-privilege-release-jobs.md)，Action 与 workflow 校验策略见
[ADR-0024](../adr/0024-use-readable-action-tags-without-workflow-scanners.md)。Just 相关控制层测试边界见
[ADR-0021](../adr/0021-keep-just-dependent-controller-tests-local.md)。

完整时序见 [版本与发布 Flow](flows/version-and-release.md)。

## 外部系统

- Copier 负责渲染和三方更新；
- GitHub Actions 执行 CI 与 release；
- Hosted Renovate 在每个生成仓库创建该仓库的依赖、active hook/Action 和模板更新 PR，但不执行仓库
  命令或替 application 写回 Copier 更新所需的 lock；配置文件本身不会安装 Renovate App；
- PyPI Trusted Publishing 接收 CLI/library 发行包；
- GitHub CLI 用于根 `just new` 的仓库创建和首次 push，也由最小 `contents: write` job 创建 GitHub Release。

## 继续阅读

- 按跨文件过程：[版本与发布](flows/version-and-release.md)
- 按长期选择：[ADR 索引](../adr/README.md)
- 按后续工作：[未完成计划](../plans/todo/README.md)
