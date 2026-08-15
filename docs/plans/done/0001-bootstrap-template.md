# PLAN-0001: 建立通用 Python Copier 模板

## Status

Done

这是首次实现的历史记录；其中共享配置层相关范围已由
[ADR-0014](../../adr/0014-single-independent-copier-template.md) 替代，不代表当前架构。

## Scope

- 新建独立 `python-project-template` 控制仓库；
- 实现 application、cli、library 与内部 shared-config；
- 实现配置继承、leaf-owned Ruff/BasedPyright/test CI 和按类型区分的 tag 发布；
- 以 Commitizen 原生 bump 实现 annotated tag，并由 `justfile` 完成 atomic push；
- 建立 repo docs、渲染测试和两版本更新测试。

## Verification

- application 与 cli 临时渲染；
- library 临时渲染；
- shared-config 临时渲染；
- shared-config v1 → v2 更新并保留 leaf 文件；
- application、cli 与 library 验证三 job CI、按交付模型分层的 lock、bump 配置和发布边界；
- Ruff、BasedPyright、pytest、`git diff --check`；
- 原有 `py-package` 与 `nonebot-plugin-template` 工作树无新增变化。

## Design Record

- [Architecture Overview](../../architecture/overview.md)
- [ADR-0014：只维护单一、独立的 Copier 模板来源](../../adr/0014-single-independent-copier-template.md)
- [Version and Release Flow](../../architecture/flows/version-and-release.md)
- [ADR Index](../../adr/README.md)
