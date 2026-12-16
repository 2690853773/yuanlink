# 远程控制软件：规格与架构决策地图

<!-- wayfinder:map -->

## Destination

产出一份完整的产品规格 + 技术架构方案（spec）：覆盖 Windows / macOS / Linux / Android 主/被控支持矩阵、P0/P1/P2 分层功能清单、通信协议、安全模型、技术栈与部署形态，作为后续开发的施工图。地图走完时手里是决策与 spec，不是可运行代码。

## Notes

- 领域：跨平台远程控制（参考向日葵、ToDesk），主控端与被控端角色可互换。
- 工作区为空且非 git 仓库；本地图使用本地 Markdown tracker：本文件为地图，ticket 位于 `docs/wayfinder/tickets/`，研究结果位于 `docs/research/`。
- Ticket 依赖用各 ticket 内的 `## Blocked by` 字段表达；frontier = open + 所有阻塞均已关闭 + unclaimed。
- 会话应查阅的技能：`grilling`、`domain-modeling`（HITL ticket 必用）；`research`（研究型 ticket）；`prototype`（原型 ticket）。
- 已定约束（无需再决策）：
  - 平台：Windows / macOS / Linux / Android 全部可主可被；iOS 已完全排除（主控端与被控端均不做）。
  - 功能：向日葵 / ToDesk 主流能力，加上远程电源管理、外设与多媒体重定向、协作与运维增强，统一标 P0 / P1 / P2。
  - 项目开源；具体 License 与是否分商业版未定。
- wayfinder 默认只规划不执行；执行需另起 effort。
- 终点 spec 已发布为本地 Markdown issue：`docs/issues/0001-remote-control-spec.md`，标签 `ready-for-agent`。

## Decisions so far

<!-- 一个已关闭 ticket 一行：标题链接 + 一句话结论。 -->

- [调研各平台屏幕采集与输入注入能力矩阵](tickets/T-002-research-platform-capture-input-matrix.md) — Android 每次投屏需用户授权 + 前台服务；iOS 企业签名不改变系统权限。iOS 相关部分已随范围裁定移入 Out of scope。
- [调研远程开机与电源管理可行性](tickets/T-004-research-wol-power-management.md) — WOL 要求插电 + 有线 + 网卡/BIOS 支持，主要覆盖新式待机；跨 NAT / 移动网络 / S5 断电不可保证。
- [产品定位与核心用户场景](tickets/T-005-grilling-product-positioning.md) — 面向大众的免费工具；设备码 + 临时密码即连；账号可选；凭证为固定设备码 + 随机临时密码（可选无人值守固定密码）；仅本地轻量日志。
- [调研主流远程控制软件的功能与架构](tickets/T-001-research-competitor-features-architecture.md) — 五家竞品一手调研完成：P2P 优先 + 中继兜底是共同范式；端到端加密/SRP/退避防爆破/ACL 是安全基线；公共中继+可选自托管成熟；竞品特有功能已转交 T-006。
- [功能优先级 P0/P1/P2 定稿](tickets/T-006-grilling-feature-priorities.md) — P0 为核心控制闭环；P1 为无人值守/隐私 + 运维扩展；P2 为体验增强 + 聊天/录屏；竞品特色功能出范围。
- [安全与信任模型](tickets/T-008-grilling-security-model.md) — 全程 E2E；密码在 E2E 通道内送被控端本地校验；连接弹窗确认 + 显著状态提示，不做隐蔽运行；指数退避 + 高熵凭证 + P1 白名单。
- [调研实时传输协议与编解码选型](tickets/T-003-research-transport-codec.md) — WebRTC（W3C Rec 2025）与自研 QUIC（RFC 9221）均可行；移动端按硬件能力选编码；AV1 官方免版税，H.264/H.265 许可待核。
- [通信架构与连接模型](tickets/T-007-grilling-connection-model.md) — WebRTC 为主；P2P 优先 + TURN 兜底 + 独立信令；设备码注册寻址；ICE restart 自动重连。
- [技术栈与代码组织](tickets/T-009-grilling-tech-stack.md) — 客户端 C++/Qt + libwebrtc；服务端 Rust 自研信令与 TURN；H.264 主 + AV1 可选；单仓多模块。
- [账号与设备身份体系](tickets/T-010-grilling-account-device-identity.md) — 邮箱+手机号验证码；设备自愿绑定账号、匿名连接可用；无好友系统；单会话接入。
- [部署与运维模型](tickets/T-011-grilling-deployment-model.md) — 官方公共中继 + Docker 一键自建；Rust 单二进制；自建 SQLite / 官方 PostgreSQL；服务端只存元数据。
- [开源 License 与商业边界](tickets/T-013-grilling-license-boundary.md) — AGPL-3.0；完全开源不做商业版；Qt LGPL + libwebrtc BSD；已写 ADR 0001。
- [文件传输与外设重定向通道设计](tickets/T-014-grilling-data-channels.md) — 每功能一个 PeerConnection；文件分块+偏移落盘断点续传；剪贴板文本+图片；P1 通道协议预留。
- [主控端关键交互原型](tickets/T-015-prototype-controller-interaction.md) — 保留 B（设备列表优先）；原型资产在 `docs/prototypes/controller-interaction-prototype.html`。

## Not yet specified

- 测试与跨端兼容性验证策略（依赖平台能力矩阵与技术栈决策）
- 性能目标与体验指标：帧率 / 延迟 / 带宽基线（依赖场景定位与传输协议决策）
- 合规与隐私要求：被控端授权告知、数据存储（依赖安全模型决策）
- 安装包分发与自动更新机制（依赖部署模型决策）
- 多区域中继节点调度策略（T-011 新增；依赖实际用户分布与运营规模）
- 商业模式细节：社区版 / 商业版边界（依赖 License 决策）

## Out of scope

- 编写可运行代码与发布产品（wayfinder 默认只规划，除非 Notes 覆盖）
- 官网、支付、运营后台等商业化基础设施（超出 spec 范围）
- 精细视觉设计稿（原型 ticket 只做粗粒度交互验证）
- [iOS 被控端分发与合规路径](tickets/T-012-grilling-ios-controlled-path.md) — 用户裁定完全放弃 iOS（主控端与被控端均不做），平台矩阵仅 Win/mac/Linux/Android；企业签名 / 越狱路径不再在范围内。
- 企业合规审计与组织级权限管理 — 产品定位为大众免费工具（T-005），审计仅本地轻量日志，不做云端长期留存或企业审计体系。
- 竞品特色能力（T-006）— 远程摄像头、白板批注、远程打印、多人同控、扩展屏/虚拟屏不纳入规格；大众免费工具定位下隐私争议大、实现成本高。
