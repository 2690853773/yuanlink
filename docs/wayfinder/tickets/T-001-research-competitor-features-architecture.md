# T-001 — 调研主流远程控制软件的功能与架构

- Label: `wayfinder:research`
- Status: closed
- Assignee: main-session
- Blocked by: none
- Asset: `docs/research/competitor-features-architecture.md`

## Question

向日葵、ToDesk、TeamViewer、AnyDesk、RustDesk 各自的功能矩阵、连接模型（P2P / 中继）、信令与安全机制分别是什么？哪些能力构成"功能齐全"的事实标准，哪些只是差异化宣传？要求逐条给出一手来源（官方文档、官方源码、RFC），并输出可对照的功能矩阵与架构模式总结，供 T-006、T-007、T-008 使用。

## Resolution

已完成 `docs/research/competitor-features-architecture.md`，覆盖五家竞品的一手来源（RustDesk 自托管文档、向日葵官方帮助中心、ToDesk 官方产品页、TeamViewer 官方安全声明、AnyDesk 官方安全页）。

核心结论：
- P2P 优先 + 中继兜底 + 独立信令服务是共同范式；纯 P2P 不可依赖（TeamViewer 约 70% 直连，其余走路由/隧道）。
- 主流安全基线：端到端加密、SRP 式密码认证、指数退避防爆破、白名单/ACL、隐私屏、连接二次确认。
- 公共中继 + 可选自托管是成熟部署形态。
- 竞品有而当前清单缺失的能力（远程摄像头、隐私屏、白板批注、远程打印、多人同控、外设映射、语音、剪贴板同步）已转交 T-006 决定是否纳入。
