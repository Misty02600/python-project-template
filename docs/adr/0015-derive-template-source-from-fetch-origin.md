# ADR-0015：从 fetch origin 推导 Copier 来源

## 状态

部分替代；fetch origin 来源推导、URL 规范化和身份分离约束继续有效，严格 tag 预检与显式选版由
[ADR-0016](0016-use-copier-default-version-selection.md) 替代。本 ADR 替代
[ADR-0010](0010-separate-template-source-repository-owner-and-author.md) 中固定 canonical template source 的机制。

## 日期

2026-08-10

## 当时遇到了什么

根 `just new` 需要把一个可长期重放的远端模板来源交给 Copier，并让该来源进入生成项目的
`.copier-answers.yml`。固定为原维护者仓库会让 Fork 继续生成指向上游的 answers；要求 Fork 修改常量则让
代码 checkout 与来源配置产生第二份容易漂移的状态。直接从本地目录渲染又会把未 push、未发布的内容带入
结果，无法保证下游以后能从远端重放同一来源。

## 最后决定

1. 根 `justfile` 不保存硬编码 `template_source`，也不提供 source 参数或 fallback。`just new` 只从该
   justfile 所在 Git 仓库的 fetch `origin` 推导 Copier 来源。
2. 在创建目标目录前依次确认：Git 可用；justfile 目录就是 Git 仓库根目录；存在 fetch `origin`；origin 是
   受支持的持久 `github.com` HTTPS 或 SSH URL；规范化后的远端可访问；远端至少有一个严格
   `vX.Y.Z` 格式的稳定 tag。远端探测禁用 Git 终端认证提示；任一条件失败都给出明确错误并停止。
3. 支持公开 GitHub HTTPS URL、`git@github.com:owner/repository.git` 和
   `ssh://git@github.com/owner/repository.git`，并统一规范化为
   `https://github.com/owner/repository.git`。这是本项目对公开 GitHub Copier 来源的可移植性政策；
   Renovate 支持 SSH 风格来源，因此规范化不是 Renovate 的硬要求。
4. Copier 只从规范化远端及其稳定 tag 选择版本。未 push 的本地修改不会进入生成结果；Fork 维护者必须先
   push 修改并发布高于该 Fork 已有稳定 tag 的新 tag，才能让新生成项目使用这些修改。
5. 推导出的来源只表示 Copier copy/update 链路，不参与生成仓库 `repo_owner` 或作者身份的解析；这些身份
   也不能反过来改变模板来源。
6. 来源发现不会扩展模板产品边界：仓库仍只有 `full/` 中 application、CLI、library 三种完整 profile，
   不提供共享配置输出或跨模板组合契约。

## 为什么这样选

Git fetch origin 是 Fork 已经用于获取和发布模板历史的持久远端入口。以它作为唯一来源，可以让原仓库和
Fork 使用同一套 `just new`，同时避免额外参数、硬编码常量和静默 fallback。先验证远端稳定 tag，则能在
任何本地生成副作用之前证明 Copier 将记录的来源可访问、可选版且能供下游继续 update。

## 没有采用的方案

- 保留固定上游常量：Fork 容易继续生成指向原维护者仓库的 answers。
- 增加 source 命令参数：同一个 checkout 可产生不同来源，调用者也更容易绕过 Fork 的发布边界。
- 在 origin 无效时回退到上游或本地目录：会隐藏配置错误，或把无法从远端重放的本地修改带入结果。
- 原样保留 SSH URL：Copier 与 Renovate 可以处理 SSH，但公开项目会依赖调用者的 SSH 凭据与主机配置；
  本项目选择公开 HTTPS 作为更可移植的记录形式。

## 带来的影响

- 原仓库与 Fork 不需要修改 justfile 常量；其 fetch origin 和远端 tag 共同决定新项目的更新来源。
- 当前 checkout 若不在模板 Git 仓库根目录、没有 origin、远端不可访问或尚未发布稳定 tag，`just new`
  会在创建目标目录前停止。
- Fork 的本地修改必须先发布为更高稳定 tag，不再能通过根入口直接渲染未发布工作树。
- 已有生成项目继续使用其 answers 中已经记录的来源；本决定只改变以后通过根入口创建项目时的发现方式。

## 落实与确认

- 根入口：[`justfile`](../../justfile)。
- 使用与 Fork 说明：[`README.md`](../../README.md)。
- 当前事实：[Architecture Overview](../architecture/overview.md)。
- 契约测试：[`tests/test_justfile.py`](../../tests/test_justfile.py) 覆盖三种 URL 规范化、预检失败不创建目标
  目录，以及来源与生成身份保持分离。

## 相关文档

- [ADR-0010：分离模板来源、生成仓库所有者与作者身份](0010-separate-template-source-repository-owner-and-author.md)
- [ADR-0014：只维护单一、独立的 Copier 模板来源](0014-single-independent-copier-template.md)
- [ADR-0007：公开模板 tag 永久保留且不可移动](0007-immutable-published-template-tags.md)
- [ADR 索引](README.md)
- [ADR-0016：使用 Copier 默认模板版本选择](0016-use-copier-default-version-selection.md)
