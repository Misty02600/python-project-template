# ADR-0024：使用可读 Action tag，不运行专用 workflow 扫描器

## 状态

已采纳

## 日期

2026-08-12

## 当时遇到了什么

根 CI 为 actionlint 与 zizmor 额外渲染三种 profile，生成 manifest，再维护容器、Python 工具、专属配置、
Renovate manager 和对应测试。这条校验链的维护成本已经超过当前少量、稳定 workflow 的收益。完整 SHA
策略还与此前选择的可读版本 tag 不一致。

## 最后决定

1. 删除 actionlint、zizmor、manifest 消费链和专属配置；根 CI 继续通过 pytest 真实渲染并验证三种项目。
2. 常规 GitHub Actions 使用上游可读 major tag。`setup-uv` 因上游不发布浮动 major ref，使用精确 semver
   tag；当前引用策略恢复 ADR-0003 与 ADR-0004 的边界。
3. 根与生成项目 Renovate 不启用 `pinDigests`。最终项目仍由自身 GitHub Actions manager 维护 active
   Action tag，模板 seed 的版本所有权继续遵守 ADR-0012。
4. 测试只约束 Action 引用形式、workflow YAML、job 结构、权限与命令语义，不复制当前 Action、uv 或
   Twine 版本值。

## 带来的影响

- CI 不再提供 actionlint 的 GitHub Actions schema/表达式诊断或 zizmor 的额外安全审计；workflow 错误
  仍可能在真实 GitHub Actions 运行时才暴露。
- 版本 tag 可能由上游移动。项目接受这项风险以换取更简单、可读的配置；安全边界仍由最小权限 jobs、
  只读 checkout 和 artifact 分阶段传递承担。
- 根 CI 不再需要 Docker workflow 扫描、扫描器版本更新或渲染 manifest。

## 落实与确认

- workflow：根与模板源码恢复可读版本 tag，删除扫描步骤。
- 配置：删除 `.github/zizmor.yml`、扫描器 Renovate manager 与 digest pin。
- 测试：真实渲染后解析 workflow YAML，验证引用形式、权限和发布结构。

## 替代关系

- 部分替代：[ADR-0020](0020-stage-least-privilege-release-jobs.md)
- 恢复：[ADR-0003](0003-ci-and-release-workflow-structure.md)、[ADR-0004](0004-pin-setup-uv-to-exact-semver.md)

## 相关文档

- [Architecture Overview](../architecture/overview.md)
- [版本与发布 Flow](../architecture/flows/version-and-release.md)
- [ADR-0012：最终项目维护 active Action 版本](0012-leaf-owned-hook-and-action-versions.md)
