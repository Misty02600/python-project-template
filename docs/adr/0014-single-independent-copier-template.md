# ADR-0014：只维护单一、独立的 Copier 模板来源

## 状态

已采纳；替代 [ADR-0001](0001-template-model-and-ownership.md) 的两层模板模型，以及其他 ADR 中仅适用于共享配置层的条款。

## 日期

2026-08-10

## 当时遇到了什么

仓库原设计同时生成完整 Python 项目和供专用模板组合的配置层。后者需要额外的输出路由、独立 answers、
文件逐字节同步、两段 Copier update、专用 Renovate 所有权以及针对中间模板的文档与测试。它把本仓库从
可独立使用的 Python 项目模板扩展成跨仓库共享配置提供者，也让公开 answers 协议和维护边界依赖另一个
模板的实现。

最终产品边界已经明确：本仓库应当让使用者直接生成完整项目，或 Fork 后建立自己的模板来源并独立维护；
不再承担任何专用模板的共享配置同步职责。仓库尚无初始提交，因此可以在首次公开基线前删除旧输出协议，
无需为已经发布的模板版本设计兼容迁移。

## 最后决定

1. `copier.yml` 固定从 `full/` 渲染，并只写入标准 `.copier-answers.yml`；不再暴露输出模式问题。
2. application、CLI 和 library 仍是完整模板的三个公开项目类型，继续保留各自成熟的 lock、兼容性、入口、
   CI 与发布语义。
3. 删除共享配置目录、独立 answers、组合和独立 update 命令，以及只验证这条链路的测试与流程文档。
4. 本仓库不向其他 Copier 模板提供可组合或可单独更新的配置契约。专用模板若采用这里的设计，应 Fork 或
   复制后自行拥有源码、版本、answers、自动化、文档与验证。
5. `full/` 中的 base/leaf 工具配置只是同一个完整项目内部的组织方式，不构成跨模板扩展点。
6. 真实渲染、两版本 update、Ruff、格式检查和 BasedPyright 继续覆盖三种完整项目，不能因删除共享层而
   降低独立模板的公开使用与 Fork 能力。

## 为什么这样选

单一来源让每个生成文件、answers 协议和更新路径只有一个维护者。使用者仍可直接使用模板；Fork 维护者
也能修改完整问答、工具链和自动化，而不必保留一个只为其他仓库服务的中间层。代价是其他专用模板不再
能通过独立 answers 从本仓库持续同步少量静态文件，但这种跨仓库同步已明确不属于本项目职责。

## 没有采用的方案

- 保留但隐藏共享输出：仍需维护目录、兼容协议、测试和文档，不能真正收窄系统边界。
- 把共享层迁到独立仓库：仍然建立跨模板共享配置产品，与当前“各 Fork 独立维护”的决定不符。
- 让专用模板继承完整输出：会重新引入 `pyproject.toml`、README、源码、测试和 workflow 的双重所有权。

## 带来的影响

- 有利：Copier 入口、answers、更新与文件所有权都收敛为一条完整项目路径。
- 有利：application、CLI、library 的现有设计与验证保持独立可用。
- 代价：其他模板不能再用本仓库提供的共享层进行组合或单独 update。
- 风险：若未来重新引入跨模板复用，需要作为新的架构决定重新设计版本、所有权与迁移协议。

## 落实与确认

- 实施情况：已落实（2026-08-10）。
- 配置与源码：[`copier.yml`](../../copier.yml)、[`full/`](../../full/)。
- 测试：[`test_profiles.py`](../../tests/test_profiles.py)、[`test_updates.py`](../../tests/test_updates.py)、
  [`test_copier_contracts.py`](../../tests/test_copier_contracts.py)。
- 当前事实：[Architecture Overview](../architecture/overview.md)。

## 替代关系

- 替代：[ADR-0001](0001-template-model-and-ownership.md)。
- 仅共享层相关条款被替代，其他决定保持有效：[ADR-0003](0003-ci-and-release-workflow-structure.md)、
  [ADR-0007](0007-immutable-published-template-tags.md)、[ADR-0008](0008-profile-specific-uv-lock-policy.md)、
  [ADR-0009](0009-leaf-owned-dependency-updates.md)、
  [ADR-0010](0010-separate-template-source-repository-owner-and-author.md)、
  [ADR-0011](0011-compatible-copier-answers-evolution.md)、
  [ADR-0012](0012-leaf-owned-hook-and-action-versions.md)、
  [ADR-0013](0013-coordinate-uv-minor-upgrades.md)。

## 相关文档

- [ADR 索引](README.md)
- [架构阅读入口](../architecture/README.md)
- [版本与发布流程](../architecture/flows/version-and-release.md)
