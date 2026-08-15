# ADR-0010：分离模板来源、生成仓库所有者与作者身份

## 状态

部分替代

其中共享配置输出的身份说明已由 [ADR-0014](0014-single-independent-copier-template.md) 部分替代；
固定 canonical source 的机制已由
[ADR-0015](0015-derive-template-source-from-fetch-origin.md) 替代。生成仓库 owner、作者身份与 Copier 来源
相互分离的边界仍有效；下文保留当时决定和实施记录。

## 日期

2026-08-09

## 当时遇到了什么

模板来源、生成仓库的 GitHub 所有者和项目作者是三个独立身份：

- 模板来源告诉 Copier 从哪个仓库 copy，并作为 `_src_path` 写入下游 answers，供以后 update 使用；
- `repo_owner` 决定生成项目的主页、Issues、Repository URL，以及 `just new` 创建 GitHub 仓库的目标；
- Git `user.name` 与 `user.email` 是提交和包作者信息，`user.name` 可以是显示名，不是可靠的 GitHub 登录名。

如果用一个固定的 `owner` 同时派生这三项，模板维护者本人可以正常创建项目，但其他人运行 `just new`
会尝试在模板维护者账号下创建仓库。把 Git `user.name` 当作 GitHub owner 也不能解决问题，因为 Git
配置没有一个标准字段能够可靠表示当前 GitHub 用户或目标组织。

## 最后决定

1. Copier 的 canonical template source 固定为模板维护者发布的
   `https://github.com/Misty02600/python-project-template.git`。它只表示模板发布位置，不为生成项目
   提供 owner 默认值。
2. 根 `just new` 的 `repo_owner` 属于本次生成操作。未传 `--owner` 时，从当前 GitHub CLI 登录会话的
   `gh api user --jq .login` 取得个人账号；要创建到组织或其他有权限的 owner 时，调用者显式传入
   `--owner`。
3. 直接交互生成 `full` 输出时必须回答 `repo_owner`；使用 `--defaults` 的自动调用者必须显式传入
   `--data repo_owner=...`。模板不把 `Misty02600` 或任何维护者账号设为生成仓库 owner 的默认值。
4. Git `user.name` 与 `user.email` 只用于项目作者元数据。`just new` 按最终目标路径会生效的 Git 配置
   读取它们，缺失时在渲染前失败；这两个值不参与解析 GitHub owner。
5. 模板 source、生成仓库 owner 和作者信息分别传递，不能因为当前值偶然相同而合并变量或相互推导。
6. canonical source 一旦被下游 answers 记录，就成为该下游更新链的长期入口。模板仓库以后可以在
   GitHub rename 或 transfer，但必须保留旧地址可解析的重定向并禁止复用旧 owner/name；生成项目自身
   改名或转移不改变这条模板来源约束。

## 为什么这样选

- GitHub CLI 登录账号能准确表示个人仓库创建的常用默认目标，同时不会把模板维护者身份泄漏给其他用户。
- 组织归属无法从个人 Git 配置或登录账号可靠推断，显式 `--owner` 让权限目标可见并可审查。
- 直接 Copier 调用不一定创建 GitHub 仓库，因此只要求调用者提供用于渲染 URL 的 owner，不替它执行
  GitHub 身份发现。
- 固定模板 source 保留 Copier `_src_path` 的可重放性；把它与生成仓库 owner 分开后，任一方迁移都不会
  静默改变另一方。

## 没有采用的方案

- 固定 `repo_owner=Misty02600`：只适合模板维护者本人，其他用户通常没有该账号的建仓权限。
- 用 Git `user.name` 推断 owner：该值可以是任意显示名，不能可靠映射 GitHub 用户或组织。
- 始终把 `gh` 当前账号作为 owner：适合个人默认值，但无法表达组织或调用者有权限的其他 owner。
- 让模板 source 跟随 `repo_owner`：会把“模板从哪里更新”和“项目创建到哪里”重新耦合，迁移任一仓库
  都可能破坏另一条路径。

## 带来的影响

- 任何有可用 GitHub CLI 登录会话的用户都可以直接用 `just new` 创建到自己的账号；组织仓库多一个明确的
  `--owner` 参数。
- `just new` 仍需要 GitHub CLI 的有效认证和目标 owner 的建仓权限；显式 owner 不绕过权限检查。
- 直接 Copier 自动生成 `full` 输出时多一个必填数据项，但不会误生成指向模板维护者账号的项目 URL；
  `shared-config` 不使用该问题。
- 模板 source 和公开 tag 一样成为发布后需要保留的更新基础设施；旧 source 失效时，已有项目代码不会
  立即停止运行，但 Copier update 会失去来源。

## 落实与确认

- 实施情况：已落实（2026-08-09）；身份边界已经写入根 `justfile`、`copier.yml` 与 README。
- 根入口：[`justfile`](../../justfile) 使用固定 `template_source`，独立解析可覆盖的 `repo_owner` 和 Git
  作者信息。
- Copier 问答：[`copier.yml`](../../copier.yml) 的 `repo_owner` 没有维护者默认值。
- 契约测试：[`tests/test_justfile.py`](../../tests/test_justfile.py)、
  [`tests/test_repository_contracts.py`](../../tests/test_repository_contracts.py) 与
  [`tests/test_profiles.py`](../../tests/test_profiles.py) 覆盖固定 source、GitHub owner 和作者身份边界；
  `uv run pytest tests/test_justfile.py tests/test_repository_contracts.py tests/test_profiles.py` 已通过
  47 项测试，三个测试文件的 Ruff check 与 format check 也已通过。

## 相关文档

- [架构总览](../architecture/overview.md)
- [ADR-0014：只维护单一、独立的 Copier 模板来源](0014-single-independent-copier-template.md)
- [ADR-0015：从 fetch origin 推导 Copier 来源](0015-derive-template-source-from-fetch-origin.md)
- [ADR-0007：公开模板 tag 永久保留且不可移动](0007-immutable-published-template-tags.md)
- [仓库 README](../../README.md)
