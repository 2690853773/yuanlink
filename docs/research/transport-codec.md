# 实时传输协议与编解码调研（T-003 资产）

> 全部结论以一手来源（IETF RFC / W3C Recommendation / 官方开发者文档 / AOMedia 官方）为准。

## 1. QUIC 不可靠数据报：RFC 9221 `[已抓取]`

- RFC 9221（2022-03，Standards Track）定义 QUIC 的 `DATAGRAM` 帧（类型 `0x30..0x31`），承载**不重传**的应用数据，不关联 stream ID。
- 通过传输参数 `max_datagram_frame_size`（`0x20`）协商，默认 0 表示不支持；必须收到对端非零值后才可发送，且不得超过对端通告大小。
- DATAGRAM 帧：ack-eliciting 但丢包不重传；无显式流控、不计入流/连接数据限制；受 QUIC 拥塞控制约束；不可分片，受 MTU 限制。
- 适用场景：实时音视频、在线游戏、可靠流 + 不可靠数据报混合应用、IP 隧道/VPN、自定义实时协议。
- 来源：https://datatracker.ietf.org/doc/rfc9221/

## 2. WebRTC：W3C Recommendation（2025-03-13）`[已抓取]`

- `RTCPeerConnection` 通过 **ICE / STUN / TURN** 做 NAT 穿透与连接建立；**信令协议不在规范内**（常用 WebSocket 等由应用自行实现）；采用 offer/answer 协商。
- 可配置 `iceServers`、`iceTransportPolicy: "relay" | "all"` 等；可隐藏远端 IP（`relay` 策略）。
- `RTCDataChannel` 基于 **SCTP over DTLS over ICE**：
  - 默认可靠有序（`ordered=true`，无可靠性上限）；
  - `ordered=false` 可不保证顺序；
  - `maxRetransmits` / `maxPacketLifeTime` 提供部分可靠/不可靠模式（两者不同时用），旧数据可被丢弃以降低延迟。
- 适用：音视频、实时协作、游戏、聊天/文件（可靠通道）、IoT。
- 来源：https://www.w3.org/TR/webrtc/ （W3C Recommendation 13 March 2025）

## 3. 编解码与硬件能力

- **AV1**：AOMedia 官方称其为开放视频编码，规范免费提供，无需成为 AOM 成员即可实现与使用；官方新闻稿明确 "Royalty-Free Video for All"，并曾就第三方 AV1 专利许可计划发表声明重申开放免版税立场。
  - 规范：https://aomedia.org/specifications/av1/ 、https://aomediacodec.github.io/av1-spec/av1-spec.pdf
  - 官方声明：https://aomedia.org/press releases/the-alliance-for-open-media-kickstarts-video-innovation-era-with-av1-release 、http://aomedia.org/press%20releases/the-alliance-for-open-media-statement/
- **Android 硬件编码**：MediaCodecInfo 自 API 29 起提供 `isHardwareAccelerated()`、`isSoftwareOnly()`、`isVendor()`、`isAlias()`；`getSupportedPerformancePoints()` 返回硬件编解码器性能点（如 UHD_60），软件编解码器不保证渲染性能；供应商映像未更新时性能点可能为 `null`。
  - 来源：https://developer.android.google.cn/media/optimize/performance/codec?hl=zh-cn
- **H.264 / H.265 许可**：未取得一手专利池文档，本轮不作许可结论；如需采用须单独核查。

## 4. 对 T-007 / T-009 的输入

- 两条候选路线均有标准支撑：
  1. **WebRTC 路线**：ICE/STUN/TURN + SCTP 数据通道 + 音视频轨道，规范成熟（W3C Rec 2025）；数据通道可同时覆盖可靠（文件/控制）与不可靠（实时输入/视频）需求。
  2. **自研 QUIC 路线**：RFC 9221 DATAGRAM + QUIC 可靠流，需自行实现 NAT 穿透、拥塞控制适配与编解码协商；自由度更高但成本高。
- 移动端须按硬件能力动态选择编码规格：`MediaCodecInfo` 查询硬件加速与性能点，软件编码仅作兜底。
- 端到端加密约束（T-008）要求中继场景仍由两端完成密钥协商；WebRTC 的 DTLS-SRTP 与 QUIC 的 TLS 上下文都满足该前提，最终选型由 T-007 决定。
- 编解码许可风险：AV1 有官方免版税声明；H.264/H.265 许可仍需独立核查，开源项目应谨慎。
