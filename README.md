# YuanLink（远链）

跨平台远程控制软件：Windows / macOS / Linux / Android 主控端与被控端互通，设备码 + 临时密码即连，账号可选，端到端加密，服务端开源可自建。

当前阶段：已发布规格与ticket，并实现协议接缝的可运行参考实现。

- 规格：`docs/issues/0001-remote-control-spec.md`
- 决策地图：`docs/wayfinder/MAP.md`
- 术语表：`CONTEXT.md`
- 开发 tickets：`.scratch/remote-control/issues/`

## 本地开发与测试

在项目根目录创建并使用虚拟环境：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
./.venv/Scripts/python.exe -m unittest discover -s tests
./.venv/Scripts/python.exe -m mypy shared tests scripts --ignore-missing-imports --explicit-package-bases
./.venv/Scripts/python.exe -m scripts.demo_device_code_signaling
```
