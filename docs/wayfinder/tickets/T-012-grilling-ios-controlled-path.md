# T-012 — iOS 被控端分发与合规路径

- Label: `wayfinder:grilling`
- Status: closed
- Assignee: main-session
- Blocked by: T-002, T-004

## Question

在"严格全平台、iOS 可主可被"的既定约束下，iOS 被控端走企业签名、超级签名、越狱还是其他路径？各路径的封号风险、成本、技术可行性与可持续性如何？如果全部路径都不可接受，是调整平台约束还是接受功能降级？用 `/grilling` 决策，必要时动议修改地图 Destination。

> 研究输入：`docs/research/platform-capture-input-matrix.md`（T-002）显示 iOS 企业签名只改变分发方式、不改变系统屏幕采集与输入注入权限；"iOS 可被控"在 App Store / 企业签名路径下均不成立，只有越狱路径可能。本 ticket 必须首先决定是否修订地图 Destination 中的"严格全平台可主可被"。

## Resolution

用户裁定：**完全放弃 iOS**，主控端与被控端均不做，平台矩阵修订为 Windows / macOS / Linux / Android。理由：iOS 被控端在系统权限上不可可靠实现，且不想保留只能单向控制的半残体验。

这是一条范围边界决策，按 wayfinder 记入地图的 Out of scope，而非 Decisions so far。地图 Destination、Notes、Not yet specified 及所有引用 iOS 的 ticket（T-007、T-009、T-013）已同步修订。
