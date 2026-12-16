# 各平台屏幕采集与输入注入能力矩阵（T-002 资产）

> 标注：`[已抓取]` 页面正文已核对；`[检索摘要]` 仅搜索摘要，待正文复核。
> 范围更新：用户随后裁定完全放弃 iOS（主控端与被控端均不做），本报告中的 iOS 行仅作为当时研究记录保留，不再属于项目范围。

| 平台 | 屏幕采集 API | 用户同意 / 权限 | 后台运行限制 | 关键约束 |
|---|---|---|---|---|
| Windows | `Windows.Graphics.Capture`（`GraphicsCaptureSession.IsSupported()`）`[检索摘要]` | 系统 UI 让用户选择显示器/窗口，捕获期间绘制黄色边框；用户明确同意后可多会话捕获同一对象 | 未验证 | HDR 需注意像素格式，避免过曝 |
| macOS | ScreenCaptureKit（macOS 12.3+，iOS 27+ 等）`[检索摘要]` | 需录屏权限（`NSScreenCaptureUsageDescription`）；建议用 `SCContentSharingPicker` 让用户选择内容源 | 需在 Xcode 配置后台执行模式才能后台捕捉 | 以 `CMSampleBuffer` 交付帧 |
| Linux (X11) | 未取得一手文档，待补 | — | — | — |
| Linux (Wayland) | `xdg-desktop-portal` 的 Remote Desktop / Screen Recording portal `[检索摘要]` | 各桌面环境后端支持不一（GNOME / wlr / hyprland 等） | 受 portal 策略约束 | 后端能力矩阵差异大 |
| Android | `MediaProjection`（API 21+）`[已抓取]` | **每次会话前必须请求用户许可**；一次会话 = 一次 `createVirtualDisplay()`，令牌只能用一次；Android 14+ 重复调用抛 `SecurityException` | Android 14+ 目标应用须声明 `FOREGROUND_SERVICE_MEDIA_PROJECTION` 并以 `mediaProjection` 前台服务启动 | Android 14+ 支持单应用窗口共享，排除状态栏/通知；Android 10 起不再向特权应用授予静默屏幕捕获 |
| iOS（App Store） | ReplayKit / ScreenCaptureKit（iOS 27+）`[检索摘要]` | 需用户显式广播/录屏授权 | 无通用的后台任意屏幕采集能力 | 无法做通用无人值守被控端 |
| iOS（企业签名） | 同上，但系统 API 限制不因签名改变 `[已抓取/推断]` | 同上 | 同上 | 企业签名只改变**分发方式**，不改变系统 API 权限 |
| iOS（越狱） | 可绕开沙盒限制，但需越狱环境 | — | — | 非普适方案，稳定性与升级风险高 |

## 关键结论

1. **Android 被控端的硬约束**：每次投屏会话都要用户授权，且必须以前台服务运行；因此"无人值守 Android 被控"在系统层面不可可靠实现，除非厂商签名权限。
2. **iOS 被控端的硬约束**：企业签名仅解决"怎么装"，不解决"能否采屏/注入输入"。这是 T-012 必须面对的核心事实——"严格全平台可主可被"在 App Store 与企业签名路径下均不成立，只有越狱路径可行。建议 T-012 动议修改地图 Destination 或接受功能降级。
3. **Linux 分叉**：Wayland 下必须走 portal，各桌面环境能力不一；X11 路径未调研完成。
4. **Windows / macOS** 均有系统级用户同意机制（黄色边框 / 录屏权限），影响"隐私屏"功能设计。

## 来源

- Windows Graphics Capture：https://learn.microsoft.com/zh-cn/windows/uwp/audio-video-camera/screen-capture `[检索摘要]`
- Apple ScreenCaptureKit：https://developer.apple.com/cn/documentation/screencapturekit `[页面需 JS，仅检索摘要]`
- Android MediaProjection：https://android-docs.cn/media/grow/media-projection `[已抓取]`
- Android 受限屏幕读取：https://source.android.google.cn/devices/tech/config/restricted-screen-reading `[检索摘要]`
- Wayland portal：https://github.com/emersion/xdg-desktop-portal-wlr `[检索摘要]`
- Apple 企业计划：https://developer.apple.com/cn/programs/enterprise/ `[已抓取]`
