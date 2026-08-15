# ADR-0004: setup-uv 固定到精确 semver tag

## Status

Accepted (restored by [ADR-0024](0024-use-readable-action-tags-without-workflow-scanners.md) after being superseded
by [ADR-0020](0020-stage-least-privilege-release-jobs.md))

## Date

2026-08-08

## Context

ADR-0003 选择让 GitHub Actions 使用可读的 major tag，并由 Renovate 维护。`setup-uv`
从 v8 起不再发布 `v8` 或 `v8.0` 这样的浮动 Git ref，只发布完整 semver tag；因此
`astral-sh/setup-uv@v8` 不能被 GitHub Actions 解析，根 CI 和生成项目的 CI/release 都会
在安装 uv 前失败。

当前模板仍希望留在 setup-uv v8 线路，并保留可读引用。这个例外只涉及 Action 自身的
Git ref；`with.version` 中被安装的 uv 版本继续独立固定和更新。

## Decision

1. 根 workflow 和完整项目 workflow 中的 setup-uv 统一使用上游实际存在的完整 semver
   tag，当前为 `astral-sh/setup-uv@v8.3.2`。
2. Renovate 继续维护该精确 tag；patch/minor 更新通过依赖 PR 进入，不把 `@v8` 当作版本
   范围。
3. setup-uv 的 major 升级仍需显式审查，不因修复不可解析引用而顺带切换到 v9。
4. 其他 GitHub Actions 继续遵守 ADR-0003 的可读 major-tag 策略，除非对应上游也没有发布
   可解析的浮动 major ref。

## Alternatives Considered

- 保留 `@v8`：上游没有该 tag 或 branch，GitHub Actions 无法下载 Action。
- 直接使用 `@v9`：存在可解析版本，但会越过已确认的 v8 范围并混入无关 major 升级。
- 固定 commit SHA：不可移动且安全边界更强，但不符合当前对可读引用的偏好；本次选择上游
  发布的精确 semver tag。

## Consequences

所有 setup-uv 引用都能解析到已发布版本，且代码审查中可以直接看到所用版本。上游发布新
patch/minor 后，仓库不会自动漂移，必须由 Renovate PR 或人工变更更新。精确 tag 仍不等于
commit SHA；如以后采用更严格的供应链策略，应另行记录决定。

## Links

- [ADR-0003](0003-ci-and-release-workflow-structure.md)
- [setup-uv v8.0.0 release](https://github.com/astral-sh/setup-uv/releases/tag/v8.0.0)
- [setup-uv v8.3.2 release](https://github.com/astral-sh/setup-uv/releases/tag/v8.3.2)
- [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
