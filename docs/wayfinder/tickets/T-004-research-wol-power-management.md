# T-004 — 调研远程开机与电源管理可行性

- Label: `wayfinder:research`
- Status: closed
- Assignee: charting-session
- Blocked by: none
- Asset: `docs/research/wol-power-management.md`

## Question

远程开机（WOL）与远程关机 / 重启 / 睡眠唤醒在跨平台场景下的前提条件、可行性与受限场景是什么？特别是被控端位于 NAT 之后、处于移动网络、或整机断电时，是否有可行替代方案（如中继唤醒、旁路设备）？要求引用硬件/系统的一手文档，供 T-012 及功能优先级决策使用。

## Resolution

已产出 `docs/research/wol-power-management.md`。核心结论：WOL 要求插电 + 有线 + 网卡/BIOS 支持，主要覆盖新式待机；跨 NAT、移动网络、S5 断电场景不可靠或无解。"远程开机"只能作为有前提条件的能力列入分层清单，不能承诺全场景可用。
