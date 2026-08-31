# Architecture Decision Records

ADR 只记录已经确认、会长期约束模板结构的决策。当前系统事实见
[Architecture Overview](../architecture/overview.md)，跨文件行为见
[版本发布](../architecture/flows/version-and-release.md)。未决工作进入对应 todo plan，不写成 ADR 结论。

| ADR | Status | 决策范围 |
|---|---|---|
| [ADR-0001](0001-template-model-and-ownership.md) | 已替代 | 原三种完整项目、内部共享输出和文件所有权模型 |
| [ADR-0002](0002-bump-and-release.md) | 部分替代 | Commitizen bump、annotated tag 与原 atomic push 发布入口 |
| [ADR-0003](0003-ci-and-release-workflow-structure.md) | 部分替代 | CI 职责拆分、Python 策略与原单 job 发布结构 |
| [ADR-0004](0004-pin-setup-uv-to-exact-semver.md) | 已采纳 | setup-uv 使用上游精确 semver tag，由 ADR-0024 恢复 |
| [ADR-0005](0005-template-release-tags.md) | Superseded | 原模板 stable tag 版本范围与远端发布语义 |
| [ADR-0006](0006-accept-setup-uv-optional-checksums.md) | 已采纳 | uv 资产校验沿用 setup-uv 的可选上游默认 |
| [ADR-0007](0007-immutable-published-template-tags.md) | 已采纳 | 公开模板 tag 永久保留、不可移动，错误版本使用更高 patch 修复 |
| [ADR-0008](0008-profile-specific-uv-lock-policy.md) | 已采纳 | 控制仓库与 application 跟踪 lock，CLI/library 使用 fresh resolve |
| [ADR-0009](0009-leaf-owned-dependency-updates.md) | 已采纳 | 模板只提供初始依赖范围，下游仓库持续维护版本 |
| [ADR-0010](0010-separate-template-source-repository-owner-and-author.md) | 部分替代 | 身份分离仍有效；固定 canonical source 机制由 ADR-0015 替代 |
| [ADR-0011](0011-compatible-copier-answers-evolution.md) | 部分替代 | 普通更新保留历史 answers；profile/身份显式修改边界由 ADR-0023 替代 |
| [ADR-0012](0012-leaf-owned-hook-and-action-versions.md) | 已采纳 | 最终项目 Renovate 例行维护 active hook 与 Action 版本 |
| [ADR-0013](0013-coordinate-uv-minor-upgrades.md) | 部分替代 | uv patch 自动合并与 minor/major 协调仍有效；required-version 门禁由 ADR-0025 替代 |
| [ADR-0014](0014-single-independent-copier-template.md) | 已采纳 | 只维护 application、CLI、library 的单一独立 Copier 模板来源 |
| [ADR-0015](0015-derive-template-source-from-fetch-origin.md) | 部分替代 | fetch origin 来源推导继续有效；严格 tag 选版由 ADR-0016 替代 |
| [ADR-0016](0016-use-copier-default-version-selection.md) | 已采纳 | copy、手动 update 与 Hosted Renovate 使用 Copier 默认选版 |
| [ADR-0017](0017-defer-project-description.md) | 已采纳 | 创建时不采集项目简介，由生成项目维护者后续补充 |
| [ADR-0018](0018-use-root-commitizen-bump.md) | 部分替代 | 根模板通过 Commitizen 准备版本，原 bump 自动 push 已替代 |
| [ADR-0019](0019-separate-local-bump-from-release-push.md) | 已替代 | 原 bump 与 push-release 两阶段发布入口 |
| [ADR-0020](0020-stage-least-privilege-release-jobs.md) | 部分替代 | 分阶段最小权限发布链继续有效；Action、扫描与 Twine 条款分别由 ADR-0024、ADR-0026 替代 |
| [ADR-0021](0021-keep-just-dependent-controller-tests-local.md) | 已采纳 | 控制仓库 CI 不安装 Just，实际 recipe 测试按本地工具条件运行 |
| [ADR-0022](0022-use-single-step-whole-bump-push.md) | 已采纳 | bump 单步整体原子推送当前 HEAD 与可达 annotated tags |
| [ADR-0023](0023-keep-project-identity-out-of-template-update.md) | 已采纳 | 项目 profile 与身份不通过普通模板更新修改 |
| [ADR-0024](0024-use-readable-action-tags-without-workflow-scanners.md) | 已采纳 | Action 使用可读版本 tag，CI 不运行 actionlint/zizmor |
| [ADR-0025](0025-remove-uv-required-version-gate.md) | 已采纳 | 项目元数据不限制 uv 运行版本，保留 workflow 精确 pin 与 Renovate 分流 |
| [ADR-0026](0026-validate-distributions-without-twine.md) | 已采纳 | 发行前保留构建和归档检查，不额外运行 Twine metadata 检查 |
| [ADR-0027](0027-type-check-source-with-compatible-extras.md) | 已采纳 | 默认类型检查发行源码，并安装所有可共同安装的 extras |
