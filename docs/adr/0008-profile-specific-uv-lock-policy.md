# ADR-0008：按交付模型决定是否跟踪 `uv.lock`

## 状态

已采纳

其中共享配置层不拥有 lock 的条款已由 [ADR-0014](0014-single-independent-copier-template.md) 部分替代；
控制仓库与三种完整项目的 lock 政策仍有效。

## 日期

2026-08-09

## 当时遇到了什么

模板控制仓库、所有者部署的 application，以及通过 PyPI、`uvx`、pipx 或 pip 交付的
CLI/library 对依赖解析的要求并不相同。控制仓库需要稳定的测试工具环境；application
由仓库所有者运行，固定开发、CI 和部署使用的依赖集合有直接价值。CLI 和 library 的
最终使用者则只会依据发行包中的 PEP 621 依赖范围解析环境，维护仓库里的 lock 不会进入
发行包，也不会约束消费者。

若三种完整项目统一提交 lock，Copier 更新一旦修改 `pyproject.toml`，还必须在同一个
更新事务中刷新 lock。把这个步骤做成无人值守流程需要允许 Renovate 执行仓库命令，或给
每个下游新增具有写权限的 GitHub Actions 机器人。为纯 PyPI/`uvx` 交付的 CLI 和 library
承担这项权限与维护成本，与 lock 能提供的收益不相称。

uv 的通用项目文档仍建议把 `uv.lock` 提交到版本控制。本决定是针对当前 CLI/library
交付模型与个人维护规模的有意识例外，不把“不提交”表述为 uv 官方最佳实践。

## 最后决定

1. 模板控制仓库继续提交根 `uv.lock`，用于固定模板测试和质量工具环境。
2. `application` 提交每个生成项目自己的 `uv.lock`。新建项目和模板更新在维护者环境中
   运行 `uv lock`；CI 使用 `--locked` 验证声明与 lock 一致，但不写回分支。
3. 通过 PyPI、`uvx`、pipx 或 pip 面向消费者分发的 `cli` 和 `library` 不提交
   `uv.lock`。生成项目的 `.gitignore` 忽略 uv 在本地命令中自动产生的 lock；该文件只是
   本地工作产物，不属于版本、发行包或消费者契约。
4. `cli` 和 `library` 的 CI 在干净 job 中按 `pyproject.toml` 当前依赖范围重新解析，
   不使用 `--locked`。构建与发布同样不要求仓库中存在 lock。
5. `shared-config` 不拥有 leaf 的 `pyproject.toml` 或依赖图，因此不生成也不提交 lock。
6. Commitizen 的 version provider 按 profile 分层：`application` 使用 `uv`，使版本
   bump 同时更新已提交的 lock；`cli` 和 `library` 使用 `pep621`，只更新项目元数据。
   模板控制仓库是否采用 Commitizen 属于独立发布决定，不由根 lock 政策推导。
7. 不为刷新 lock 引入自托管 Renovate，也不新增具有仓库写权限的 GitHub Actions 更新
   机器人。Hosted Renovate 可以继续提出依赖或模板更新 PR，但 application 的 lock 刷新
   由维护者在合并前完成。统一的 PEP 621 `rangeStrategy: update-lockfile` 保持不变：
   依赖范围仍包含新版本时只刷新已有 lock，因此 application 可以得到 lock 变更，而没有
   已跟踪 lock 的 CLI/library 不会新增可提交 lock；超出范围时按 replace 策略更新声明范围，
   再由各 profile 的 locked 或 fresh CI 验证。
8. 如果 CLI 以后从“面向消费者分发”变为由仓库所有者部署、运行并需要可复现部署环境，
   必须通过新的 ADR 重新决定是否恢复跟踪 lock、`--locked` CI 和 `uv` provider；不能把
   这种交付模型变化静默并入现有 `cli` 默认值。

## 为什么这样选

- lock 保留在最需要可复现维护和部署环境的控制仓库与 application，不再把同一政策强加
  给交付语义不同的 profile。
- CLI/library 的默认 CI 直接验证当前依赖范围是否仍可解析，更接近新消费者安装时面对的
  环境，也避免维护一个不会随发行包交付的仓库状态。
- application 仍用一次人工更新事务把 Copier 变化、lock 和质量检查一起审查；这比仅为
  一个 lock 文件扩大机器人命令执行面或仓库写权限更符合当前个人仓库规模。
- provider 与是否跟踪 lock 一致，避免 CLI/library 的版本 bump 为一个被忽略的本地文件
  制造无意义变更。

## 没有采用的方案

- 三种完整项目全部提交 lock：可复现性最统一，但会让 CLI/library 承担额外更新事务，且
  该 lock 不会保护 PyPI 或 `uvx` 消费者。
- 三种完整项目全部不提交 lock：规则最少，但会失去 application 开发、CI 与默认部署依赖
  的可复现性，也会降低模板控制仓库测试环境的稳定性。
- 允许 Renovate `postUpgradeTasks` 自动执行 `uv lock`：能够形成完整 PR，但需要自托管或
  管理端命令白名单，并扩大高权限机器人的执行面。
- 给每个下游复制写权限更新 workflow：避免自托管 Renovate，却会把 token、并发、残留
  分支、冲突和 workflow 维护分散到所有仓库。

## 带来的影响

- 有利：application 和模板控制仓库保留可复现环境；CLI/library 的仓库政策与其实际发行
  契约一致；不增加新的高权限自动化基础设施。
- 代价：CLI/library 的 CI 可能在没有仓库变更时因依赖范围内的新版本而失败，复现时需要
  根据失败日志和当时解析结果定位；依赖上界与 Renovate 更新仍是主要控制手段。
- 代价：application 接受会改变依赖图的模板更新时，维护者必须运行 `uv lock` 并提交结果；
  漏做会由 `--locked` CI 拒绝。
- 约束：修改 lock 政策、CI 是否使用 `--locked` 或 Commitizen provider 时，必须把三者
  视为同一个 profile 契约同步审查。

## 落实与确认

- 实施情况：已完成（2026-08-09）
- 实现范围：根与生成项目的创建/update recipes、`full/.gitignore.jinja`、
  `full/pyproject.toml.jinja`、CI workflow、profile 与更新测试。
- 验证证据：application 首次生成并跟踪 lock，CI 使用 locked sync；CLI/library 在本地生成
  lock 后仍由 Git 忽略，CI 使用 fresh resolve；两版本 Copier 更新继续保持 profile 契约，
  根创建 recipe 仅在 application 初始提交前生成 lock。

## 替代关系

- 部分替代：[ADR-0001](0001-template-model-and-ownership.md)、
  [ADR-0002](0002-bump-and-release.md)、
  [ADR-0003](0003-ci-and-release-workflow-structure.md)

## 相关文档

- [架构总览](../architecture/overview.md)
- [版本与发布流程](../architecture/flows/version-and-release.md)
- [uv：项目 lockfile](https://docs.astral.sh/uv/concepts/projects/layout/#the-lockfile)
