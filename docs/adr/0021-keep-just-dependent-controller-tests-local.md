# ADR-0021：Just 相关控制层测试保留为本地集成测试

## 状态

已采纳

## 日期

2026-08-11

## 当时遇到了什么

模板控制仓库 CI 只安装 uv 和 Python 维护依赖，不安装 Just。根 pytest 原有一个测试直接执行
`just --dry-run update-hooks`，但它只重复验证同文件中已经由静态断言保护的 prek 命令文本，导致整个
测试套件在没有 Just 的环境中以 `FileNotFoundError` 失败。

另一些测试会实际执行 `just new`，用于验证 Just 参数约束、PowerShell 参数导出和 Git、Copier、GitHub
CLI 编排。这些行为无法由静态文本断言等价替代，但为了它们给控制仓库 CI 增加一套非 Python 工具依赖，
会扩大远端环境和维护面。

## 最后决定

1. 模板控制仓库 CI 不安装或调用 Just。
2. 只为重复确认静态 recipe 文本而执行 Just 的测试删除；命令文本继续由直接读取 Justfile 的契约测试保护。
3. 真正验证 Just 解析、参数传递或 recipe 编排的测试保留为 `integration`，在 Just 或所需 PowerShell
   不可用时明确跳过。
4. `just test` 仍调用完整 pytest；在工具齐全的本地环境中运行全部测试，在 CI 中由 pytest 只跳过缺失工具
   所对应的测试。`just test-fast` 继续作为显式跳过所有 integration 测试的本地快速入口。
5. 如果以后必须在不安装 Just 的 CI 中覆盖创建入口，应把 PowerShell 创建逻辑抽取成可直接执行和测试的
   独立脚本，不能用静态断言声称已经获得端到端覆盖。

## 为什么这样选

- 重复的 dry-run 测试没有提供与静态文本断言不同的项目行为保证。
- 实际创建 recipe 的参数和编排仍需要真实 Just 解析，不能由字符串测试替代。
- 控制仓库 CI 的 Python、Copier、生成项目和 workflow 验证不应因 runner 未预装 Just 而失败。

## 带来的影响

- 控制仓库 CI 不增加 Just 的安装和版本维护，也不会因缺少 Just 直接失败。
- CI 继续保护静态契约、渲染、更新、构建与三种生成 profile，但不证明 Just CLI 能实际执行 recipe。
- 维护者在装有 Just 和所需 PowerShell 的环境运行 `just test`，才能获得创建入口的完整本地集成覆盖。
- 测试输出中的 skip 是有意的工具边界，不表示这些用例已由其他测试等价覆盖。

## 落实与确认

- 实施情况：已落实。
- 代码：根 `tests/test_justfile.py` 删除重复 dry-run 测试，并为真实 Just 集成测试补充工具条件。
- CI：根 `.github/workflows/ci.yml` 继续不安装 Just，仍运行完整 pytest 命令。
- 本地：有 Just 和 PowerShell 时运行全部集成测试；移除 Just 后完整 pytest 只跳过相关测试。

## 相关文档

- [Architecture Overview](../architecture/overview.md)
- [ADR-0003：CI 与发布工作流结构](0003-ci-and-release-workflow-structure.md)
- [ADR-0015：从 fetch origin 推导模板来源](0015-derive-template-source-from-fetch-origin.md)
