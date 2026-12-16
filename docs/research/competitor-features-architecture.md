# 竞品功能与架构调研（T-001 资产）

> 调研范围：以一手来源（官方文档 / 官方产品页 / 官方安全声明）为准；无法验证的镜像站不采信。
> 标注：`[已抓取]` = 页面正文已核对；`[检索摘要]` = 仅有搜索结果摘要。

## 1. 连接架构：RustDesk（开源范式）`[已抓取]`

- 服务端由 `hbbs`（ID / rendezvous / signaling）与 `hbbr`（relay）组成。
- 客户端持续向 `hbbs` 注册当前 IP 与端口；A 连接 B 时先经 `hbbs` 协调 NAT 打洞，**优先 P2P 直连，失败回退 `hbbr` 中继**。
- 端口：hbbs TCP 21115（NAT 类型测试）、UDP/TCP 21116（注册 / 打洞）、TCP 21118（WebSocket）；hbbr TCP 21117（中继）、21119（WebSocket）；TCP 21114 仅 Pro HTTP API。
- 限制：只开放 TCP 443 时只能走 WSS Relay，无法 P2P 直连。
- 来源：https://rustdesk.com/docs/en/self-host

## 2. 功能基线：向日葵（贝锐官方）`[已抓取]`

- 平台：Windows、macOS、Linux、iOS、Android、HarmonyOS；企业版适配 UOS / 麒麟 / openEuler 等国产平台与国产芯片。
- 核心能力：远程桌面、文件传输（断点续传）、远程摄像头（含手机摄像头）、远程开关机（开机棒 / 开机盒 / 智能插座 + WOL）。
- 连接链路：同一账号绑定设备 → 设备列表自动同步 → 被控端开启"无人值守访问"并设独立访问密码 → 主控端点远程桌面、输入访问密码。无需公网 IP / 端口映射。
- 协同细节：双向文件传输、剪贴板同步（主控复制到被控粘贴）、高清/流畅画面模式切换、黑屏（隐私）模式、网络恢复自动重连。
- 产品线：个人版（免费、轻量、个人远程办公）；企业版（批量部署、分组权限、安全审计、AI 远控审计）。
- 来源：https://service.oray.com/question/57440.html 、https://service.oray.com/question/53921.html

## 3. 功能基线：ToDesk（官方产品页）`[检索摘要]`

官方页面列出：远程控制、设备代码 + 临时密码 / 固定密码无人值守、双向文件传输（批量 / 断点续传）、隐私屏、多屏切换、连接日志、实时双向语音、ToDesk 输入法、扩展屏 / 镜像屏、被控虚拟屏、共享窗口 / 应用、白板批注、远程打印、协作访问（多人同控）、多鼠标同显、邀请远控、外设映射（游戏鼠标 / 虚拟游戏键盘 / 3D 鼠标 / 游戏手柄 / 数位板）。

来源：https://www.todesk.com/special.html

> 注意：`todesk.biz`、`todesk-c.com.cn`、`sec.todeskco.com.cn`、`todesk-remote.com.cn` 等域名未验证是否为官方，其内容不作为结论依据。

## 4. 安全架构基线：TeamViewer（官方安全声明）`[已抓取]`

- 端到端加密；私钥不出客户端，路由服务器及任何中间系统无法解密会话流量。
- 经典机制：RSA 4096 密钥交换 + AES-256 会话加密；密码认证用 SRP v6（不传输密码等价物，一次性证明）。
- 15.73 起：双向认证 TLS 1.3 + Diffie-Hellman（前向保密），会话数据 AES-256-GCM。
- 连接：约 70% 为 UDP/TCP 直连（可穿透 NAT/防火墙），其余经路由网络 TCP 或 HTTP 隧道；用户无需开放端口。
- 暴力破解防护：尝试间隔指数退避（24 次尝试最多 17 小时）。
- 访问控制：白名单 / 黑名单、2FA、连接二次确认、信任设备、条件访问、BYOC、隐私屏幕；明确**不支持完全隐蔽后台运行**（托盘有图标）。
- 来源：https://www.teamviewer.com/cn/global/support/knowledge-base/teamviewer-remote/security/security-statement/

## 5. 安全与部署基线：AnyDesk（官方安全页）`[已抓取]`

- 加密：TLS 1.3、RSA 2048 密钥交换、AES-256 传输加密、加盐密码哈希。
- 认证：2FA（TOTP）、SSO、IAM。
- 访问控制：ACL 限定可联系的设备、按权限允许/拒绝、可完全禁用交互式访问、权限逐会话定制。
- 部署：On-Premises 自托管。
- 隐私：Privacy Mode 黑屏、Session Logs 会话记录。
- 来源：https://www.anydesk.com/en/security

## 6. 对本项目决策的输入

- **T-007**：P2P 优先 + 中继兜底 + 独立信令服务是开源与商业竞品共同验证的范式，可直接作为候选基线；TeamViewer 的 70% 直连与 443 隧道兜底说明纯 P2P 不可依赖。
- **T-008**：端到端加密、SRP 式密码认证、指数退避防爆破、白名单、隐私屏、连接二次确认是主流安全基线；注意 TeamViewer "无隐身模式"的产品取舍。
- **T-011**：RustDesk `hbbs/hbbr` 与 AnyDesk On-Premises 证明"公共中继 + 可选自托管"是成熟形态。
- **T-006**：竞品具备而当前分层清单缺失的能力——远程摄像头、隐私屏、白板批注、远程打印、多人同控、外设映射、语音通话、剪贴板同步——应显式决定是否纳入。

## 7. 未验证来源

- `anydesk.st`、`xiangrikuei-c.com.cn` 等镜像站未采信。
- DeskRT 编解码器细节仅见于非官方页面，未作为结论依据。
