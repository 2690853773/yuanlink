# T-009 — 技术栈与代码组织

- Label: `wayfinder:grilling`
- Status: closed
- Assignee: main-session
- Blocked by: T-002, T-007

## Question

桌面端（Windows / macOS / Linux）、移动端（Android）、服务端各选什么语言与框架？是否有可共享的核心库，仓库与模块如何划分？选型依据是什么（性能、跨平台成本、社区活跃度、开源可行性）？用 `/grilling` 决策。

> 安全约束（T-008）：E2E 加密与密码本地校验是硬要求，技术栈须能实现跨平台的密钥协商与加密传输；中继服务器不得接触会话明文。

> 技术输入（T-003）：`docs/research/transport-codec.md` 显示移动端须按 `MediaCodecInfo` 硬件加速与性能点动态选择编码规格；AV1 有官方免版税声明，H.264/H.265 许可需独立核查后再定是否采用。

> 架构约束（T-007）：已定 WebRTC 为主、ICE restart 自动重连、设备码注册寻址；技术栈须能接入成熟的 WebRTC 实现（含 DTLS-SRTP 与 SCTP 数据通道），并支持中继场景下的 E2E 密钥协商。

## Resolution

用户已确认：

1. **客户端**：C++ + Qt 全栈，覆盖 Windows / macOS / Linux / Android。
2. **WebRTC**：集成 libwebrtc 官方 C++ 库（ICE/STUN/TURN、DTLS-SRTP、SCTP 数据通道、拥塞控制）。
3. **服务端**：Rust 全栈，信令与 TURN 自研。
4. **编解码**：H.264 为主（硬件编码覆盖广），AV1 为免版税可选；H.264 许可需单独核查。
5. **仓库**：单仓多模块——`client-core`(C++)、`client-ui`(Qt)、`server`(Rust)、`shared/protocol`(proto 定义)。

结论已同步至 T-011、T-014、T-015 与地图。
