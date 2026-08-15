# ADR-0011：Copier answers 允许演进，但普通更新必须保留历史身份

## 状态

已采纳

其中双输出、两份 answers 与 `output_mode` 的稳定协议已由
[ADR-0014](0014-single-independent-copier-template.md) 部分替代；通过普通 update 显式修改 profile 与身份
答案的条款已由 [ADR-0023](0023-keep-project-identity-out-of-template-update.md) 部分替代，其他 answers
演进规则仍有效。

## 日期

2026-08-09

## 当时遇到了什么

Copier 把问题答案以及 `_src_path`、`_commit` 保存到 answers 文件，后续 update 会用这些状态重建旧模板、
选择新模板并进行三方合并。其中 `output_mode`、`project_kind`、仓库和模块身份等答案会改变输出根、文件
集合或外部身份。如果普通更新重新询问这些问题，维护者一次误选就可能把 application 切成 CLI，或把
`full` 输出切成 `shared-config`；如果模板直接重命名问题键、删除 choice 或收紧 validator，历史答案还可能
失效并回退到新默认值。

这不意味着 answers 永远不能改变，而是它们已经成为下游更新协议，破坏性变化不能伪装成普通模板 diff。

## 最后决定

1. 默认更新入口使用 `--skip-answered`，已有答案不会在普通维护操作中重新询问。需要改变受支持字段时，
   维护者必须显式使用 `--data key=value`，使身份变化出现在命令和审查中。
2. 以下内容是首个公开版本后的稳定更新协议：两个 answers 文件路径、`output_mode` 的持久值
   `full`/`shared-config`、`project_kind` 的持久值 `application`/`cli`/`library`、它们与
   `_subdirectory` 的映射，以及 `_src_path`、`_commit` 等 Copier 更新元数据的保留。
3. 稳定不等于冻结。可以新增带向后兼容默认值的问题、增加 choice、调整帮助文字，或改变只影响新项目的
   默认值；前提是历史 answers 仍能在原 profile 中完成 update。
4. 重命名或删除问题键/既有 choice、让历史值不再通过校验、改变 answers 路径或输出根、回收持久身份
   答案，必须作为协调迁移处理：保留兼容入口或提供逐仓库迁移，使用真实旧 tag 与旧 answers 回放，并写明
   外部影响。无法可靠保持智能 update 时，发布新的模板来源或生命周期，而不是静默复用现有来源。
5. SemVer major 只表达版本级别，不会自动迁移下游 answers。当前仍禁止 Copier tasks/migrations；若未来
   需要运行不受信任模板代码，必须另做安全决策。
6. 契约测试固定协议键、持久 choice、输出目录、answers 路径以及渲染后更新元数据；不把帮助文字、展示
   顺序等非协议细节错误冻结。

## 为什么这样选

- 普通 update 只同步模板内容，不再意外改变项目类型、输出 lineage 或包身份。
- 显式 `--data` 仍允许维护者有意识地升级 Python 版本、描述等受支持答案，不需要把模板永久冻结。
- 对真正破坏性的 schema 变化要求历史回放，使代价在发布模板 tag 前暴露，而不是分散到所有下游。

## 没有采用的方案

- 永久禁止改变任何问题：最安全但会阻止兼容演进，也会把帮助文字和默认值等非协议细节一起冻结。
- 保持交互式普通 update：实现最少，但一次误答即可切换整个 profile，没有相应收益。
- 只依靠 major tag 表示破坏：Copier 仍会读取同一 answers，版本号本身不能转换旧键和值。
- 立即启用 migrations/tasks：可以编写自动转换，但会扩大模板代码执行面，不符合当前安全模式。

## 带来的影响

- 日常更新无需重新回答已经保存的问题；有意改变答案时，命令会更明确。
- 模板问题可以继续演进，但破坏性变化需要迁移设计、历史 fixture 和发布说明，不能作为普通小改动发布。
- 新增问题必须提供旧项目可以采用的兼容默认值；否则非交互式 Renovate/Copier 更新会停止。

## 落实与确认

- 实施情况：已落实（2026-08-09）。
- 入口：`full` 与 `shared-config` 的默认更新命令增加 `--skip-answered`。
- 测试：answers 协议测试固定关键键、choice 与路径；两版本 update 回放证明三个 profile 保持不变，
  application 的显式 `--data python_version=...` 仍会生效。

## 相关文档

- [ADR-0001：模板模型与文件所有权](0001-template-model-and-ownership.md)
- [ADR-0014：只维护单一、独立的 Copier 模板来源](0014-single-independent-copier-template.md)
- [ADR-0017：创建时不采集项目简介](0017-defer-project-description.md)
