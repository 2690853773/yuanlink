# YuanLink（远链）

跨平台远程控制软件：Windows / macOS / Linux / Android 主控端与被控端互通，设备码 + 临时密码即连，账号可选，端到端加密，服务端开源可自建。开源许可：AGPL-3.0-or-later。

## 架构

- `client-core`（C++，libwebrtc）：WebRTC 会话、编解码（H.264 主 / AV1 可选）、端到端加密、平台采集与注入。
- `client-ui`（Qt）：主控端设备列表优先界面、被控端托盘与授权提示。
- `server`（Rust）：信令、TURN、设备注册、账号；元数据持久化于 SQLite（官方服务可换 PostgreSQL，schema 共用）。
- `shared/protocol`：跨端会话消息契约（唯一测试接缝）。

核心链路：被控端以固定设备码注册到信令服务 → 主控端凭设备码发起 offer → P2P 优先、TURN 兜底，全程端到端加密；密码在加密通道内送被控端本地校验；每次连接弹窗确认并做常驻状态提示。

## 目录

- 规格：`docs/issues/0001-remote-control-spec.md`
- 决策地图：`docs/wayfinder/MAP.md`
- 开发 tickets：`.scratch/remote-control/issues/`
- 研究报告：`docs/research/`；术语表：`CONTEXT.md`；ADR：`docs/adr/`

## 本地开发与测试

在项目根目录创建虚拟环境：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
./.venv/Scripts/python.exe -m unittest discover -s tests
./.venv/Scripts/python.exe -m mypy shared tests scripts --ignore-missing-imports --explicit-package-bases
```

Rust 服务端（需 MinGW 在 PATH）：

```powershell
cd server
cargo test
```

## 自建服务端（Docker）

```powershell
docker build -t yuanlink-server .
docker run --rm -p 21116:21116 -v yuanlink-data:/data yuanlink-server
```

客户端可在设置中配置自建服务端地址（`SIGNALING_SERVER` 环境变量或注册表 `serverAddress`）。

## 许可

AGPL-3.0-or-later；Qt 走 LGPLv3 动态链接，libwebrtc 为 BSD。详见 `LICENSE` 与 `docs/adr/0001-agpl-license.md`。
