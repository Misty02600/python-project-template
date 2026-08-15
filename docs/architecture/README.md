# 架构阅读入口

## 先记住

- 这是 Copier 控制仓库，不是 Python 包；
- `full/` 是 application、CLI、library 的唯一完整模板源码，不是可选择的输出模式；
- 仓库不向其他专用模板提供共享配置层；Fork 后的模板独立拥有其生成契约；
- 一个生成文件只能有一个模板所有者；
- 当前事实、跨文件流程和长期取舍分别由 overview、flow 和 ADR 维护。

## 按问题查找

| 想知道什么 | 看哪里 |
|---|---|
| 单一模板边界、项目类型、所有权和主要实现位置 | [Architecture Overview](overview.md) |
| CI、bump、tag 和发布怎样连接 | [版本与发布](flows/version-and-release.md) |
| 为什么采用当前长期方案 | [ADR 索引](../adr/README.md) |
| 还有哪些工作尚未完成 | [未完成计划](../plans/todo/README.md) |
