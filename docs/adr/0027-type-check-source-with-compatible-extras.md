# ADR-0027：默认类型检查发行源码与全部兼容 extras

## 状态

已采纳

## 日期

2026-08-17

## 当时遇到了什么

ADR-0003 已决定 BasedPyright 默认只检查 `src`，pytest 独立验证 tests。类型检查 job 只安装 `type`
dependency group 时，项目一旦在发行源码中导入 optional dependency，BasedPyright 仍会把未安装的 extra
报告为 missing import。模板无法预先知道每个叶子项目将采用哪些 extra 名称。

uv 可以通过 `--all-extras` 安装所有 optional dependencies；若项目声明互斥 extras，这些 extras 不能在
同一环境中安装，必须由项目定义有效组合。

## 最后决定

1. 保持 ADR-0003 的范围：BasedPyright 默认只检查发行源码 `src`，不默认检查 tests。
2. 生成项目的 BasedPyright job 使用 `uv sync --no-dev --group type --all-extras`；application 继续附加
   `--locked`。
3. release validate、本地完整同步和模板更新收尾也安装全部 extras，使日常、更新与发布检查环境一致。
4. `lint`、`test` 和 `type` 保持独立 dependency groups；optional dependency 继续由
   `project.optional-dependencies` 对外发布。
5. 叶子项目若声明互斥 extras，必须把 `--all-extras` 改成兼容的显式 `--extra` 组合，或按 extra 拆分
   类型检查范围与 jobs。模板不猜测互斥组合。

## 为什么这样选

- 普通项目新增可共同安装的 extra 后，无需同步修改类型检查与 release workflow。
- 只检查发行源码不会把 pytest fixture、mock 或框架插件的类型政策强加给所有项目。
- 保留独立工具组能继续让 CI jobs 只安装自身工具，运行时 extra 也不会被误归类为类型检查工具。
- 对互斥 extras 显式要求项目覆盖，比模板静默选择一个不完整组合更可靠。

## 带来的影响

- 没有 extras 或 extras 可共同安装的项目直接使用统一命令。
- `--all-extras` 可能让类型检查环境比最小运行环境更大。
- 互斥 extras 项目必须维护自己的检查组合，不能直接沿用模板默认命令。

## 落实与确认

- `full/pyright.base.json` 保持 `include = ["src"]`。
- CI、release、Just 与生成 README 使用一致的 extras 安装边界。
- 三种 profile 的渲染测试验证 BasedPyright 与 release 命令。

## 相关文档

- [ADR-0003：CI 按职责拆分，发布按交付模型分流](0003-ci-and-release-workflow-structure.md)
- [Architecture Overview](../architecture/overview.md)
