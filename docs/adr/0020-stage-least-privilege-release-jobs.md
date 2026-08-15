# ADR-0020：使用不可变 Action 与分阶段最小权限发布链

## 状态

已采纳

其中 Action SHA 与 actionlint/zizmor 条款已由
[ADR-0024](0024-use-readable-action-tags-without-workflow-scanners.md) 部分替代；Decision 3 中固定版本 Twine
metadata 检查已由 [ADR-0026](0026-validate-distributions-without-twine.md) 替代。分阶段最小权限发布链、
产物数量与归档安全检查继续有效。

## 日期

2026-08-11

## 当时遇到了什么

生成项目的 release workflow 把 tag 校验、依赖安装、构建、changelog、PyPI 上传与 GitHub Release 放在
同一个 job。CLI/library 因而在执行仓库代码和构建工具时同时持有 `contents: write` 与 `id-token: write`；
Application 虽不需要 PyPI，也复用同一条高权限结构。workflow 还通过可移动 tag 引用第三方 Action，
供应链内容可能在仓库 diff 不变时漂移。

正常 CI 的 Ruff、BasedPyright 与 pytest 分 job 仍适合 required checks，但正式 tag 的实际发行包需要在
任何发布权限出现前重新验证。Application、CLI 和 library 的 lock 与发布目标不同，发布链必须保持
profile-aware，不能为了统一 workflow 而改变 ADR-0008。

## 最后决定

1. 根 active workflows 与模板生成的 workflows 中，所有 `uses:` 都固定到上游仓库的完整 40 位 commit
   SHA，并保留可读版本注释。根和最终项目的 Renovate 对 active workflows 保持 `pinDigests: true`；
   模板 seed 的例行所有权继续遵守 [ADR-0012](0012-leaf-owned-hook-and-action-versions.md)。
2. 生成项目 release 先运行无发布权限的 `validate` job。它只有 `contents: read`，负责校验 tag 与项目
   版本一致、tag 是 annotated object 且 tagged commit 位于 `origin/main`，再按 profile lock 策略同步
   依赖，执行 Ruff、BasedPyright、pytest，并使用 `uv build --no-sources` 构建 wheel 与 sdist。
3. `validate` 必须确认可发布文件集合只有一个 wheel 和一个 sdist，运行固定版本 Twine 的
   `check --strict`，检查 wheel 压缩成员完整性、sdist 非空且不包含绝对路径或 `..` 逃逸路径；随后生成
   release notes，并通过同一 workflow 的 artifact 传递已经审查的产物。高权限 job 不重新 checkout、
   构建或执行发行包。
4. CLI/library 才生成 `publish-pypi` job。该 job 依赖 `validate`，使用名为 `release` 的 GitHub
   environment，只授予 `id-token: write`，并通过 `uv publish --trusted-publishing always` 强制使用
   PyPI Trusted Publishing；不接受静默凭据回退。
5. `github-release` 是独立 job，只授予 `contents: write`，下载同一份 artifact 后创建 GitHub Release。
   CLI/library 等待 PyPI 发布成功再执行；Application 直接等待 `validate`，不申请 OIDC、不发布 PyPI，
   但把严格验证后的 wheel 与 sdist 作为版本附件保留。通用模板仍不把 Python 包当成 Application 的部署
   产物，也不猜测容器、云平台或进程部署方式。
6. 根模板 release 不构建 Python 发行包。它拆成 `contents: read` 的 tag/version/annotated/main 预检与
   `contents: write` 的 GitHub Release job；预检只能保护 GitHub Release 副作用，不能撤销远端 tag 已经
   进入 Copier 选版的事实。
7. 根 CI 的 actionlint 与 zizmor 同时扫描根 active workflows 和三种渲染 profile；zizmor 对已知 Action
   强制 `hash-pin`，不保留按行号忽略项。

## 为什么这样选

- 执行仓库代码、解析依赖和构建产物时没有发布权限；OIDC 与 GitHub 内容写权限也不会出现在同一 job。
- artifact 是权限边界之间唯一传递的发行输入，发布 job 不重新生成内容。
- 完整 SHA 让评审看到的 Action 实现保持不变，Renovate 仍能通过显式 digest PR 维护 active 配置。
- 三种 profile 共享审计强度，但 lock 输入和 PyPI 目标继续按交付模型分流。

## 没有采用的方案

- 保留单 job，仅把权限放到 step 附近：GitHub Actions 权限至少是 job 级，无法隔离构建与发布。
- 只依赖正常 CI，不在 tag 上重验：发布 workflow 与 main CI 不互相等待，且实际发行包只在 release 中产生。
- Application 也发布 PyPI：部署型应用的公开发行目标不由通用模板决定。
- 高权限 job 重新 checkout 并构建：会让未发布代码再次在敏感权限上下文中执行，破坏 artifact 边界。
- 默认运行通用 wheel import 或 CLI 命令 smoke test：模板无法安全假定 import 副作用、外部服务或命令协议；
  具体项目仍可增加符合自身契约的安装后测试。

## 带来的影响

- Release 增加 runner 与 artifact 传输开销，但失败位置、权限所有权和恢复边界更清楚。
- Application 的 GitHub Release 会带经过严格校验的 Python 发行包，但实际部署仍由项目定义。
- PyPI 成功而 GitHub Release 失败时需要重跑后一个 job；两个外部平台与 Git refs 仍不能形成原子事务。
- Action 版本注释用于审查，真正执行的身份是完整 SHA；最终项目必须实际启用 Renovate 才会持续收到更新。

## 落实与确认

- 实施情况：已落实。
- 代码：`full/.github/workflows/ci.yml.jinja`、`full/.github/workflows/release.yml.jinja`、根
  `.github/workflows/ci.yml` 与 `.github/workflows/release.yml`。
- 维护：根与生成项目 Renovate 配置保留 digest pin；`.github/zizmor.yml` 强制 hash pin。
- 测试：渲染三种 profile 后检查 workflow 结构、权限、lock 分流、OIDC 分流、发行包与 YAML；根 CI
  再对根和渲染 workflow 运行 actionlint 与 zizmor。

## 替代关系

- 部分替代：[ADR-0002](0002-bump-and-release.md)、[ADR-0003](0003-ci-and-release-workflow-structure.md)
- 替代：[ADR-0004](0004-pin-setup-uv-to-exact-semver.md)

## 相关文档

- [版本与发布 Flow](../architecture/flows/version-and-release.md)
- [Architecture Overview](../architecture/overview.md)
- [ADR-0008：profile-specific uv.lock](0008-profile-specific-uv-lock-policy.md)
- [ADR-0012：最终项目维护 active Action 版本](0012-leaf-owned-hook-and-action-versions.md)
- [ADR-0026：不使用 Twine 重复检查发行包元数据](0026-validate-distributions-without-twine.md)
