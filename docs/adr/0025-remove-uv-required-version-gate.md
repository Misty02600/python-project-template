# ADR-0025：不使用 required-version 限制 uv 运行版本

## 状态

已采纳

本决定部分替代 [ADR-0013](0013-coordinate-uv-minor-upgrades.md) 中把
`[tool.uv].required-version` 作为 uv 兼容门禁的部分；workflow 精确 pin 与
uv patch/minor/major 分流策略继续有效。

## 日期

2026-08-12

## 当时遇到了什么

模板控制仓库和生成项目都设置了 `required-version` minor 上界，希望在 workflow pin 跨 minor
升级但其他耦合位置尚未同步时让 CI 失败。它确实能在 uv 执行项目命令时拒绝不匹配版本，但模板控制
仓库不会执行每个生成 profile 的 workflow，因此这个门禁不能独立证明模板中的跨文件升级完整。

同一兼容范围还需要与 workflow pin、根和 application lock、`uv_build` 范围及 Renovate 策略协调。
把运行版本范围再写入项目元数据，会增加一个必须同步的声明，并阻止维护者使用范围之外的本地 uv，
却不消除对实际 lock、构建、测试与人工迁移审查的需要。

## 最后决定

1. 根 `pyproject.toml` 与生成项目 `pyproject.toml` 不设置 `[tool.uv].required-version`。
2. GitHub workflows 继续为 setup-uv 使用精确 semver 版本，以固定实际 CI 工具环境。
3. 根与生成仓库的 Renovate 继续把 uv patch 与 minor/major 更新分开：patch 通过完整检查后可以自动
   合并，minor/major 不自动合并。
4. 处理 uv minor/major 更新时，维护者仍需在同一变更中检查 workflow pin、根/application lock、
   `uv_build` 范围（如受影响）、测试和文档，然后人工合并；不再通过通用运行版本上界表达这项清单。
5. 契约测试只确认项目元数据没有重新引入该门禁，不复制任何当前 uv 具体版本号。

## 为什么这样选

- workflow 精确 pin 已经确定 CI 实际执行哪个 uv 版本；项目元数据无需再给本地运行环境设置同一上界。
- Renovate 分流继续让 patch 维护自动化、跨兼容边界升级显式可见，保留了主要风险控制。
- lock、构建和测试验证真实产物及依赖状态，比额外的版本范围声明更接近需要保护的结果。
- 减少一个跨文件同步点，也避免模板因一个过期上界拒绝本来可以正常工作的本地 uv。

## 没有采用的方案

- 保留并持续同步 `required-version`：能提前拒绝范围外的 uv，但继续增加重复声明和本地使用限制。
- 取消 workflow 精确 pin：会让 CI 工具版本随外部环境漂移，不符合可复现的自动化边界。
- 允许 uv minor/major 自动合并：跨兼容边界时仍可能需要更新 lock、build backend 与测试，不能只靠
  常规 patch 政策处理。

## 带来的影响

- 本地 uv 不再因项目元数据中的版本范围被拒绝。
- CI 仍运行 workflow 明确指定的 uv 版本；uv patch 自动合并政策保持不变。
- minor/major 升级少了一道自动失败门禁，维护者必须依赖人工协调和实际 lock、构建及测试结果判断
  迁移是否完整。

## 落实与确认

- 根 `pyproject.toml` 与 `full/pyproject.toml.jinja` 已删除 `required-version`。
- 三种 profile 的渲染契约和根仓库契约确认不会重新引入该字段。
- README、Architecture Overview 与版本发布 Flow 已同步当前边界。

## 相关文档

- [ADR-0004：setup-uv 使用精确 semver tag](0004-pin-setup-uv-to-exact-semver.md)
- [ADR-0008：按交付模型决定是否跟踪 uv.lock](0008-profile-specific-uv-lock-policy.md)
- [ADR-0013：uv patch 自动合并，minor 与 major 协调升级](0013-coordinate-uv-minor-upgrades.md)
- [版本与发布流程](../architecture/flows/version-and-release.md)
