# ADR-0003: CI 按职责拆分，发布按交付模型分流

## Status

Implemented

其中：

- `setup-uv` 的 Action 引用策略已由
  [ADR-0004](0004-pin-setup-uv-to-exact-semver.md) 部分替代；
- 三种项目统一提交 `uv.lock` 并使用 locked CI 的决定已由
  [ADR-0008](0008-profile-specific-uv-lock-policy.md) 部分替代；
- 共享配置层的 CI/release 所有权条款已由
  [ADR-0014](0014-single-independent-copier-template.md) 部分替代；
- Action 浮动 ref、release 单 job 权限与产物传递的决定曾由
  [ADR-0020](0020-stage-least-privilege-release-jobs.md) 部分替代；Action 可读 tag 策略随后由
  [ADR-0024](0024-use-readable-action-tags-without-workflow-scanners.md) 恢复，分阶段最小权限发布链继续有效。

其他决定保持有效。

## Date

2026-07-20

## Context

Application、CLI 和 library 都需要 Ruff、BasedPyright 与 pytest，但它们的 Python
承诺和交付目标不同。Application 使用所有者选择的部署版本；CLI/library 要验证多个
消费者 Python。Application 也不应仅因为有 build system 就被默认发布到 PyPI。

Workflow 文件还决定权限和外部副作用：普通质量检查只读仓库，正式发布则可能写
GitHub Release 并申请 PyPI OIDC token。这些边界会同时影响 workflow、dependency
groups、Python 配置和 branch protection，属于跨文件长期选择。

具体实现以 `full/.github/workflows/` 下的模板源码为准。

## Decision

1. CI 和 release 由具体 leaf 拥有，不进入 `shared-config`。
2. CI 与 release 分成两个 workflow：CI 负责无外部发布副作用的质量结论；release 负责
   正式 tag 后的构建和外部发布。
3. CI 拆成 Ruff、BasedPyright、pytest 三个独立 jobs。Ruff 同时检查 lint 和 format；
   BasedPyright 默认只检查 `src`；pytest 单独运行测试。
4. Application 的检查使用所选部署 Python，但其通用 release 不执行依赖 Python 的构建，
   因此不安装解释器。CLI/library 的静态检查与 release build 使用最低支持版本 3.11，
   pytest 使用 3.11–3.14 matrix；提升最低版本是人工兼容决策。
5. 三种项目都提交 `uv.lock`，CI 拒绝声明与 lock 漂移。CI 不重复构建发行包。
6. Application release 只创建 GitHub Release；CLI/library 构建 wheel 与 sdist，并在
   tag 校验、构建和 release notes 全部完成后，通过 Trusted Publishing 发布 PyPI，再
   创建带产物的 GitHub Release。默认不执行通用安装后 smoke test，具体项目自行定义。
7. Coverage、测试报告服务、OS matrix、最低依赖测试和框架初始化由具体 leaf 决定。
8. GitHub Actions 使用 major tag，并由 Renovate 更新；uv 使用具体版本。不采用 Action
   commit SHA 固定策略。
9. Release 保持单 job，以直线步骤和本地传递产物降低维护成本；接受 CLI/library 的
   GitHub 内容写权限与 PyPI OIDC 权限处于同一 job，不用额外 runners 和 workflow
   artifacts 拆分。Release 不恢复 uv cache，减少高权限环境对旧 workflow 文件的复用。

## Alternatives Considered

- 合并成一个 quality job：安装集合更大，工具之间相互遮蔽失败，也失去独立 required
  checks。
- 把 Ruff 和 BasedPyright 合并：两者仍使用不同 dependency group 和检查边界，减少
  一个 job 壳不值得混合职责。
- 默认类型检查 tests：会把 pytest 插件、fixture 和框架类型政策强加给所有项目。
- 所有工具都运行 Python matrix：静态检查重复执行，不能提供与运行测试相当的新证据。
- CI 同时 build：tag release 仍必须重新构建实际发布产物，通用 CI 因此重复工作。
- 三类项目都发布 PyPI：Application 的真实目标可能是容器、云平台或进程部署。
- 把 workflow 放进共享层：框架步骤、Python matrix 和发布目标没有跨 leaf 的同一语义。
- Action 固定 commit SHA：引用不可移动，但不符合当前可读性偏好；已选择 major tag 与
  Renovate 审查升级。
- Release 拆成 prepare、PyPI 和 GitHub Release 三个 jobs：权限隔离更细，但要增加两个
  runner 启动、artifact 上传/下载、`needs` 编排和失败恢复路径；当前模板选择单 job。
- 默认安装并运行 wheel/sdist：能捕获部分包内容或入口错误，但通用模板无法安全假定 CLI
  无参数行为、import 副作用或系统服务环境，留给具体项目更准确。

## Consequences

CI 会启动更多 runner jobs，但失败定位和 branch protection 更直接。修改 dependency
groups、Python 范围或 workflow 命令时，必须同步检查另一侧和模板测试。

Release 的单 job 权限边界、无 cache 和无通用 smoke test 是已接受取舍。具体项目可以
增加产物测试或拆分发布 jobs，但不改变模板默认职责。

## Risks

Main CI 和 tag release 不互相等待；发布者承担 bump 前源码已通过 CI 的前置条件。
PyPI、GitHub Release 与 Git refs 不能组成一个原子事务。

## Links

- [ADR Index](README.md)
- [Version and Release Flow](../architecture/flows/version-and-release.md)
- [`ci.yml.jinja`](../../full/.github/workflows/ci.yml.jinja)
- [`release.yml.jinja`](../../full/.github/workflows/release.yml.jinja)
