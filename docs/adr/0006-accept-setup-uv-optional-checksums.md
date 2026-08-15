# ADR-0006：接受 setup-uv 对 uv 资产的可选校验行为

## 状态

已采纳

## 日期

2026-08-08

## 当时遇到了什么

根 CI 和生成项目 workflows 使用精确版本标签 `astral-sh/setup-uv@v8.3.2` 安装固定的 uv 0.11.29。
setup-uv 可以从默认版本 manifest 找到这个 uv 版本及其下载地址，但 v8.3.2 的内置 SHA-256 表只更新到
uv 0.11.28；对于默认 manifest，Action 不使用 manifest 中的 SHA-256 替代内置值。找不到内置值且没有
显式 `checksum` input 时，校验函数按上游设计记录调试信息并继续安装。

固定 Action tag、固定 uv 版本和 HTTPS 下载仍然生效。待决定的边界不是 v8.3.2 是否可用，而是本仓库
是否把上游提供的可选二进制内容校验提高为每次安装都必须满足的门禁。

## 最后决定

1. 接受 setup-uv 的上游默认校验行为，不为 uv 资产额外维护显式 checksum。
2. setup-uv 与 uv 继续分别固定到明确版本，并由 Renovate 更新；不要求它们为了内置校验表保持同步。
3. 新 uv 版本暂时不在当前 Action 内置表中，不单独视为仓库缺陷或升级阻塞。
4. setup-uv major 升级、改用 commit SHA 或以后引入强制资产校验仍需单独审查，不能从本决定自动推出。

## 为什么这样选

这是 setup-uv 明确支持的默认路径。接受它可以保持 uv 自动更新简单，不增加每次版本更新都要同步人工
checksum 的耦合；当前维护者接受缺少额外内容级 SHA-256 门禁的风险。

## 没有采用的方案

- 为每个运行平台显式维护官方 checksum：完整性边界更强，但 Renovate 更新 uv 时必须同步更新并验证多组
  值。
- 把 uv 回退到 v8.3.2 内置表覆盖的版本：短期恢复内置校验，但以后更新仍会重复遇到版本时间差。
- 只为获得新 checksum 升级 setup-uv major：会混入 cache 等无关 breaking change。

## 带来的影响

- 有利：workflow 配置和依赖更新保持简单，setup-uv 与 uv 可以独立维护。
- 代价：当固定的 uv 版本不在 Action 内置表时，下载内容不会再与仓库预先持有的 SHA-256 比对。
- 风险：HTTPS、固定版本或上游分发边界之外的资产差异，不会由这层可选校验提前阻止。

## 落实与确认

- 实施情况：已落实；现有 workflows 无需代码修改。
- 代码或测试：`.github/workflows/ci.yml`、`full/.github/workflows/ci.yml.jinja`、
  `full/.github/workflows/release.yml.jinja` 继续固定 setup-uv v8.3.2 和 uv 0.11.29，不配置显式
  `checksum`。

## 相关文档

- [ADR-0004：setup-uv 固定到精确 semver tag](0004-pin-setup-uv-to-exact-semver.md)
- [Architecture Overview](../architecture/overview.md)
- [setup-uv v8.3.2 download path](https://github.com/astral-sh/setup-uv/blob/v8.3.2/src/download/download-version.ts)
- [setup-uv v8.3.2 checksum behavior](https://github.com/astral-sh/setup-uv/blob/v8.3.2/src/download/checksum/checksum.ts)
