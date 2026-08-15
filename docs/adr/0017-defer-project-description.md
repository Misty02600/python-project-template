# ADR-0017：创建时不采集项目简介

## 状态

已采纳

## 日期

2026-08-10

## 当时遇到了什么

根 `just new` 和 Copier 原本要求项目简介，并将同一个值用于 PEP 621 包元数据、CLI 帮助、生成 README
和 GitHub 仓库描述。创建骨架时通常还没有足够信息写出稳定文案，这些展示位置的受众也不完全相同；强制
复用一个值容易产生笼统说明或长期保留的占位内容。

本仓库尚无首个提交或公开模板版本，`project_description` 还没有成为下游 answers 的兼容契约。因此可以
在公开基线形成前删除该问题，不需要为既有项目设计迁移。

## 最后决定

1. 根 `just new` 不接收项目简介，也不向 `gh repo create` 传递 `--description`。
2. `copier.yml` 不询问或保存 `project_description`。
3. 生成项目不预置 PEP 621 `project.description`，README 只保留项目名和模板维护说明。
4. CLI 骨架不预置 `ArgumentParser.description`；其功能说明由维护者在实现真实命令后补充。
5. 项目维护者在明确用途后，分别维护包摘要、README 简介、CLI 帮助和 GitHub 仓库描述。

## 为什么这样选

- 项目简介不参与仓库、包、模块或模板来源身份，也不影响渲染结构。
- 省略未确定的元数据比生成泛化占位文本更准确。
- 不同展示位置可以在实际功能形成后采用各自合适的措辞。
- 创建命令和 Copier 问答更短，自动调用者也少传一个仅用于文案的数据项。

## 没有采用的方案

- 保持必填并校验非空：能让初始元数据看起来完整，但把文案决策过早放进创建流程。
- 提供默认占位文本：交互最少，但容易把模板示例误当作正式项目说明发布。
- 保留一个答案并填充所有位置：避免重复输入，但继续把不同受众的描述绑定成同一字段。

## 带来的影响

- `just new` 的第二个位置参数恢复为可见性，后续项目类型和 Python 版本参数依次前移。
- `.copier-answers.yml` 不再保存 `project_description`，后续 Copier update 也不管理项目简介。
- 新生成项目在维护者补充前没有包摘要或 CLI 描述；GitHub 仓库 About 同样保持为空。
- 首个公开版本之后，剩余 Copier answers 仍受 ADR-0011 的兼容演进规则保护。

## 落实与确认

- 实施情况：已落实（2026-08-10）。
- 代码：根 `justfile`、`copier.yml`、`full/pyproject.toml.jinja`、`full/README.md.jinja` 和 CLI 骨架。
- 测试：创建 recipe、Copier schema、三种 profile 渲染与两版本 update 契约均不再传递或期待
  `project_description`。

## 相关文档

- [Architecture Overview](../architecture/overview.md)
- [ADR-0011：Copier answers 允许演进，但普通更新必须保留历史身份](0011-compatible-copier-answers-evolution.md)
