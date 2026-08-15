# ADR-0002: Bump 完成版本提交、正式标签与原子推送

## Status

Implemented

其中：

- 三种项目统一使用 Commitizen `uv` provider 并提交 `uv.lock` 的决定已由
  [ADR-0008](0008-profile-specific-uv-lock-policy.md) 部分替代；
- `just bump` 的当前单步整体推送决定由
  [ADR-0022](0022-use-single-step-whole-bump-push.md) 更新；
- 单一高权限发布 job 的落实方式已由
  [ADR-0020](0020-stage-least-privilege-release-jobs.md) 部分替代。

其他决定保持有效。

## Date

2026-07-19

## Context

个人发版应是一条命令。发布者只会在待发布源码已经通过 CI 后执行 bump，因此版本号
变化不值得在本地重复完整质量检查。Commitizen 默认 bump 会创建 tag，但默认 tag
是 lightweight；正式版本需要 annotated tag。若 branch 和 tag 分开 push，网络或
权限失败可能让远端只收到一半发布状态。

三种项目都提交 uv 的跨平台 lock，以固定维护与 CI 环境；CLI 和第三方库的 lock 不会
进入发行包，也不会约束消费者解析。项目版本同时出现在 `pyproject.toml` 与 lock 中，
两者在 bump 后必须一致。发布的外部副作用应继续由 tag 触发的 GitHub Actions 负责，
而不是在本地直接上传 PyPI。

## Decision

1. `just bump` 是完整的本地发版入口，只允许在 `main` 分支执行，版本增量由
   Conventional Commits 自动推断。
2. Commitizen 直接更新版本、创建版本提交和 tag，不再由项目维护 Python bump 脚本。
3. `application`、`cli` 和 `library` 都使用 Commitizen 的 `uv` version provider，
   同时维护并提交 `pyproject.toml` 与 `uv.lock`。
4. Commitizen 配置 `annotated_tag = true`，使 `v<version>` 成为正式 tag object。
5. `justfile` 在 bump 成功后读取当前项目 tag，通过 `git push --atomic` 一次推送
   当前 `HEAD` 与这一个 tag；不使用会顺带推送其他 tag 的 `--follow-tags`。
6. 除发布分支白名单外，bump 不额外实现工作树或远端同步预检；发布者在干净、
   已同步且已通过 CI 的源码上执行命令，Git 和 Commitizen 的正常失败负责阻止
   无效步骤继续执行。
7. bump 不运行本地 Ruff、BasedPyright 或 pytest，也不直接发布 PyPI。
8. tag workflow 在产生外部状态前校验 tag 与项目版本一致、tag 是 annotated object，且
   tagged commit 位于 `origin/main` 历史。`cli` 和 `library` 使用
   `uv build --no-sources` 构建 wheel 与 sdist、Trusted Publishing 并创建带发行包的
   GitHub Release；`application` 只创建 GitHub Release，具体部署由项目定义。通用
   release 不执行安装后 smoke test，具体项目按自己的命令协议和运行环境增加。

## Alternatives Considered

- 自定义 Python 发布控制器：可以严格检查工作树、远端状态和允许变更集合，但会把
  Commitizen 已有的 bump 能力重新实现成每个生成项目都要维护的较重脚本。
- 直接使用 Commitizen 默认配置：步骤最少，但默认 lightweight tag 不符合正式发布
  语义，且不会把 branch 与 tag 推送到远端。
- CLI/library 使用 `pep621` provider：只修改项目元数据，但会让已提交的 `uv.lock`
  保留旧项目版本，无法通过后续 `--locked` 检查。
- branch 与 tag 分开 push：兼容性最好，但会产生远端半完成状态。
- `git push --follow-tags`：较短，却可能推送其他可达的 annotated tags。
- 所有完整项目统一发布 PyPI：配置最一致，但部署型应用未必是公开发行包，也无法由
  通用模板推断容器、云平台或进程部署方式。
- bump 前重跑全部质量检查：重复已经通过的 CI，增加个人发布等待时间；tag workflow
  仍负责版本一致性和实际构建。
- 本地 `uv publish`：把凭据、失败恢复和 GitHub Release 协调带回本机。

## Consequences

- 一条命令继续表达明确的正式发布意图，同时复用 Commitizen 已有能力而不维护专用
  Python 发布脚本。
- 三种项目的版本提交都包含 `pyproject.toml` 与 `uv.lock`，不会留下版本不一致状态。
- bump 在修改版本前拒绝非 `main` 分支，但不再提供额外的工作树和远端一致性保护；
  维护者仍需在合适状态下执行发版。
- 原子 push 失败时，本地 commit/tag 保留用于诊断或显式重试，远端引用保持不变。
- release workflow 不等待同一 push 上的新 CI；发布者承担“待发布 commit 已通过 CI”
  的前置条件。
- 远端引用更新成功后，PyPI 或 GitHub Release 仍可能独立失败，需要在 Actions 中重跑
  或按发布平台规则恢复。

## Links

- [ADR Index](README.md)
- [Version and Release Flow](../architecture/flows/version-and-release.md)
- [`full/justfile`](../../full/justfile)
- [`pyproject.toml.jinja`](../../full/pyproject.toml.jinja)
