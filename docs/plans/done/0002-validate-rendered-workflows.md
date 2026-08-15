# PLAN-0002: 校验模板渲染后的 GitHub Workflows

## Status

Done

完成日期：2026-08-09。

> 历史说明：本计划记录当时已经完成的扫描机制。该机制于 2026-08-12 按
> [ADR-0024](../../adr/0024-use-readable-action-tags-without-workflow-scanners.md) 退役；以下 Scope、
> Verification 与 Maintenance Boundary 仅描述当时状态，不代表当前实现。

## Scope

- 只在模板控制仓库的 GitHub CI 运行 actionlint 与 zizmor；本地环境和生成项目不增加依赖、hook、
  Just recipe 或 workflow；
- 从当前 CI checkout 的无 Git 临时快照渲染 application、CLI 和 library，避免 Copier 错选旧 tag；
- 每个 profile 强制保留 `ci.yml` 与 `release.yml` 基线，同时递归枚举所有 `.yml`、`.yaml` workflow；
- 两个扫描器消费同一份排序、去重的逐文件 manifest，避免 ignored 临时目录造成静默漏收集；
- actionlint 使用精确版本的官方容器，workspace 只读挂载且容器运行时禁网；
- zizmor 使用精确版本的临时 `uvx`，以 offline、strict collection、regular persona 和 GitHub
  annotations 运行，不接收 token、不使用 SARIF；
- `.github/zizmor.yml` 只为四个已经审查的 Action 仓库允许可读 ref，没有通配放行；
- Renovate 维护两个扫描器的 CI 版本，真实扫描绿色后自动合并；失败升级保持可见并等待判断。

这项门禁检查渲染出的本地 workflow 定义。它会审计远程 `uses:` 的引用方式、ref 和已知接口，但 offline
模式不会下载或递归审计远程 Action/reusable workflow 的实现代码。

## Implementation

- 当时的控制仓库 CI、zizmor 策略、manifest helper 与专属清单测试已由 ADR-0024 删除。
- 当前渲染与 workflow 结构契约见
  [profile 测试](../../../tests/test_profiles.py) 和
  [仓库契约测试](../../../tests/test_repository_contracts.py)。

CI 复用现有 checkout、uv 和同步步骤，不新增第二套 setup job。actionlint 由
`rhysd/actionlint:{version}` 官方容器提供；zizmor 由 `uvx "zizmor@{version}"` 临时解析。两者都不会
进入根 `pyproject.toml`、`uv.lock` 或生成项目。

## Verification

- `uv lock --check`：通过；
- `just --fmt --check`：通过；
- Ruff check/format：通过；
- BasedPyright：0 errors；
- 全量 pytest：63 passed；
- helper CLI：三种 profile 共生成六份基线 workflow 和稳定 manifest；
- actionlint `1.7.12` 官方产物检查根 CI 与六份渲染 workflow：通过；故意无效 workflow 返回 exit 1；
- zizmor `1.29.0` 逐文件 offline 扫描：exit 0，只有三个已记录的 informational ignore；
- 未授权 `acme/untrusted-action@v1` 反向探针触发 high `unpinned-uses` 并返回 exit 14；
- actionlint 官方容器命令将在 canonical 仓库首次 push 的同一 CI 中完成 runner 运输层确认；本机没有
  Docker，但同版本官方二进制、实际输入和退出码已验证。

## Maintenance Boundary

正常情况下无需人工安装、缓存清理或定期查版本。Renovate 绿色升级自动合并。只有新版扫描器新增 finding、
CLI 发生不兼容或上游产物不可用时，升级 PR 才保持失败，维护者再判断修复 workflow 或写带理由的最窄例外。

这不是绝对零维护：真正生效的安全门禁发现新问题时仍需要人的判断；被消除的是扫描器本身的例行安装与升级
工作，而不是安全判断。

## Design Record

- [Architecture Overview](../../architecture/overview.md)
- [Version and Release Flow](../../architecture/flows/version-and-release.md)
- [ADR-0003](../../adr/0003-ci-and-release-workflow-structure.md)
- [ADR-0004](../../adr/0004-pin-setup-uv-to-exact-semver.md)
- [actionlint official Docker usage](https://github.com/rhysd/actionlint/blob/v1.7.12/docs/usage.md#docker-image)
- [zizmor usage and exit codes](https://docs.zizmor.sh/usage/)
- [zizmor GitHub Actions integration](https://docs.zizmor.sh/integrations/)
