# T-002 — 调研各平台屏幕采集与输入注入能力矩阵

- Label: `wayfinder:research`
- Status: closed
- Assignee: charting-session
- Blocked by: none
- Asset: `docs/research/platform-capture-input-matrix.md`

## Question

Windows、macOS、Linux（X11 与 Wayland）、Android、iOS（企业签名 / 越狱）上，屏幕采集与输入注入分别有哪些官方 API、权限门槛与硬性限制？哪些能力在哪些平台上根本不可实现或需要特殊分发？要求以平台官方文档 / 源码为依据，输出按平台 × 能力的可行性矩阵，供 T-007、T-009、T-012 使用。

## Resolution

已产出 `docs/research/platform-capture-input-matrix.md`。核心结论：Android 每次投屏会话都需用户授权且需前台服务；iOS 的企业签名只改变分发、不改变系统采集/注入权限，"iOS 可主可被"在 App Store 与企业签名路径下均不成立，只有越狱路径可能。Linux/Wayland 与 X11 部分仍有调研缺口。该发现已转交 T-012，可能触发地图 Destination 修订。
