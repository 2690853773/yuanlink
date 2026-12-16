# T-013 — 开源 License 与商业边界

- Label: `wayfinder:grilling`
- Status: closed
- Assignee: main-session
- Blocked by: none

## Question

在"项目开源"已定的前提下，采用 MIT / Apache-2.0 / GPL / AGPL 还是其他 License？是否采用 open-core 模式，商业版边界在哪里？需要考虑第三方组件许可兼容性。用 `/grilling` 决策，符合 ADR 三条件时写入 `docs/adr/`。

## Resolution

用户已确认：

1. **主 License**：AGPL-3.0，覆盖网络服务场景，防止闭源 SaaS 套壳。
2. **商业边界**：完全开源，不做 open-core、不卖商业许可；与企业能力出范围一致。
3. **第三方许可**：Qt 走 LGPLv3 动态链接（保留替换与署名），libwebrtc 为 BSD 许可；与主 License 兼容，spec 中写明合规清单。

已按 ADR 三条件写入 `docs/adr/0001-agpl-license.md`。
