# T-007 — 通信架构与连接模型

- Label: `wayfinder:grilling`
- Status: closed
- Assignee: main-session
- Blocked by: T-001, T-002, T-003

## Question

连接模型选纯 P2P、纯中继还是混合？NAT 穿透策略、信令协议如何设计，是否复用 WebRTC？该选择如何满足 Windows / macOS / Linux / Android 主/被控互通及 Android 移动网络场景？用 `/grilling` 决策；需要时在地图中新增 fog 或 ticket。

> 竞品输入（T-001）：`docs/research/competitor-features-architecture.md` 显示 P2P 优先 + 中继兜底 + 独立信令服务是 RustDesk 与 TeamViewer 共同范式；TeamViewer 约 70% 直连、其余经路由网络/HTTP 隧道；RustDesk 只开放 443 时无法 P2P。纯 P2P 方案已被实践否定。

> 安全约束（T-008）：会话全程端到端加密，中继与信令服务器不得接触明文；连接模型必须支持中继场景下由两端完成密钥协商，服务器只转发密文。

> 技术输入（T-003）：`docs/research/transport-codec.md` 显示 WebRTC（W3C Rec 2025，ICE/STUN/TURN + DTLS-SRTP + SCTP 数据通道）与自研 QUIC（RFC 9221 DATAGRAM）均有标准支撑；数据通道可同时覆盖可靠（控制/文件）与不可靠（实时输入）需求。

## Resolution

用户已确认：

1. **传输路线**：WebRTC 为主；ICE/STUN/TURN + DTLS-SRTP + SCTP 数据通道；可靠通道传控制/文件，不可靠通道传实时输入/视频。
2. **拓扑**：P2P 优先 + TURN 中继兜底 + 独立信令服务；信令只经手 SDP/ICE 元数据，不接触业务明文。
3. **寻址**：被控端以固定设备码注册到信令服务并上报在线状态；主控端凭设备码发起 offer；密码仍走 E2E 通道。
4. **恢复**：信令支持 ICE restart；直连失败自动切 TURN；运行中网络切换尝试恢复会话；画质自适应为 P2，P0 只做基础恢复。

结论已同步至 T-009、T-011、T-014 与地图。
