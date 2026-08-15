# ADR-0019：将本地版本 bump 与远端发布推送分开

## 状态

已替代；由 [ADR-0022](0022-use-single-step-whole-bump-push.md) 替代。

## 日期

2026-08-11

## 当时遇到了什么

根模板与生成项目的 `just bump` 都在 Commitizen 创建版本提交和 annotated tag 后立即执行
`git push --atomic`。命令名称只表达版本推进，却同时修改本地 Git 历史、更新远端 branch 与 tag，
并触发具有外部副作用的 release workflow。维护者无法在网络操作前审查版本提交和 tag，也容易把
“准备版本”误认为纯本地动作。

版本提交、tag 与 profile-specific lock 的一致性仍应由 Commitizen 维护；需要改变的是远端发布意图的
表达边界，而不是重新实现 bump 或改变 [ADR-0008](0008-profile-specific-uv-lock-policy.md) 的 lock 策略。

## 最后决定

1. 根模板与生成项目的 `just bump` 都只在 `main` 上运行，并在清晰确认后由 Commitizen 本地创建版本
   提交和 annotated tag；该 recipe 不执行 push 或发布。
2. 新增 `just push-release` 作为唯一的模板内置远端发布入口。名称、注释和确认提示必须明确说明它会把
   当前 `main` 的 `HEAD` 与当前项目版本对应的精确 tag 原子推送到 `origin`，并触发远端 release workflow。
3. `push-release` 在 push 前确认仍位于 `main`，并验证当前版本 tag 已存在；它不使用 `--follow-tags`，
   不扩大到其他本地 tag。
4. Application 继续使用 Commitizen `uv` provider 同步已提交 lock；CLI/library 继续使用 `pep621`
   provider，不提交本地生成的 lock；根模板继续同步根 `pyproject.toml` 与根 `uv.lock`。
5. 两个 recipe 都不重复运行完整质量检查，也不在本机上传 PyPI 或创建 GitHub Release。维护者在 bump 前
   确认待发布源码已经通过 CI，并在 push 前审查本地版本提交与 tag。

## 为什么这样选

- 本地版本准备可被检查、修正或取消，不会因一个含义过宽的命令立即产生远端副作用。
- 远端 Git refs 仍通过 atomic push 同步更新，避免 branch 与 tag 半完成。
- 显式 recipe 保留个人维护流程的简洁性，同时让命令名称和确认提示准确反映副作用。

## 没有采用的方案

- 保留 `bump` 自动 push，仅修改提示：仍无法在网络操作前检查版本提交，命令边界也继续含混。
- 让维护者手写任意 `git push`：步骤更少，但容易遗漏 branch/tag 原子性或误推其他 tag。
- 在 `push-release` 中重复构建与测试：会与 CI 和远端 release 预检重复，不能替代服务端最小权限边界。

## 带来的影响

- 正式发布从一条命令变为两个明确阶段：`just bump` 准备本地版本，检查后运行 `just push-release`。
- Commitizen 成功后即使暂不推送，本地版本提交与 tag 也会保留；远端和发布平台不会改变。
- atomic push 失败时，本地状态同样保留，远端 branch 与 tag 都不更新。

## 落实与确认

- 实施情况：已落实。
- 代码：根 [`justfile`](../../justfile) 与生成项目 [`full/justfile`](../../full/justfile)。
- 测试：`tests/test_justfile.py` 与 `tests/test_profiles.py` 验证 bump 无 push，且显式入口保留 main、tag
  与 atomic push 门禁。

## 替代关系

- 部分替代：[ADR-0002](0002-bump-and-release.md)、[ADR-0018](0018-use-root-commitizen-bump.md)

## 相关文档

- [版本与发布 Flow](../architecture/flows/version-and-release.md)
- [Architecture Overview](../architecture/overview.md)
