# ADR-0012：生成配置中的 hook 与 Action 版本由最终项目例行维护

## 状态

已采纳

其中两段模板组合链和共享配置 seed 的条款已由
[ADR-0014](0014-single-independent-copier-template.md) 部分替代；完整模板与最终项目之间的版本所有权仍有效。

## 日期

2026-08-09

## 当时遇到了什么

模板源码包含 Prek hook 的 `rev` 和 GitHub Actions 的 `uses` ref。模板控制仓库的 Renovate 原先会扫描
这些 seed，生成项目自己的 Renovate 又会更新渲染后的 active 配置。于是同一个版本值既可能直接在下游
更新，又可能随后通过模板 tag 和 Copier 再次进入下游，形成重复 PR、三方合并冲突和不清晰的维护责任。

文件结构仍应由模板拥有，但“模板提供初始可用值”和“最终项目持续追踪具体版本”必须分开。

## 最后决定

1. 模板源码中的 hook `rev` 和 Action `uses` ref 是新项目 seed。模板控制仓库不再用 Renovate 对
   `full/`、`shared-config/` 中这些字段做例行版本更新。
2. 配置渲染为最终项目根目录的 active workflow 或 `.pre-commit-config.yaml` 后，由该最终项目自己的
   Renovate 持续维护具体版本。生成的 Renovate 配置继续启用 GitHub Actions 与 pre-commit manager。
3. 模板继续拥有 workflow/hook 的结构、permissions、steps、inputs、hook args 和启停策略。只有在兼容性、
   安全政策或新项目初始可用性确实要求时，模板维护者才人工调整 seed，并通过四种输出验证。
4. 根仓库自身真正执行的 `.github/workflows/` 仍由根 Renovate 默认 GitHub Actions manager 维护；不能为了
   扫描模板 seed 而给 manager 增加 Jinja 路径。根仓库没有 active Prek 配置时，不启用 pre-commit manager。
5. 两段组合链中的专用模板也必须区分 source seed 与 active 配置：例如 `template/` 内从
   `shared-config` 取得的 hook 仍是模板源码，不应被中间层 Renovate 当作最终项目配置例行更新；只有最终
   渲染仓库接管具体版本。
6. `astral-sh/setup-uv@...` 的 Action ref 遵循本决定；setup-uv `with.version` 中安装的 uv 工具版本属于
   明确的兼容性字段，按 ADR-0013 的协调升级策略管理。

## 为什么这样选

- 一个最终项目中的具体版本值只有一个例行维护者，Renovate PR 和 CI 结果都在实际消费者仓库审查。
- 模板仍能保证新项目的初始配置可用，也继续控制涉及安全与行为的 workflow 结构。
- 根仓库实际执行的 workflow 不受影响，仍会得到正常 Action 更新。

## 没有采用的方案

- 接受模板和下游双轨更新：可保持 seed 总是最新，但会继续制造重复 PR 和 Copier 合并噪声。
- 由模板独占所有具体版本：最终项目必须等待模板发布和 Copier 更新，安全更新传播更慢。
- 完全不再维护 seed：新项目可能从一开始就使用失效的 ref；兼容性和初始可用性仍需模板负责。

## 带来的影响

- 模板控制仓库的 dependency dashboard 不再例行提示 seed hook/Action ref；模板维护者只在结构或兼容审查
  时人工更新它们。
- 每个最终项目必须实际启用 Renovate；仓库中的配置文件不会自动安装 Renovate App。
- 专用模板需要把 `template/` 等源码目录排除在其例行 hook/Action 更新范围之外，避免在传播链中重新形成
  第二个持续写入者。

## 落实与确认

- 实施情况：已落实（2026-08-09）。
- 配置：根 Renovate 停止扫描 Jinja workflows 与模板 seed hook；生成仓库 manager 保持启用。
- 测试：仓库契约测试分别验证 root active 配置、Jinja uv 例外和 leaf active 配置的 updater scope。

## 相关文档

- [ADR-0003：CI 与 release workflow 结构](0003-ci-and-release-workflow-structure.md)
- [ADR-0004：setup-uv 使用精确 semver tag](0004-pin-setup-uv-to-exact-semver.md)
- [ADR-0009：下游仓库持续维护 Python 依赖](0009-leaf-owned-dependency-updates.md)
- [架构总览](../architecture/overview.md)
