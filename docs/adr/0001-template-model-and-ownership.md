# ADR-0001: 采用三种完整项目与一个内部共享输出

## Status

已替代

整体模板模型由 [ADR-0014](0014-single-independent-copier-template.md) 替代；其中有关 CLI/library 与
application 共用提交 lock 政策的部分此前已由 [ADR-0008](0008-profile-specific-uv-lock-policy.md) 部分替代。

## Date

2026-07-19

## Context

个人 Python 模板需要覆盖部署型应用、可安装 CLI 和第三方库，同时让 NoneBot 等
专用模板跟随稳定配置。普通非包应用几乎不会使用；`tooling-only` 也不是独立产品
类型。把 CLI 和 Web/worker/bot 都放入 `packaged-app` 再通过入口选项区分，会让
锁文件、Python 兼容性和 PyPI 发布策略依赖第二个维度，掩盖两者不同的交付方式。

另一方面，直接让专用模板继承完整项目会把 `pyproject.toml`、pytest、README、源码
和发布语义一起带入，造成双重所有权。

CI workflow 也不是单纯的通用命令清单：部署应用使用单一 Python，CLI 与库需要兼容
矩阵，NoneBot 等框架还会增加专用初始化和测试步骤。把 workflow 放入共享层会让一个
静态文件承担相互不同的 leaf 政策。

Copier 可以根据旧模板、新模板和当前输出做更新合并，但路径重命名、二次 Jinja 和
两个模板修改同一文件会让合并失去稳定语义。

## Decision

1. 新控制仓库命名为 `python-project-template`。
2. 对最终项目公开 `application`、`cli` 与 `library`；分类依据是交付方式，不再增加
   `app_entrypoint` 维度。
3. `application` 使用可安装的 `src` 包布局但不预设入口，服务 Web、worker、bot 等
   由项目所有者部署的应用；其 `python_version` 同时约束 `.python-version`、项目
   元数据和类型检查。`cli` 通过 `[project.scripts]` 提供命令；`library` 通过
   import API 和 `py.typed` 服务其他 Python 项目，二者不生成项目级 Python pin。
4. 增加内部 `shared-config` 输出，专门供专用模板在其生成目录中组合和更新。
5. 通用层只拥有静态、同路径、同语义文件；完整 leaf 与通用输出中的这些文件必须
   逐字节一致并由测试约束。
6. `pyproject.toml`、pytest、README、源码、测试、CI 和 release workflow 由具体
   模板拥有；共享层不提供 workflow。
7. Ruff 与 BasedPyright 使用通用 base + leaf extends；专用模板不继承通用
   `pyproject.toml`。
8. 每个模板来源使用独立 answers 文件；专用模板渲染最终项目时排除通用层 answers。
9. 不使用 Copier tasks 或 migration，保持 Hosted Renovate 能以安全模式更新。

## Alternatives Considered

- 模仿 uv 同时保留非包 app：适合单文件脚本，但不符合当前项目长期需要安装、测试和
  发布的使用习惯。
- 保留 `packaged-app` 并用 `app_entrypoint=cli|none` 区分：选择较少，但会把部署型
  应用与分发型 CLI 的 lock、兼容性和发布规则绑定在复合条件上。
- 暴露 tooling-only：能直接生成配置目录，但它没有清晰的运行或发布语义；共享配置
  应作为模板组合能力存在。
- NoneBot 直接继承完整项目：能复用更多文件，但 `pyproject.toml`、pytest
  和业务骨架会产生冲突。
- 私有 reusable workflow：能集中 CI 实现，但公开生成仓库不能依赖无访问权限的
  私有 workflow；复制静态 workflow 更可靠。
- 共享通用 quality workflow：物理文件较少，但 Python 选择、测试矩阵和框架步骤并不
  具有跨 leaf 的同一语义，最终会积累条件分支或重复测试。
- 自建同步脚本：能控制覆盖规则，但重复实现 Copier 的版本记录和三方合并。

## Consequences

- 完整模板用三个互斥类型直接表达部署应用、命令行发行包和 import 库。
- `application` 明确选择单一部署 Python 次版本；`cli` 与 `library` 继续表达多版本
  消费者兼容范围。
- `cli` 与 `library` 共享可分发包的 lock、兼容性与 PyPI 发布策略，同时保留不同的
  对外接口。
- NoneBot 可以跟随通用工具配置，同时完全拥有框架语义文件和 CI workflow。
- `full/` 与 `shared-config/` 存在少量物理重复，由逐字节测试防止漂移。
- 共享层新增文件前必须证明它在所有 leaf 中语义相同并能通过两版本更新测试。

## Links

- [ADR Index](README.md)
- [Architecture Overview](../architecture/overview.md)
- [Version and Release Flow](../architecture/flows/version-and-release.md)
- [Copier 配置](../../copier.yml)
- [完整项目渲染契约](../../tests/test_profiles.py)
- [Copier 跨版本更新契约](../../tests/test_updates.py)
- [ADR-0014：只维护单一、独立的 Copier 模板来源](0014-single-independent-copier-template.md)
