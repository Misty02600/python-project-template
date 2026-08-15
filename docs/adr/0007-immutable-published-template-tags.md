# ADR-0007：公开模板 tag 永久保留且不可移动

## 状态

已采纳；替代 [ADR-0005](0005-template-release-tags.md)。其中共享配置消费者相关条款已由
[ADR-0014](0014-single-independent-copier-template.md) 部分替代，公开完整模板 tag 的不可变规则仍有效。

## 日期

2026-08-09

## 当时遇到了什么

Copier 在下游 answers 中记录 `_commit: vX.Y.Z`，而不是当时 tag 指向的 commit SHA。智能更新时，
Copier 会再次取得这个 tag，渲染旧模板，再把下游相对旧模板的修改应用到新模板。

如果删除旧 tag 和旧 commit，再把同名 tag 指向内容不同的新 commit，旧下游仍只知道原来的 tag 名。
Copier 会把新 commit 误当作真实旧基线，把两次模板之间的差异误认为下游主动修改，可能产生冲突、
恢复旧内容或形成不易发现的漂移。删除但不恢复 tag 则使 Copier 无法重建旧基线，更新在合并前失败。

仅当新 commit 对所有既有 answers 的渲染结果与原 commit 完全一致时，换 commit 才不会改变 Copier 的
合并输入；但这仍破坏发布来源的可复现性，也无法仅靠 tag 名证明二者确实等价。公开 tag 还可能在任何
时间被新建项目或专用模板消费，仓库没有可靠方法根据 GitHub Release 或下载记录证明零消费者。

## 最后决定

1. 正式模板版本继续只使用 stable `vX.Y.Z`，三个数字遵守 SemVer 无前导零规则；tag push 到远端时
   立即构成正式发布并进入 Copier 默认选版。
2. 任何可能已被 Copier 消费的远端 tag 都永久保留，不删除、不 force-move，也不用不同 commit 同名重建。
   公开远端 tag 默认视为可能已被消费。
3. 已发布版本内容有误时，保留原 tag 和 commit，通过更高 patch tag 发布修复。
4. tag 被意外删除时，只允许把同名 tag 恢复到原来的 commit；恢复不是重新选择发布内容的机会。
5. 只有维护者能明确确认该 tag 从未被任何项目 copy/update、也未进入专用模板时，才允许删除并重新发布。
   这主要适用于本地或尚未对外暴露的准备阶段，不能从“没有 GitHub Release”推断零消费者。
6. GitHub Release 的标题、说明或附件可以单独修订；删除或重建 Release 时必须保留 Git tag。Copier 不读取
   Release 状态，Release 变更不能修复或替代 tag 历史。
7. 误推的非正式 `v*` tag 若可能被 Copier 按 PEP 440 识别，也遵循同一消费边界：确认零消费者时删除；
   否则保留它作为历史基线，并用更高的合法 stable tag 修复默认选版。

## 为什么这样选

Copier 的三方更新依赖“同一个旧版本名始终重建同一份旧模板”。不可变 tag 让已经生成的完整项目和
已经组合 shared layer 的专用模板都能重建真实基线。更高 patch 保留错误版本的历史事实，同时给新建和
更新调用者一个可排序、可恢复的修正版。

## 没有采用的方案

- 删除错误 tag 后用相同版本号重发：只有能证明零消费者，或新旧模板对全部历史 answers 完全等价时才
  不破坏更新；公开仓库通常无法证明这两个条件。
- 只保留 GitHub Release：Copier 直接读取 Git tag，不读取 Release 状态。
- 让下游手工修改 `_commit`：官方不支持手改 answers；这会让记录的基线与实际生成内容不一致。
- 删除旧 tag 后要求所有下游 recopy：recopy 不再使用智能三方合并，可能覆盖下游定制，恢复成本更高。

## 带来的影响

- stable 版本号和 commit 形成永久一对一关系，发布前必须完成检查。
- 错误版本会留在 Git 历史中，但更高 patch 会成为 Copier 默认选择。
- 完整项目与专用模板的 shared layer 都能持续重建旧基线。
- tag 误删后的首选恢复操作是找回原 commit，而不是重建相似内容的新 commit。

## 落实与确认

- 发布说明和架构概览同步声明公开 stable tag 不可变。
- 根 release workflow 继续只接受 stable `vX.Y.Z` 并使用 `--verify-tag` 创建 GitHub Release。
- 本决定约束维护操作；仓库内 workflow 无法阻止有管理员权限的人在 GitHub 外部删除或 force-push tag。

## 相关文档

- [ADR-0005：原 stable tag 版本与发布语义](0005-template-release-tags.md)
- [Architecture Overview](../architecture/overview.md)
- [Repository README](../../README.md)
- [Copier 更新机制](https://copier.readthedocs.io/en/stable/updating/)
