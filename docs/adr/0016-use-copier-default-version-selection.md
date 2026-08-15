# ADR-0016：使用 Copier 默认模板版本选择

## 状态

已采纳；替代 [ADR-0015](0015-derive-template-source-from-fetch-origin.md) 中严格 tag 预检和显式
`--vcs-ref` 选版部分。ADR-0015 的 fetch origin 来源推导、URL 规范化和失败不回退决定继续有效。

## 日期

2026-08-10

## 当时遇到了什么

根 `just new` 和生成项目的 `just update-template` 曾分别实现远端 tag 枚举、严格 `vX.Y.Z` 过滤和数值排序。
Hosted Renovate 则使用自己的 Copier manager。这形成了多套选版行为，也把 Fork 的版本格式固定进了模板
脚本。模板维护者已经通过 `just bump` 生成约定版本，因此消费入口不需要重复执行相同政策。

## 最后决定

1. 根 `just new` 继续预检仓库根目录、fetch origin、受支持 URL 和规范化 HTTPS 远端可访问性，但不枚举
   或筛选 tag，也不传 `--vcs-ref`。
2. 生成项目的 `just update-template` 保留干净工作树检查，然后直接运行官方 `copier update
   --skip-answered`，由 Copier 按默认规则选择版本。
3. 生成项目的 Renovate 配置不增加 Copier `allowedVersions`，Hosted Renovate 使用 Copier manager 默认
   版本规则。
4. 模板维护者继续通过 `just bump` 发布 stable `vX.Y.Z`，并遵守公开 tag 不可移动的约束。

## 带来的影响

- copy、手动 update 和 Hosted Renovate 不再由仓库内自定义选择器施加额外版本格式限制。
- Fork 可以采用 Copier 支持的其他版本格式；如果仍使用本模板的 `bump`，会自然得到约定的 `vX.Y.Z`。
- 发布者若公开意外 tag，消费入口不会另行拦截；需要通过更高正式版本修复，而不是移动已公开 tag。
- 特殊调用者仍可直接向 Copier 传 `--vcs-ref` 固定 tag、branch 或 commit，但这不是正式 recipe 的默认行为。

## 落实与确认

- 根入口：[`justfile`](../../justfile)。
- 生成项目更新入口：[`full/justfile`](../../full/justfile)。
- 当前事实：[Architecture Overview](../architecture/overview.md)。
- 发布约束：[ADR-0007](0007-immutable-published-template-tags.md)。

## 相关文档

- [ADR-0015：从 fetch origin 推导 Copier 来源](0015-derive-template-source-from-fetch-origin.md)
- [版本与发布](../architecture/flows/version-and-release.md)
- [ADR 索引](README.md)
