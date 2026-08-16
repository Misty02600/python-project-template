# Flow: 从质量检查到版本发布

## 目的

本文只说明多个文件怎样串成一次发布，不逐句解释 workflow。根模板发布由根 `.cz.toml`、`justfile`、
`pyproject.toml` 与 `uv.lock` 协作；生成项目发布的具体实现见
[`ci.yml.jinja`](../../../full/.github/workflows/ci.yml.jinja)、
[`release.yml.jinja`](../../../full/.github/workflows/release.yml.jinja)和
[`full/justfile`](../../../full/justfile)。

## 依赖解析与模板更新

- 模板控制仓库提交根 `uv.lock`，固定自身测试和质量工具环境。
- Application 提交生成项目自己的 lock。新建项目由根 `just new` 生成；接受模板更新时，
  维护者用 `just update-template` 让官方 Copier 从 answers 记录的来源按默认规则选择版本；正常更新会继续调用
  `just finish-template-update` 完成冲突门禁、`uv lock` 和质量检查。Copier 冲突解决后或接手
  Renovate PR 时，也直接从后一条 recipe 继续。CI 使用 `--locked`，只验证声明与 lock 一致，
  不写回分支。
- CLI/library 不提交 lock，`.gitignore` 忽略 uv 在本地同步时自动生成的文件。每个 CI job
  从 PEP 621 范围 fresh resolve；构建与发布也不以仓库 lock 为输入。
- 模板只提供新项目的初始依赖结构和兼容范围；项目生成后，例行第三方依赖版本更新由每个下游仓库
  自己的 PEP 621 Renovate manager 负责。根 Renovate 不扫描 `full/pyproject.toml.jinja`。
  只有模板配置兼容性或初始可用性确实要求时，才通过 Copier 改变依赖结构或范围。
- 不为 application 的 lock 刷新运行自托管 Renovate 或写权限更新机器人。Hosted Renovate
  仍可提出模板 PR；其中会改变依赖图的 application PR 由维护者完成 lock 刷新。
- Renovate 的统一 PEP 621 `rangeStrategy: update-lockfile` 保持不变：范围内更新只刷新已有
  lock，因此会更新 application lock，却不会给 CLI/library 新增可提交 lock；超出范围时按
  replace 策略更新声明范围，再由 locked 或 fresh CI 验证。
- 模板源码中的 hook `rev` 与可读 Action `uses` ref 只提供初始 seed；渲染后的 active 配置由最终项目
  Renovate 例行维护具体版本。根 Renovate 只扫描根仓库真正执行的 workflows，不把 `full/` 中的 seed
  当作第二条持续更新路径。workflow/hook 的结构仍由模板通过 Copier 维护。
- uv 版本单独按兼容边界分流：patch PR 与 minor/major PR 分开，patch 在 CI 通过后可自动合并；minor/major
  只提示并等待人工协调相关 lock、build backend 与测试。workflow 的精确 uv 版本固定 CI 工具环境；
  协调完整性由人工审查和实际 lock、构建与测试结果确认。

## 正常路径

1. Push 或 pull request 触发 CI。
2. Application 从已提交 lock 同步依赖；CLI/library 分别在干净 job 中按声明范围重新解析。
   Ruff、BasedPyright 和 pytest 独立运行；待发布源码应已经通过这些检查。
3. 维护者在 main 上运行 `just bump`，直接创建版本提交与 tag 并整体推送到 `origin`。
4. Commitizen 创建版本 commit 和 `v<version>` annotated tag。Application 的 `uv`
   provider 同时更新 `pyproject.toml` 与已提交的 `uv.lock`；CLI/library 的 `pep621`
   provider 只更新 `pyproject.toml`。
5. recipe 通过 `git push --atomic --follow-tags origin HEAD` 同时推送当前 HEAD 与可达的 annotated
   tags；本地其他可达且远端尚不存在的 annotated tags 也会进入同一次 push。
6. Main push 启动 CI；版本 tag push 同时启动 release。Release 不等待这次 CI，维护者负责
   确认 bump 前的源码已经通过检查。
7. Release 的 `validate` job 只有 `contents: read`：校验 tag 文本与项目版本一致、tag 是 annotated
   object 且 tagged commit 位于 `origin/main`，再按 Application locked / CLI-library fresh resolve
   同步依赖，重新执行 Ruff、BasedPyright 与 pytest。
8. `validate` 构建 wheel 与 sdist，确认发行目录恰好包含各一个包，检查 wheel 压缩成员完整性以及
   sdist 非空且没有绝对路径或 `..` 逃逸路径，生成 release notes，并上传同一份短期 artifact。
9. CLI/library 的 `publish-pypi` 下载 artifact，在 `release` environment 中只持有 `id-token: write`，
   通过强制 Trusted Publishing 的 uv 命令发布 PyPI。Application 没有该 job。
10. `github-release` 下载同一 artifact，只持有 `contents: write`。CLI/library 等待 PyPI 成功；
    Application 直接等待 validate。三个 profile 都把检查后的 wheel 与 sdist 附加到 GitHub Release。

## 模板控制仓库发布

1. 模板变更合并到 `main`，并通过根仓库完整测试。
2. 维护者在根目录运行 `just bump`，直接创建模板版本提交和 tag 并整体推送；该入口只允许在 `main` 执行。
3. 根 `.cz.toml` 选择 Commitizen 的 `uv` version provider，同步更新根 `pyproject.toml` 与 `uv.lock`，再创建版本提交和 `vX.Y.Z` annotated tag。
4. recipe 通过 `git push --atomic --follow-tags origin HEAD` 同时推送当前 `HEAD` 与可达的 annotated
   tags。
5. 远端 tag 立即进入 Copier 默认选版，并触发根 `.github/workflows/release.yml`。只读 job 校验 stable
   名称、根项目版本、annotated object 与 main ancestry，独立 `contents: write` job 才创建 GitHub Release。
6. 已公开的模板 tag 不移动；错误内容通过更高版本修复。

## 三种发布结果

Application 构建并检查 Python wheel 与 sdist，把它们附加到 GitHub Release，但不申请 PyPI OIDC、
不发布 PyPI，也不把这些附件定义成容器、云平台或进程部署产物。

CLI 使用最低支持 Python 构建 wheel 与 sdist 并生成 release notes；质量与产物检查全部成功后，通过
artifact 把相同字节交给 PyPI 与 GitHub Release jobs。

Library 使用相同 Python、构建和发布路径。通用模板不猜测 CLI 无参数协议或 library
import 环境；需要安装后产物测试的具体项目自行增加。

## 状态变化与失败边界

Commitizen 成功而后续 atomic push 失败时，本地版本 commit 和 tag 会保留，远端 branch 与 tags
都不更新。Application 的本地提交包含项目元数据和 lock；CLI/library 不会为 bump 提交
本地自动生成的 lock。

远端收到 tag 后，Git refs 已经表达正式发布意图。validate 失败时没有发布 job 能运行。CLI/library
的 PyPI 成功而 GitHub Release 失败时，重跑后一个 job 即可继续使用同一 artifact；一旦任一外部发布
开始，PyPI、GitHub Release 与 Git refs 仍无法组成一个原子事务，失败需要按已有远端状态恢复。

Release 不恢复 uv cache，也不提供通用安装后 smoke test；它以构建成功、产物数量、归档完整性和安全路径
检查作为共享底线，具体项目再按自身 import、CLI 或服务契约增加执行测试。分 job 权限与 artifact 边界见
[ADR-0020](../../adr/0020-stage-least-privilege-release-jobs.md)，不再额外运行 Twine 的理由见
[ADR-0026](../../adr/0026-validate-distributions-without-twine.md)。

## 相关文件

- `.cz.toml`
- `justfile`
- `pyproject.toml`
- `uv.lock`
- `full/justfile`
- `full/pyproject.toml.jinja`
- `full/.github/workflows/ci.yml.jinja`
- `full/.github/workflows/release.yml.jinja`
- `full/cliff.toml`

## 相关 ADR

- [ADR-0002：Bump 与发布入口](../../adr/0002-bump-and-release.md)
- [ADR-0003：CI 与 release 的职责结构](../../adr/0003-ci-and-release-workflow-structure.md)
- [ADR-0008：按交付模型决定 lock 政策](../../adr/0008-profile-specific-uv-lock-policy.md)
- [ADR-0009：下游仓库持续维护依赖版本](../../adr/0009-leaf-owned-dependency-updates.md)
- [ADR-0011：Copier answers 兼容演进](../../adr/0011-compatible-copier-answers-evolution.md)
- [ADR-0012：最终项目维护 active hook/Action 版本](../../adr/0012-leaf-owned-hook-and-action-versions.md)
- [ADR-0013：协调 uv minor/major 升级](../../adr/0013-coordinate-uv-minor-upgrades.md)
- [ADR-0016：使用 Copier 默认模板版本选择](../../adr/0016-use-copier-default-version-selection.md)
- [ADR-0018：根模板通过 Commitizen 发布版本](../../adr/0018-use-root-commitizen-bump.md)
- [ADR-0019：分开本地 bump 与远端发布推送](../../adr/0019-separate-local-bump-from-release-push.md)
- [ADR-0020：分阶段最小权限发布链](../../adr/0020-stage-least-privilege-release-jobs.md)
- [ADR-0022：Bump 使用单步整体原子推送](../../adr/0022-use-single-step-whole-bump-push.md)
- [ADR-0023：项目 profile 与身份不通过模板更新修改](../../adr/0023-keep-project-identity-out-of-template-update.md)
- [ADR-0024：使用可读 Action tag，不运行专用 workflow 扫描器](../../adr/0024-use-readable-action-tags-without-workflow-scanners.md)
- [ADR-0025：不使用 required-version 限制 uv 运行版本](../../adr/0025-remove-uv-required-version-gate.md)
- [ADR-0026：不使用 Twine 重复检查发行包元数据](../../adr/0026-validate-distributions-without-twine.md)

返回 [架构阅读入口](../README.md)。
