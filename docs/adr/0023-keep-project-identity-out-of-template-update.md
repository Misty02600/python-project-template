# ADR-0023：项目 profile 与身份不通过模板更新修改

## 状态

已采纳

## 日期

2026-08-12

## 当时遇到了什么

`project_kind`、`repo_owner`、`repo_name` 和 `module_name` 不只是普通模板参数。它们分别决定文件集合、lock
政策、发布目标、项目 URL、distribution name、源码目录和 import 路径。Copier update 的三方合并只负责
同步模板文件，不会完整迁移旧文件、Git 跟踪状态、仓库地址或消费方代码。把这些答案作为普通
`--data key=value` 示例，会暗示模板更新能够完成实际上并不存在的项目迁移。

## 最后决定

1. `just update-template` 继续使用 `--skip-answered`，保留已保存的 profile 与身份答案。
2. 模板更新不支持修改 `project_kind`、`repo_owner`、`repo_name` 或 `module_name`。需要改变它们时，维护者
   必须按目标项目实际情况执行独立迁移，不能把 Copier 合并结果当成完整迁移。
3. Application 仍可显式传入 `--data python_version=...` 调整部署 Python 次版本；这不改变项目 profile
   或身份。
4. README 只展示当前受支持的 `python_version` update override，不提供通用 `--data key=value` 示例。

## 带来的影响

- 普通模板更新的边界与 Copier 实际能保证的行为一致。
- 模板不尝试为名称、仓库所有权或交付模型迁移提供通用自动化；这些变化的具体步骤由目标项目决定。
- 新增其他可修改答案时，必须明确它不改变 profile、身份或文件所有权，再加入 update 文档。

## 落实与确认

- 文档：根 README 与生成项目 README 明确受支持和不支持的 update override。
- 测试：契约测试固定 README 的边界，两版本 update 回放继续证明默认更新保持三种 profile 与身份。

## 替代关系

- 部分替代：[ADR-0011](0011-compatible-copier-answers-evolution.md)

## 相关文档

- [Architecture Overview](../architecture/overview.md)
- [版本与发布 Flow](../architecture/flows/version-and-release.md)
