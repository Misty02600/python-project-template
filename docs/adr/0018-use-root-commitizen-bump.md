# ADR-0018: 根模板通过 Commitizen 发布版本

- Status: Accepted
- Date: 2026-08-10
- Push scope superseded by: [ADR-0022](0022-use-single-step-whole-bump-push.md)。

## Context

根模板仓库已经提交用于测试工具环境的 `pyproject.toml` 与 `uv.lock`，也通过稳定 Git tag 向 Copier 暴露版本，但过去没有与生成项目同样明确的根发布入口。依赖手工改版本、创建 tag 和分别推送分支与 tag，容易使根项目版本、lock、tag 类型或远端引用不同步。

## Decision

- 根目录新增 `.cz.toml`，使用 Commitizen 的 `uv` version provider，让根 `pyproject.toml` 与 `uv.lock` 中的版本同步推进。
- 版本遵循 PEP 440，tag 使用 `v$version`，并创建 annotated tag。
- 根 `justfile` 提供带确认的 `just bump`；该命令只允许在 `main` 运行。
- Commitizen 通过 `uvx --from 'commitizen>=4.16,<5'` 临时执行，不加入根开发依赖。
- bump 成功后，命令只把当前 `HEAD` 和本次精确 tag 通过 `git push --atomic` 推送到 `origin`。
- bump 不重复运行完整测试；维护者在调用前确认 `main` 已通过根仓库 CI。
- 根配置只管理模板控制仓库版本，与 `full/` 生成项目自己的 Commitizen provider 和发布结果相互独立。

## Alternatives Considered

- 完全手工创建模板 tag：步骤少，但无法统一根版本、lock、annotated tag 和原子推送语义。
- 在 `.cz.toml` 再保存一份 Commitizen 内部版本：会与已有 `pyproject.toml` 形成重复版本来源。
- 把 Commitizen加入根开发依赖：能由 lock 固定工具，但为低频发布命令扩大日常测试环境。
- 使用 `git push --follow-tags`：会隐式携带其他本地 annotated tags，范围大于本次发布。

## Consequences

- 根模板版本由现有 uv 项目元数据与 lock 共同表达，不新增第三份版本值。
- `uvx` 首次执行需要能取得约束范围内的 Commitizen 4.x。
- atomic push 失败时，本地版本提交和 tag 会保留，远端 branch 与 tag 都不会部分更新。
- 模板维护者需要先在 `main` 完成审查和 CI，再确认执行 bump。

## Links

- [Architecture Overview](../architecture/overview.md)
- [版本与发布 Flow](../architecture/flows/version-and-release.md)
