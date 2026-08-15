# ADR-0005: 模板正式版本使用 stable vX.Y.Z 远端 tag

## Status

Superseded by [ADR-0007](0007-immutable-published-template-tags.md)

## Date

2026-08-08

## Context

Copier 会直接读取远端 tags，并从能按 PEP 440 解析的版本中选择最高版本。它不读取 GitHub Release
状态，因此 tag 一旦 push，tag-push workflow 就无法再阻止 Copier 看见它，也不存在“远端 tag 已存在、
但尚未正式发布”的可靠中间状态。

完整 SemVer 还包含 prerelease 和 build metadata；其中一部分写法不能按 PEP 440 解析。若 workflow
接受完整 SemVer，而 Copier 只接受其中一部分，GitHub Release 和模板自动选版就会形成两套正式版本集合。
annotated tag 与默认分支 ancestry 能表达维护者的发布意图，但在远端 tag 出现后校验这些属性，只能阻止
GitHub Release，不能撤回已经暴露给 Copier 的 ref。

## Decision

1. 模板正式版本只使用 stable `vX.Y.Z`，其中三个数字都遵循 SemVer 的无前导零规则；不发布 prerelease
   或 build metadata tag。
2. stable tag push 到远端时就构成正式模板发布，并立即成为 Copier 默认选版的输入；同一次 tag push
   触发 workflow 创建对应的 GitHub Release，不定义额外的“已打 tag、尚未正式”状态。
3. workflow 的 `v*` trigger 只是事件预过滤，随后只校验 stable 版本名；它不再对 tag object 类型或默认
   分支 ancestry 设置 push 后门禁。
4. 维护者仍应在默认分支的待发布 commit 上创建 annotated tag，但必须在 push 前保证这些条件；它们属于
   发布操作规范，而不是 Copier 可见性的技术闸门。
5. 显式按 tag、branch 或 commit 使用 Copier 时，以调用者给出的 ref 为准，不依赖默认最高版本选择。

## Consequences

- GitHub Release 与 Copier 自动选版共享同一组 stable 版本名，不需要维护 SemVer 与 PEP 440 的额外映射。
- stable tag 一旦误推就可能影响新建项目和 update；维护者只能删除错误 tag，或在不能安全删除时发布更高的
  修正版。workflow 不能撤销已经发生的远端 ref 更新。
- prerelease、build metadata 或其他 `v*` tag 不构成正式模板版本；workflow 会拒绝为其创建 Release，
  维护者仍需删除误推的远端 ref，因为 Copier 可能识别其中一部分名称。
- lightweight 或不在默认分支上的 stable tag 不会被 workflow 额外拦截，因此发布者必须在 push 前遵守
  annotated tag 与默认分支规范。

## Alternatives Considered

- workflow 接受完整 SemVer：GitHub Release 能表示更多版本，但 Copier 无法可靠自动选择完整集合。
- push 后校验 annotated object 与默认分支 ancestry：能阻止 GitHub Release，却不能阻止 Copier 消费已经
  存在的 stable ref，会制造两种互相矛盾的正式状态。
- 增加手动 workflow 或新的本地发布入口：可以重新安排部分副作用，但不能让 Copier 忽略已 push 的 tag，
  并增加个人模板仓库的发布操作面。

## Links

- [ADR-0007：公开模板 tag 不可变](0007-immutable-published-template-tags.md)
- [ADR Index](README.md)
- [Architecture Overview](../architecture/overview.md)
- [Repository README](../../README.md)
