<h4 align="right">
  简体中文 | <a href="README.md">English</a>
</h4>


<!-- PROJECT LOGO -->
<div align="center">

![Banner](.github/assets/banner.webp)

## 下载器的集大成者

[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![Release][release-shield]][release-url]
[![Downloads][downloads-shield]][release-url]

##### [Bug 报告](https://github.com/Yancy-Yeung/ghost_downloader/issues/new?template=bug_report.yml) · [功能需求](https://github.com/Yancy-Yeung/ghost_downloader/issues/new?template=feature_request.yml)

</div>

<!-- FEATURES -->
## 功能特性

* **快在刀刃。** 好网快是本分，烂网快才是本事。智能分块无需合并文件，自动适配带宽。真实浏览器 TLS 指纹，不触发风控。
* **合而不同。** 集大成，而不失其专。`HTTP`、`磁力/BT`、`FTP`、`M3U8`、`MPEG-DASH`、`eD2k` 全协议通吃。`YouTube` 与 `Bilibili` 框选片段、任意画质与字幕、播放列表与合集分 P。`GitHub` 与 `HuggingFace` 镜像加速。
* **一触即发。** 下载按钮跟随视频画面，任意画质随心选。扩展窗口列出页面上所有媒体，在扩展中点一下，或者仅是照常下载，桌面端无缝接管。链接不用复制，而且带着验证状态。
* **始终如一。** 细节见真章。同一个软件，四个系统，体验处处原生。Android 端同样支持直播录制与后台下载。
* **尽在掌控。** 游刃有余。兼容 `aria2` RPC API，第三方工具直接推送。下载途中改链接、改请求头、改代理，进度不丢失。

<!-- ABOUT THE PROJECT -->
## 关于本项目

本仓库 fork 自 [Ghost-Downloader-3](https://github.com/XiaoYouChR/Ghost-Downloader-3)，由 [@Yancy-Yeung](https://github.com/Yancy-Yeung) 维护。已覆盖四大平台、支持几乎所有主流下载协议，功能包插件体系也在逐步开放中。

| 平台 | 版本要求 | 架构支持 |
|:--|:--|:--|
| <img src="https://api.iconify.design/mdi/microsoft-windows.svg?color=%238B949E" width="16" height="16"> **Windows** | `10+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/apple.svg?color=%238B949E" width="16" height="16"> **macOS** | `13.0+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/linux.svg?color=%238B949E" width="16" height="16"> **Linux** | `glibc 2.35+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/android.svg?color=%238B949E" width="16" height="16"> **Android** | `9.0+` | `arm64-v8a` |

> [!WARNING]
> 由于 Qt `6.6+` 已经不再支持 `不支持 AVX 指令集的 CPU`

<!-- SCREEN SHOTS -->
## 截图

https://github.com/user-attachments/assets/c1e21cdd-4454-4df3-b55a-6bc010709c74

![Demo](https://github.com/user-attachments/assets/6763c9e0-cd5d-450e-80f5-1e22adcff36e)

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-recording-dark.webp" />
    <img src=".github/assets/android-recording-light.webp" width="236" alt="Android 端录制直播" />
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-tasks-dark.webp" />
    <img src=".github/assets/android-tasks-light.webp" width="236" alt="Android 端下载列表" />
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-notification-dark.webp" />
    <img src=".github/assets/android-notification-light.webp" width="236" alt="Android 端下载完成通知" />
  </picture>
</p>

<!-- TRANSLATION -->
## 翻译

译文直接在本仓库维护：桌面端见 `app/assets/i18n/gd3.*.ts`，浏览器扩展见 `browser_extension/app/public/_locales/`。欢迎提交修改译文的 Pull Request。

- 原文为简体中文，尚未翻译的内容以英文显示。
- 还没有你的语言？在 [Discussions](https://github.com/Yancy-Yeung/ghost_downloader/discussions) 开一个帖子，我们会尽快添加。
- 新语言的桌面端翻译完成 60% 后即会加入应用。

## 命令行

在 **设置 -> 命令行工具** 中安装 `ghd` 后即可使用。

| 命令 | 作用 |
|:--|:--|
| `ghd probe <url>` | 预览链接，不添加任务 |
| `ghd add <url>...` | 添加并开始任务 |
| `ghd tasks` | 列出任务 |
| `ghd task <taskId>` | 查看任务详情，含速度与已下载字节 |
| `ghd status` | 查看队列状态、总进度与速度 |
| `ghd pause <taskId>... \| --all` | 暂停任务 |
| `ghd start <taskId>... \| --all` | 继续任务 |
| `ghd front <taskId>...` | 将排队中的任务提到队首 |
| `ghd remove <taskId>...` | 移除任务，并删除未完成的文件 |
| `ghd redownload <taskId>...` | 丢弃进度，从头重新下载 |
| `ghd relink <taskId> <url>` | 更换链接，保留已有进度 |
| `ghd edit <taskId>` | 修改存放目录、文件选择、请求头或分片数 |
| `ghd seed <taskId>... [--off]` | 开关种子做种 |
| `ghd categories` | 列出下载分类 |
| `ghd wait <taskId>...` | 等待任务结束 |
| `ghd docs` | 打印完整 CLI 使用说明，供脚本与 AI Agent 阅读 |

每条命令都向 stdout 输出一个 JSON 对象，退出码为 `0` 成功、`1` 失败、`2` 用法错误，脚本和 AI Agent
可直接解析。大小以字节、速度以每秒字节数表示。`--folder`、本地文件路径和相对路径都以调用方的工作目录为基准。

供 AI Agent 使用时，让它先读完整说明：`ghd docs` 直接打印，同样的 markdown 随 `ghd` 安装在
`bin/docs/ghd.zh.md`；`ghd docs --json` 返回机器可读的命令清单。

```sh
# 查看种子包含哪些文件
ghd probe "https://example.com/a.torrent"
# 只下载其中第 0、3 个文件，保存到 ./downloads
ghd add "https://example.com/a.torrent" --select 0,3 -o ./downloads
# 等待下载完成
ghd wait tsk_0123
# 轮询进度；卡住的任务速度为 0
ghd task tsk_0123
```

<!-- ROADMAP -->
## 计划

- [ ] 面向外部开发者公开插件 API（功能包体系已运作，API 稳定中）
- [ ] 更强大的任务编辑功能（一个任务绑定多个 Sessions 等）

到 [Open issues](https://github.com/Yancy-Yeung/ghost_downloader/issues) 页面查看所有被请求的功能 (以及已知的问题) 。

<!-- CONTRIBUTING -->
## 贡献

贡献让开源社区成为了一个非常适合学习、启发和创新的地方。你所做出的任何贡献都是**受人尊敬**的。

如果你有好的建议，请分支（Fork）本仓库并且创建一个拉取请求（Pull Request）。你也可以简单地创建一个议题（Issue），并且添加标签「Enhancement」。不要忘记给项目点一个 Star！再次感谢！

1. 复刻（Fork）本项目
2. 创建你的 Feature 分支 (git checkout -b feature/AmazingFeature)
3. 提交你的变更 (git commit -m 'Add some AmazingFeature')
4. 推送到该分支 (git push origin feature/AmazingFeature)
5. 创建一个拉取请求（Pull Request）

感谢所有为该项目做出贡献的人！

## 许可证

根据 GPL v3.0 许可证分发。打开 `LICENSE` 查看更多内容。

Copyright © 2023-2026 [XiaoYouChR](https://github.com/XiaoYouChR)（原始项目）；© 2026 [Yancy-Yeung](https://github.com/Yancy-Yeung)（本 fork）。

<!-- CONTACT -->
## 联系

* [E-mail](mailto:kelvin.y@126.com) - kelvin.y@126.com

<!-- ACKNOWLEDGMENTS -->
## 引用

* [aioftp](https://github.com/aio-libs/aioftp) Ftp client/server for asyncio
* [cat-catch](https://github.com/xifangczy/cat-catch) 猫抓 浏览器资源嗅探扩展
* [desktop-notifier](https://github.com/samschott/desktop-notifier) Python library for cross-platform desktop notifications
* [FFmpeg](https://ffmpeg.org/) A complete, cross-platform solution to record, convert and stream audio and video
* [Kelpie](https://github.com/Yancy-Yeung/Kelpie) Ghost Downloader 的 eD2k 下载引擎（fork 自 [XiaoYouChR/Kelpie](https://github.com/XiaoYouChR/Kelpie)）
* [libtorrent](https://github.com/arvidn/libtorrent) An efficient feature complete C++ bittorrent implementation
* [loguru](https://github.com/Delgan/loguru) A library which aims to bring enjoyable logging in Python
* [m3u8](https://github.com/globocom/m3u8) Python m3u8 parser
* [mpegdash](https://github.com/sangoma/mpegdash) MPEG-DASH MPD parser
* [N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE) Cross-platform DASH/HLS/MSS download tool powering Ghost Downloader's M3U8 support
* [Nuitka](https://github.com/Nuitka/Nuitka) The Python compiler
* [PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) 强大、可扩展、美观优雅的 Fluent Design 风格组件库
* [PySide6](https://github.com/PySide/pyside-setup) The official Python module
* [QuickJS-NG](https://github.com/quickjs-ng/quickjs) A small and embeddable JavaScript engine
* [uvloop](https://github.com/MagicStack/uvloop) Ultra fast asyncio event loop
* [winloop](https://github.com/Vizonex/Winloop) An alternative to uvloop for Windows
* [wreq](https://github.com/0x676e67/wreq-python) An ergonomic Python HTTP client with TLS fingerprint emulation
* [yt-dlp](https://github.com/yt-dlp/yt-dlp) A feature-rich command-line audio/video downloader


<!-- MARKDOWN LINKS & IMAGES -->
<!-- https://www.markdownguide.org/basic-syntax/#reference-style-links -->
[forks-shield]: https://img.shields.io/github/forks/Yancy-Yeung/ghost_downloader.svg?style=for-the-badge
[forks-url]: https://github.com/Yancy-Yeung/ghost_downloader/network/members
[stars-shield]: https://img.shields.io/github/stars/Yancy-Yeung/ghost_downloader.svg?style=for-the-badge
[stars-url]: https://github.com/Yancy-Yeung/ghost_downloader/stargazers
[issues-shield]: https://img.shields.io/github/issues/Yancy-Yeung/ghost_downloader.svg?style=for-the-badge
[issues-url]: https://github.com/Yancy-Yeung/ghost_downloader/issues
[release-shield]: https://img.shields.io/github/v/release/Yancy-Yeung/ghost_downloader?style=for-the-badge
[release-url]: https://github.com/Yancy-Yeung/ghost_downloader/releases/latest
[downloads-shield]: https://img.shields.io/github/downloads/Yancy-Yeung/ghost_downloader/total?style=for-the-badge
