# ghd — Ghost Downloader 命令行指南

`ghd` 让你在终端或 AI Agent 中控制 Ghost Downloader 桌面应用。它向 stdout 输出 JSON，不会打开任何窗口。
若应用未运行，`ghd` 会在后台启动它并等待。

本文件是权威参考。它随 `ghd` 二进制一起安装（`bin/docs/`），运行时也可用 `ghd docs` 获取同样内容。

## 约定

- stdout 恰好是一个 JSON 对象：成功为 `{"result": ...}`，失败为 `{"error": {"code", "message"}}`。
- 退出码：`0` 成功、`1` 操作失败（原因见 JSON）、`2` 用法错误。
- stderr 不承载结果，可忽略。
- 所有大小都是**字节**，所有速度都是**每秒字节数**，均为纯数字。要展示请自行格式化。
- 任务 ID 形如 `tsk_...`，来自 `ghd add` 的输出或 `ghd tasks`；在应用生命周期内保持稳定。
- `--folder`、本地文件参数以及任何相对路径都以**调用方的工作目录**为基准，而非应用的目录。
- 含 `:` 的链接（包括 `magnet:?`、`ed2k://`）按 URL 处理。一个真实存在的本地文件路径（如 `a.torrent`）按文件加载。

## 下载之前

Ghost Downloader 支持 HTTP/HTTPS、磁力/BitTorrent、FTP/FTPS、M3U8/HLS、MPEG-DASH、eD2k、YouTube 与
Bilibili，并有 GitHub 与 HuggingFace 镜像加速。并非所有链接都受支持。除非你确定链接可用，否则总是**先探测**：

```sh
ghd probe "https://example.com/a.torrent"
```

`probe` 返回名称、总 `fileSize` 和 `files` 数组，且不会创建任务。看 `isSelected` 了解 `add` 默认下载哪些
文件，看 `index` 来选择子集。

## 命令

| 命令 | 作用 |
|:--|:--|
| `ghd probe <url> [-H 'Name: value']` | 预览名称、大小与文件，不创建任务。 |
| `ghd add <url>... [options]` | 添加并开始任务，每个 URL 输出一个结果。 |
| `ghd tasks [-s <status>]` | 列出所有任务（或仅列出该状态的任务）。 |
| `ghd task <taskId>` | 单个任务的详情，含 `files` 数组。 |
| `ghd status` | 队列快照：数量、运行中、总进度与速度。 |
| `ghd pause <taskId>... \| --all` | 暂停任务。 |
| `ghd start <taskId>... \| --all` | 继续已暂停或失败的任务。 |
| `ghd front <taskId>...` | 将排队中的任务提到队首。 |
| `ghd remove <taskId>... [--delete-files]` | 移除任务。未完成文件总是删除；已完成文件除非加 `--delete-files` 否则保留。 |
| `ghd redownload <taskId>...` | 丢弃进度，从头重新下载。 |
| `ghd relink <taskId> <url> [-H ...]` | 更换链接，保留已下载的进度。 |
| `ghd edit <taskId> [options]` | 修改目录、文件选择、请求头、分片数、分类。 |
| `ghd seed <taskId>... [--off]` | 开关种子做种。 |
| `ghd categories` | 列出下载分类（配合 `add --category`）。 |
| `ghd wait <taskId>...` | 阻塞直到任务停止下载；仅当全部完成才退出 `0`。 |
| `ghd docs [--json]` | 打印本指南（`--json` 输出机器可读的清单）。 |
| `ghd --version` / `ghd --help` | 版本，或简短的命令列表。 |

## add

```sh
ghd add URL [URL...] [-o FOLDER] [--name NAME] [--select 0,3]
             [-H 'Referer: https://site/'] [--user-agent UA] [--client-profile PROFILE]
             [--chunks N] [--category ID] [--no-start] [--conflict keep|overwrite]
```

- `urls`：一个或多个 URL、磁力/ed2k 链接，或本地文件（如 `.torrent`）。
- `-o, --folder`：输出目录（默认用应用设置的目录）。
- `--name`：重命名文件，仅对**单个** URL 有效。
- `--select`：来自 `probe` 的逗号分隔文件序号，如 `0,3,5`；仅对**单个** URL 有效。默认下载 `probe` 标记为 `isSelected` 的文件。
- `-H, --header`：请求头，可重复，叠加在应用当前请求头预设之上。
- `--user-agent`：发送的 User-Agent。
- `--client-profile`：仿真的浏览器 TLS 指纹，如 `chrome-124`；`auto` 跟随应用设置。
- `--chunks`：每个文件的并行分片数。
- `--category`：来自 `ghd categories` 的分类 ID；传 `""` 表示不归入分类。
- `--no-start`：以暂停方式添加，不立即开始。
- `--conflict`：同名时 `keep`（默认，保留两者）或 `overwrite`（覆盖）。

结果是一个数组，每个 URL 一项。成功项为
`{"url", "taskId", "name", "status", "fileSize", "outputFolder"}`（磁盘空间不足未能启动时附带 `notice`）。
失败项为 `{"url", "error": {"code", "message"}}`。只要有 URL 失败，退出码为 `1`，但其余 URL 仍会添加。

```sh
# 服务器要求 Referer 的单个文件
ghd add "https://cdn.example.com/video.mp4" -H 'Referer: https://example.com/' -o ./downloads

# 种子：探测后挑选指定文件
ghd probe "magnet:?xt=urn:btih:..."
ghd add "magnet:?xt=urn:btih:..." --select 0,3 -o ./downloads

# 排队多个链接但先不开始
ghd add "https://a/1.zip" "https://a/2.zip" --no-start
ghd start tsk_01 tsk_02
```

## 跟踪进度

`ghd wait` 会阻塞直到列表中的每个任务都停止下载，是"下载并知道何时完成"的正确方式：

```sh
ghd add "https://example.com/big.iso" -o ./downloads
# 从上一步输出解析出 taskId，然后：
ghd wait tsk_0123    # 退出 0 = 完成；退出 1 = 暂停/失败/被移除
```

除非**全部**任务完成，`wait` 都会退出 `1`。它的结果列出每个任务的最终 `status`，据此区分失败与暂停。
不要仅凭退出码判定成功：必须确认 `status == "completed"`。

轮询（如进度条或检测卡死）用 `ghd task <taskId>` 或 `ghd status`。卡住的任务 `speed` 为 `0`。

```sh
ghd task tsk_0123
# {"result": {"taskId":"tsk_0123","name":"big.iso","status":"running","progress":42.3,
#             "speed":1258291,"receivedBytes":440401920,"fileSize":1040187392,
#             "outputFolder":"C:\\downloads","canPause":true,"canEdit":true,
#             "canSeed":false,"isSeeding":false,"error":null,
#             "files":[{"index":0,"path":"big.iso","fileSize":1040187392,
#                       "receivedBytes":440401920,"isCompleted":false,"isSelected":true}]}}
```

状态：`waiting`、`running`、`paused`、`completed`、`failed`。`error` 仅当 `status == "failed"` 时才是可读文本。

## 从失败中恢复

当 `probe` 或 `add` 失败、或任务失败时，message 通常会说明原因。要重试失效链接而不重下已完成的字节：

```sh
ghd relink tsk_0123 "https://mirror.example.com/big.iso" -H 'Referer: https://example.com/'
ghd start tsk_0123
```

要丢弃全部进度从头开始，用 `ghd redownload tsk_0123`。

## 清理

`ghd remove <taskId>...` 删除任务记录，并总是移除未完成（`.part`）文件。磁盘上的成品文件除非加
`--delete-files` 否则保留。

```sh
ghd remove tsk_0123                 # 保留已完成的文件
ghd remove tsk_0123 --delete-files  # 连同文件一起删除
```

## 错误码

JSON 中的 `error.code` 取值：

| code | 含义 |
|:--|:--|
| `usage` | 命令或参数错误（退出 `2`）。重新读 `ghd docs`。 |
| `taskNotFound` | taskId 未知。运行 `ghd tasks` 列出有效 ID。 |
| `parseFailed` | URL/链接无法解析。换个链接或先 `ghd probe`。 |
| `addFailed` | 任务无法添加（如目录受限导致同名冲突）。 |
| `cannotPause` | 任务正处于不可暂停的步骤。 |
| `cannotEdit`、`cannotRelink`、`editFailed`、`relinkFailed` | 任务不支持该修改，或修改失败。 |
| `notQueued` | 这些任务都不在排队中，先启动它们。 |
| `cannotSeed` | 这些任务都不可做种。 |
| `unsupported` | 本构建不支持该功能（如分类）。 |
| `guideMissing` | 未打包 markdown 指南；改用 `ghd docs --json`。 |
| `instanceUnavailable` | 桌面应用未响应；检查 `GhostDownloader.log`。 |

## 配方

```sh
# 1. 应用是否可达？（会静默在后台启动）
ghd status

# 2. 先检查再决定
ghd probe "magnet:?xt=urn:btih:abcd..."

# 3. 下载选定子集到目录
ghd add "magnet:?xt=urn:btih:abcd..." --select 1,4 -o ./downloads

# 4. 等待完成
ghd wait tsk_0001

# 5. 依据数据而非退出码确认成功
ghd task tsk_0001   # 期望 "status": "completed"
```

若要针对精确的参数表面编写脚本，优先使用机器可读清单：

```sh
ghd docs --json
```
