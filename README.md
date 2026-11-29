<h4 align="right">
  <a href="README_zh.md">简体中文</a> | English
</h4>

<!-- PROJECT LOGO -->
<div align="center">

![Banner](.github/assets/banner.webp)

## The only downloader you need

[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![Release][release-shield]][release-url]
[![Downloads][downloads-shield]][release-url]

##### [Report Bug](https://github.com/Yancy-Yeung/ghost_downloader/issues/new?template=bug_report_en.yml) · [Request Feature](https://github.com/Yancy-Yeung/ghost_downloader/issues/new?template=feature_request_en.yml)

</div>

<!-- FEATURES -->
## Features

* **Fast where it matters.** Every downloader is fast on a good connection. The real test is a bad one. Smart chunking without file merging. Auto-detects bandwidth. Real-browser TLS fingerprints, invisible to anti-bot checks.
* **One app instead of five.** Everything in one place, nothing watered down. `HTTP`, `Magnet/BT`, `FTP`, `M3U8`, `MPEG-DASH`, `eD2k`. `YouTube` and `Bilibili` with clip selection, any quality and subtitles, playlists and multi-part episodes. `GitHub` and `HuggingFace` with mirror acceleration.
* **See it. Sniff it. Download it.** A download button follows the video, any quality you want. The extension popup lists every medium on the page. Click it there, or just download as you normally would, the desktop app takes over seamlessly. No copying links, and authentication state carries over.
* **Native on every platform.** It shows in the details. One app, four systems, native experience everywhere. On Android, it records live M3U8 streams and keeps downloading in the background.
* **Always in control** Effortlessly. `aria2`-compatible RPC API for third-party tools. Change the URL, headers, or proxy mid-download. Progress is never lost.

<!-- ABOUT THE PROJECT -->
## About The Project

This repository is a fork of [Ghost-Downloader-3](https://github.com/XiaoYouChR/Ghost-Downloader-3), maintained by [@Yancy-Yeung](https://github.com/Yancy-Yeung). It ships on four platforms, handles virtually every download protocol, and has a growing Feature Packs plugin ecosystem.

| Platform | Required Version | Architectures |
|:--|:--|:--|
| <img src="https://api.iconify.design/mdi/microsoft-windows.svg?color=%238B949E" width="16" height="16"> **Windows** | `10+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/apple.svg?color=%238B949E" width="16" height="16"> **macOS** | `13.0+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/linux.svg?color=%238B949E" width="16" height="16"> **Linux** | `glibc 2.35+` | `x86_64` / `arm64` |
| <img src="https://api.iconify.design/mdi/android.svg?color=%238B949E" width="16" height="16"> **Android** | `9.0+` | `arm64-v8a` |

> [!WARNING]
> Qt `6.6+` no longer supports CPUs without the `AVX` instruction set.

<!-- SCREEN SHOTS -->
## Screenshots

https://github.com/user-attachments/assets/d97dc8c9-f320-4645-8dcd-0d9dc4cf2eab

![Demo](https://github.com/user-attachments/assets/6763c9e0-cd5d-450e-80f5-1e22adcff36e)

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-recording-dark.webp" />
    <img src=".github/assets/android-recording-light.webp" width="236" alt="Recording a live stream on Android" />
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-tasks-dark.webp" />
    <img src=".github/assets/android-tasks-light.webp" width="236" alt="Download list on Android" />
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/android-notification-dark.webp" />
    <img src=".github/assets/android-notification-light.webp" width="236" alt="Download complete notification on Android" />
  </picture>
</p>

<!-- TRANSLATION -->
## Translation

Translations live in this repository: `app/assets/i18n/gd3.*.ts` for the desktop app and `browser_extension/app/public/_locales/` for the extension. Pull requests that update them are welcome.

- The source text is Simplified Chinese. Text that is not translated shows in English.
- Your language isn't supported yet? Open a [Discussions](https://github.com/Yancy-Yeung/ghost_downloader/discussions) thread and we'll add it.
- A new language goes into the app when 60% of the desktop text is translated.

## Command Line

Install `ghd` from **Settings -> Command Line Tool**.

| Command | Description |
|:--|:--|
| `ghd probe <url>` | Preview a URL without adding a task |
| `ghd add <url>...` | Add and start tasks |
| `ghd tasks` | List tasks |
| `ghd task <taskId>` | Show task details, including speed and bytes downloaded |
| `ghd status` | Show queue state, overall progress and speed |
| `ghd pause <taskId>... \| --all` | Pause tasks |
| `ghd start <taskId>... \| --all` | Resume tasks |
| `ghd front <taskId>...` | Move waiting tasks to the front of the queue |
| `ghd remove <taskId>...` | Remove tasks and delete unfinished files |
| `ghd redownload <taskId>...` | Discard progress and download again |
| `ghd relink <taskId> <url>` | Change a task's URL, keeping its progress |
| `ghd edit <taskId>` | Change a task's folder, files, headers or chunks |
| `ghd seed <taskId>... [--off]` | Turn torrent seeding on or off |
| `ghd categories` | List download categories |
| `ghd wait <taskId>...` | Wait for tasks to finish |
| `ghd docs` | Print the complete CLI guide for scripts and AI agents |

Every command prints one JSON object to stdout and uses exit codes `0` success, `1` failed, `2`
usage error, so scripts and AI agents can parse the result. Sizes are bytes and speeds are bytes per
second. `--folder`, local file paths and relative paths resolve against the calling shell's directory.

Running an AI agent? Have it read the full guide before using the tool: `ghd docs` prints it, and the same
markdown is installed next to the `ghd` binary at `bin/docs/ghd.en.md` (`ghd docs --json` returns a
machine-readable command manifest).

```sh
# see which files the torrent contains
ghd probe "https://example.com/a.torrent"
# download only files 0 and 3 into ./downloads
ghd add "https://example.com/a.torrent" --select 0,3 -o ./downloads
# wait until the download finishes
ghd wait tsk_0123
# poll progress; a stalled task shows speed 0
ghd task tsk_0123
```

<!-- ROADMAP -->
## Roadmap

- [ ] Make the plugin API public (Feature Packs system is operational, API stabilizing)
- [ ] Enhanced task editing, such as binding multiple Sessions to one task

Visit [Open issues](https://github.com/Yancy-Yeung/ghost_downloader/issues) to see all requested features (and known issues).


<!-- CONTRIBUTING -->
## Contributing

Contributions make the open source community an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

If you have a suggestion, fork the repo and create a pull request. You can also simply open an issue with the "Enhancement" tag. Don't forget to give the project a star! Thanks again!

1. Fork the Project
2. Create your Feature Branch (git checkout -b feature/AmazingFeature)
3. Commit your Changes (git commit -m 'Add some AmazingFeature')
4. Push to the Branch (git push origin feature/AmazingFeature)
5. Open a Pull Request

Thanks to all contributors who have participated in this project!

## License

Distributed under the GPL v3.0 License. Open `LICENSE` for more details.

Copyright © 2023-2026 [XiaoYouChR](https://github.com/XiaoYouChR) (original project); © 2026 [Yancy-Yeung](https://github.com/Yancy-Yeung) (fork).

<!-- CONTACT -->
## Contact

* [E-mail](mailto:kelvin.y@126.com) - kelvin.y@126.com

<!-- ACKNOWLEDGMENTS -->
## References

* [aioftp](https://github.com/aio-libs/aioftp) Ftp client/server for asyncio
* [cat-catch](https://github.com/xifangczy/cat-catch) Browser Resource Sniffing Extension
* [desktop-notifier](https://github.com/samschott/desktop-notifier) Python library for cross-platform desktop notifications
* [FFmpeg](https://ffmpeg.org/) A complete, cross-platform solution to record, convert and stream audio and video
* [Kelpie](https://github.com/Yancy-Yeung/Kelpie) The eD2k download engine behind Ghost Downloader's eD2k support (fork of [XiaoYouChR/Kelpie](https://github.com/XiaoYouChR/Kelpie))
* [libtorrent](https://github.com/arvidn/libtorrent) An efficient feature complete C++ bittorrent implementation
* [loguru](https://github.com/Delgan/loguru) A library which aims to bring enjoyable logging in Python
* [m3u8](https://github.com/globocom/m3u8) Python m3u8 parser
* [mpegdash](https://github.com/sangoma/mpegdash) MPEG-DASH MPD parser
* [N_m3u8DL-RE](https://github.com/nilaoda/N_m3u8DL-RE) Cross-platform DASH/HLS/MSS download tool powering Ghost Downloader's M3U8 support
* [Nuitka](https://github.com/Nuitka/Nuitka) The Python compiler
* [PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) Powerful, extensible, and elegant Fluent Design-style widget library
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
