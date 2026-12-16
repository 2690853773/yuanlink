# T-003 — 调研实时传输协议与编解码选型

- Label: `wayfinder:research`
- Status: closed
- Assignee: main-session
- Blocked by: none
- Asset: `docs/research/transport-codec.md`

## Question

远程桌面的实时传输与编解码候选方案——WebRTC、自研 QUIC/UDP、H.264 / H.265 / AV1、硬件编码、弱网自适应——各有一手资料支撑的取舍是什么？在跨移动端、跨网络、低延迟场景下各自的已知限制是什么？要求引用协议规范 / 官方实现文档，供 T-007、T-009 使用。

## Resolution

已完成 `docs/research/transport-codec.md`，补齐 W3C WebRTC Recommendation（2025-03-13）、RTCDataChannel 可靠/部分可靠模式、AOMedia AV1 免版税声明、Android MediaCodec 硬件能力查询。

核心结论：
- WebRTC 与自研 QUIC 两条路线均有标准支撑；WebRTC 现成覆盖 ICE/STUN/TURN、 DTLS-SRTP 与 SCTP 数据通道，自研 QUIC（RFC 9221 DATAGRAM）自由度高但成本高。
- 移动端须按 `MediaCodecInfo` 硬件加速与性能点动态选择编码规格，软件编码仅兜底。
- AV1 有官方免版税声明；H.264/H.265 许可未取得一手材料，需独立核查。
- 两条路线均满足 T-008 的端到端加密前提，最终选型交 T-007。
