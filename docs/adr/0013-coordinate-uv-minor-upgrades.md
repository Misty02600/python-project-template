# ADR-0013：uv patch 自动合并，minor 与 major 协调升级

## 状态

已采纳

其中共享配置层的 Renovate 验证范围已由 [ADR-0014](0014-single-independent-copier-template.md) 部分替代；
旧决定第 2 项中的 `required-version` 约束、第 3 项中的对应同步清单项和第 5 项的门禁决定已由
[ADR-0025](0025-remove-uv-required-version-gate.md) 替代；
workflow 精确 pin 与 uv patch/minor/major 协调升级规则仍有效。

以下正文保留 2026-08-09 的历史决策快照，其中关于 `required-version` 的现在时表述不代表当前政策。

## 日期

2026-08-09

## 当时遇到了什么

setup-uv workflow pin、`[tool.uv].required-version`、application/root lock 和可能相关的 build backend 共同
形成 uv 兼容边界。Renovate 能发现 workflow 中的新 uv 版本，但只更新一个 pin 并不能完成跨兼容边界的
迁移。uv 官方把 minor 版本作为可能包含破坏性变化的边界，lock 格式变化也只在 minor 版本发生；因此
`0.11.x` patch 与 `0.12` minor 不能采用同一自动合并政策。

现有 required-version 上界会让不完整的升级在 CI 中失败，但它只是最后防线，不是清晰的通知和维护流程。

## 最后决定

1. 根仓库与生成仓库的 Renovate 都对 `astral-sh/uv` 设置 `separateMinorPatch: true`，使 patch 与
   minor/major 候选分开。
2. uv patch PR 在正常 CI 通过后允许自动合并。patch 仍使用精确 workflow pin，并继续受
   required-version、lock 与测试约束。
3. uv minor 和 major PR 保持可见，但禁止自动合并。PR 是升级提示；维护者在同一协调变更中检查并同步
   workflow pin、`[tool.uv].required-version`、根/application lock、`uv_build` 范围（如受影响）、测试和
   文档，然后人工合并。
4. 模板 Jinja workflow 中的 setup-uv `with.version` 是明确的模板兼容性字段，根 Renovate 保留专用
   custom manager 发现它；这项例外不恢复其他 hook/Action seed 的双重例行所有权。
5. required-version 的 minor 上界继续作为漏改时的安全门禁。不得把“CI 会失败”当作允许自动合并
   minor/major 的替代方案。
6. Renovate 配置只有在 Hosted Renovate 实际安装并覆盖仓库时才会工作；建仓和发布清单必须确认这项
   外部前置条件。

## 为什么这样选

- patch 更新通常不跨 uv 的兼容边界，可以在完整 CI 保护下减少例行维护。
- minor/major 仍会出现在 PR 或 dashboard 中，不会因为禁止自动合并而变得不可见。
- 需要同步的所有耦合位置在一个人工审查事务中变化，避免 workflow 先升级而 required-version 或 lock
  仍停留在旧边界。

## 没有采用的方案

- 所有 uv 更新都自动合并：跨 minor 时容易产生只改 pin 的红色或不完整 PR。
- 用 `allowedVersions` 永久限制在当前 minor：能阻止破坏，但也会隐藏需要规划的新版本。
- 所有 uv 更新都人工处理：最保守，但会给兼容范围内的 patch 带来不必要的维护负担。
- 只依赖 required-version 让 CI 失败：能防止误合并，却把正常通知变成持续红色 PR。

## 带来的影响

- 日常 patch 可以自动完成；跨 minor/major 每次都需要一次明确的兼容迁移审查。
- `0.x` 版本中的 `0.11` 到 `0.12` 被 Renovate 分类为 minor，也按破坏性边界处理，不因主版本仍为 0
  而自动放行。
- 如果 Renovate App 未安装，配置不会主动通知维护者；该仓库仍需人工关注 uv 版本或启用 Hosted Renovate。

## 落实与确认

- 实施情况：已落实并完成本轮完整验证（2026-08-09）。
- 配置：根、`full` 与 `shared-config` Renovate 配置都分离 uv patch，并仅允许 patch automerge。
- 测试：仓库契约测试约束三份配置中的 uv 更新分类与 automerge 边界；整仓 57 项测试通过。

## 相关文档

- [ADR-0004：setup-uv 使用精确 semver tag](0004-pin-setup-uv-to-exact-semver.md)
- [ADR-0008：按交付模型决定是否跟踪 uv.lock](0008-profile-specific-uv-lock-policy.md)
- [ADR-0025：不使用 required-version 限制 uv 运行版本](0025-remove-uv-required-version-gate.md)
- [版本与发布流程](../architecture/flows/version-and-release.md)
- [uv versioning policy](https://docs.astral.sh/uv/reference/policies/versioning/)
