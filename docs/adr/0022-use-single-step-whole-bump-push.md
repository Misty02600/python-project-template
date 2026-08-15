# ADR-0022：Bump 使用单步整体原子推送

## 状态

已采纳

## 日期

2026-08-11

## 当时遇到了什么

[ADR-0019](0019-separate-local-bump-from-release-push.md) 将本地版本准备和远端发布拆成 `just bump` 与
`just push-release`，以便维护者在两步之间检查版本提交和 tag。实际维护流程不会执行这次中间检查，
两次命令与两次确认只增加操作步骤。动态查询本次精确 tag 也让简单的个人发布入口承担了额外 shell
求值，而发布者需要的是一个明确的单步命令。

## 最后决定

1. 根模板和生成项目都只提供单步 `just bump`，不再提供 `push-release`。
2. Just 在任何版本修改前显示一次明确确认，并且只允许在 `main` 分支运行。
3. Commitizen 创建版本提交与 annotated tag；随后使用
   `git push --atomic --follow-tags origin HEAD` 整体推送当前提交和可达的 annotated tags。
4. 接受 `--follow-tags` 可能同时推送本地其他可达、远端尚不存在的 annotated tags；不动态查询本次
   精确 tag，也不要求维护者手工填写 tag。
5. bump 不重复本地质量检查，也不直接执行 PyPI 或 GitHub Release 发布；维护者在运行前确认待发布的
   `main` 已通过 CI，远端 release workflow 继续负责版本、tag、质量与产物验证。

## 为什么这样选

- 一个命令和一次确认与实际维护习惯一致，命令名称继续表达完整的版本发布意图。
- atomic push 保证 branch 与 tags 不会只更新一半。
- 生成项目、根模板以及 NoneBot 模板采用相同的日常发布形状，减少模板间无收益差异。

## 没有采用的方案

- 保留两步入口：只有维护者会实际检查中间状态时才有价值。
- 动态查询并只推本次精确 tag：范围更窄，但增加 shell 求值和实现细节，不符合本仓库选择的简化方向。
- 只推 HEAD：不会把 Commitizen 创建的 tag 送到远端，也就不会触发正式发布。

## 带来的影响

- `just bump` 确认后会立即修改本地版本、创建 commit/tag 并更新远端；不再提供内置中间检查点。
- 本地遗留且可达的 annotated tags 可能一并推送；匹配 workflow 触发条件的 tag 会启动远端验证。
- atomic push 失败时，本地版本提交和 tags 保留，远端 branch 与 tags 都不更新。

## 落实与确认

- 实施情况：已落实。
- 代码：根 [`justfile`](../../justfile) 与生成项目 [`full/justfile`](../../full/justfile)。
- 测试：`tests/test_justfile.py` 与 `tests/test_profiles.py` 验证单步确认、main 门禁、整体 atomic push 和
  `push-release` 的移除。

## 替代关系

- 替代：[ADR-0019](0019-separate-local-bump-from-release-push.md)。
- 更新：[ADR-0002](0002-bump-and-release.md)、[ADR-0018](0018-use-root-commitizen-bump.md) 中的推送范围。

## 相关文档

- [版本与发布 Flow](../architecture/flows/version-and-release.md)
- [Architecture Overview](../architecture/overview.md)
