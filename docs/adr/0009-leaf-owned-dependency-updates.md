# ADR-0009：模板只提供初始依赖范围，下游仓库持续维护版本

## 状态

已采纳

其中共享配置层的 Renovate 条款已由 [ADR-0014](0014-single-independent-copier-template.md) 部分替代；
完整生成项目的依赖版本所有权仍有效。

## 日期

2026-08-09

## 当时遇到了什么

`full/pyproject.toml.jinja` 必须包含一套能够生成可用项目的初始依赖范围。模板控制仓库原先还用
Renovate custom regex 持续提高这些范围；生成项目又通过自己的 PEP 621 manager 更新同一组声明，
application 还会同时刷新自己的 `uv.lock`。

这样同一依赖版本存在两条维护路径：下游 Renovate 直接更新生成项目，而模板 Renovate 的变化会在
发布 tag 后再次通过 Copier 进入下游。两条路径可能产生重复变更、三方合并冲突，并让普通模板更新
承担本应属于每个项目的依赖升级。

## 最后决定

1. 模板只在 `full/pyproject.toml.jinja` 中提供新项目所需的初始依赖结构和兼容范围；模板控制仓库的
   Renovate 不提取或自动提高这些 Jinja 依赖范围。
2. 项目生成后，第三方依赖版本和声明范围由该下游仓库自己的 PEP 621 Renovate manager 持续维护。
   Application 的同一依赖 PR 同时维护已有 `uv.lock`；CLI/library 继续按声明范围 fresh resolve。
3. 模板只有在生成配置确实需要新的兼容策略时才人工修改依赖声明，例如添加或移除工具、调整依赖组、
   采用不兼容的新配置格式，或修复已经不能产生可用项目的范围。这类模板政策变化仍由 Copier 传播，
   application 接受后必须刷新 lock。
4. 模板控制仓库的 Renovate 继续维护根项目自己的依赖，以及 Jinja workflow 中明确标注的 uv 版本；
   生成项目和 shared-config 中的 Renovate 配置保持不变。

## 为什么这样选

- 每个实际依赖图只有一个持续维护者，依赖 PR、CI 结果和 application lock 都在同一个下游仓库审查。
- 新项目即使使用较早的下界，首次解析仍会选择范围内的当前兼容版本；超出既有范围的新版本由新仓库的
  Renovate 提出。
- 模板更新回到结构和政策同步，不再成为依赖版本更新的第二条隐式通道。

## 没有采用的方案

- 同时维护模板基线和下游依赖：可以让新模板主动跟随最新版本，但会保留重复所有权和 Copier 合并风险。
- 让 Copier 为每个依赖版本保存隐藏答案：能够冻结旧项目的值，但会把工具版本变成长期 answers API，
  增加历史映射和迁移负担。
- 冻结所有模板依赖声明且永不修改：所有权最简单，但无法表达模板配置真正需要的兼容性变化。

## 带来的影响

- 有利：普通依赖升级只由下游 Renovate 发起，模板 release 不再批量携带例行版本下界变化。
- 代价：模板控制仓库的 dependency dashboard 不再报告 Jinja 中的依赖范围；模板不会集中试跑被当前
  上界排除的新 major。
- 代价：每个新仓库必须实际启用 Renovate；仓库内生成配置本身不会安装或启动 Renovate App。
- 约束：人工修改模板依赖范围时，必须能说明对应的模板兼容或初始可用性理由，不能只因为上游发布了
  新版本。

## 落实与确认

- 实施情况：已落实（2026-08-09）
- 配置：根 Renovate 不再扫描 `full/pyproject.toml.jinja`；生成仓库的 PEP 621 配置保持启用。
- 测试：仓库契约测试同时约束根模板不拥有 Jinja 依赖版本、下游仍拥有 PEP 621 更新策略。

## 相关文档

- [ADR-0008：按交付模型决定是否跟踪 uv.lock](0008-profile-specific-uv-lock-policy.md)
- [架构总览](../architecture/overview.md)
- [版本与发布流程](../architecture/flows/version-and-release.md)
