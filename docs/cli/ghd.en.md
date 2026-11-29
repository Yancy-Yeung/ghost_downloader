# ghd — Ghost Downloader CLI guide

`ghd` controls the Ghost Downloader desktop app from a terminal or from an AI agent. It speaks JSON on
stdout and never opens a window. If the app is not running, `ghd` starts it in the background and waits.

This file is the authoritative reference. It is installed next to the `ghd` binary (`bin/docs/`) and the
same content is available at runtime with `ghd docs`.

## Contract

- stdout is exactly one JSON object: `{"result": ...}` on success, `{"error": {"code", "message"}}` on failure.
- Exit codes: `0` success, `1` operation failed (read the JSON for the reason), `2` usage error.
- stderr is not used for results; ignore it.
- All sizes are **bytes** and all speeds are **bytes per second**, as plain numbers. Format them yourself if you show them.
- Task IDs look like `tsk_...`. They come from `ghd add` output or `ghd tasks`; they are stable for the app's lifetime.
- `--folder`, local file arguments and any relative path resolve against the **caller's working directory**, not the app's.
- URLs and links with `:` (including `magnet:?` and `ed2k://`) are treated as URLs. A bare existing local file path (e.g. `a.torrent`) is loaded as a file.

## Before you download anything

Ghost Downloader supports HTTP/HTTPS, magnet/BitTorrent, FTP/FTPS, M3U8/HLS, MPEG-DASH, eD2k, YouTube and
Bilibili, with GitHub and HuggingFace mirrors. Not every link is supported. Always **probe first** unless you
already know the link works:

```sh
ghd probe "https://example.com/a.torrent"
```

`probe` returns the name, total `fileSize`, and the `files` array without adding a task. Read `isSelected`
to understand what `add` downloads by default, and `index` to choose a subset.

## Commands

| Command | Purpose |
|:--|:--|
| `ghd probe <url> [-H 'Name: value']` | Preview name, size and files. No task is created. |
| `ghd add <url>... [options]` | Add and start tasks. Prints one result item per URL. |
| `ghd tasks [-s <status>]` | List all tasks (or only ones with that status). |
| `ghd task <taskId>` | One task's details, including its `files` array. |
| `ghd status` | Queue snapshot: counts, running, overall progress and speed. |
| `ghd pause <taskId>... \| --all` | Pause tasks. |
| `ghd start <taskId>... \| --all` | Start paused or failed tasks. |
| `ghd front <taskId>...` | Move waiting tasks to the front of the queue. |
| `ghd remove <taskId>... [--delete-files]` | Remove tasks. Unfinished files are always deleted; completed files are kept unless `--delete-files`. |
| `ghd redownload <taskId>...` | Discard progress and download from the start. |
| `ghd relink <taskId> <url> [-H ...]` | Swap a task's URL, keeping downloaded progress. |
| `ghd edit <taskId> [options]` | Change folder, file selection, headers, chunks, category. |
| `ghd seed <taskId>... [--off]` | Turn torrent/eD2k seeding on or off. |
| `ghd categories` | List download categories (for use with `add --category`). |
| `ghd wait <taskId>...` | Block until tasks stop downloading. Exit `0` only if all completed. |
| `ghd docs [--json]` | Print this guide (`--json` prints a machine-readable manifest). |
| `ghd --version` / `ghd --help` | Version, or the short command list. |

## add

```sh
ghd add URL [URL...] [-o FOLDER] [--name NAME] [--select 0,3]
             [-H 'Referer: https://site/'] [--user-agent UA] [--client-profile PROFILE]
             [--chunks N] [--category ID] [--no-start] [--conflict keep|overwrite]
```

- `urls`: one or more URLs, magnet/ed2k links, or local files such as a `.torrent`.
- `-o, --folder`: output folder (default: the folder configured in the app).
- `--name`: rename the file. Only valid with a **single** URL.
- `--select`: comma-separated file indexes from `probe`, e.g. `0,3,5`. Only with a **single** URL. Default is the files `probe` marks `isSelected`.
- `-H, --header`: request header, repeatable. Merged on top of the app's current header preset.
- `--user-agent`: User-Agent to send.
- `--client-profile`: browser TLS fingerprint to imitate, e.g. `chrome-124`; `auto` follows app settings.
- `--chunks`: parallel chunks per file.
- `--category`: download category ID from `ghd categories`; pass `""` to leave the task uncategorized.
- `--no-start`: add paused instead of starting.
- `--conflict`: `keep` (default, save a copy) or `overwrite` when the name is taken.

Result is an array, one item per URL. A successful item is
`{"url", "taskId", "name", "status", "fileSize", "outputFolder"}` (and a `notice` when the disk was too
full to start it). A failed item is `{"url", "error": {"code", "message"}}`. If any URL failed the exit
code is `1` but the other URLs are still added.

```sh
# download a single file where the server needs a Referer
ghd add "https://cdn.example.com/video.mp4" -H 'Referer: https://example.com/' -o ./downloads

# torrent: pick specific files after probing
ghd probe "magnet:?xt=urn:btih:..."
ghd add "magnet:?xt=urn:btih:..." --select 0,3 -o ./downloads

# queue up several links without starting them yet
ghd add "https://a/1.zip" "https://a/2.zip" --no-start
ghd start tsk_01 tsk_02
```

## Tracking progress

`ghd wait` blocks until every listed task stops downloading. It is the correct way to "download and
know when it's done":

```sh
ghd add "https://example.com/big.iso" -o ./downloads
# parse the taskId from the previous output, then:
ghd wait tsk_0123    # exit 0 = completed; exit 1 = paused/failed/removed
```

`wait` exits `1` unless **all** tasks completed. Its result lists each task's final `status`, so you can
tell a failure from a pause. Never assume success from exit code alone: check `status == "completed"`.

For polling (e.g. a progress bar, or detecting a stall), use `ghd task <taskId>` or `ghd status`. A
stalled task reports `speed: 0`.

```sh
ghd task tsk_0123
# {"result": {"taskId":"tsk_0123","name":"big.iso","status":"running","progress":42.3,
#             "speed":1258291,"receivedBytes":440401920,"fileSize":1040187392,
#             "outputFolder":"C:\\downloads","canPause":true,"canEdit":true,
#             "canSeed":false,"isSeeding":false,"error":null,
#             "files":[{"index":0,"path":"big.iso","fileSize":1040187392,
#                       "receivedBytes":440401920,"isCompleted":false,"isSelected":true}]}}
```

Statuses: `waiting`, `running`, `paused`, `completed`, `failed`. `error` is a human-readable string only
when `status == "failed"`.

## Recovering from failures

When `probe` or `add` fails, or a task fails, the message usually explains why. To retry a broken link
without re-downloading the completed bytes:

```sh
ghd relink tsk_0123 "https://mirror.example.com/big.iso" -H 'Referer: https://example.com/'
ghd start tsk_0123
```

Use `ghd redownload tsk_0123` to throw away all progress and start over.

## Cleanup

`ghd remove <taskId>...` deletes the task record and always removes its unfinished (`.part`) files.
Finished files stay on disk unless you pass `--delete-files`.

```sh
ghd remove tsk_0123                 # keep the completed file
ghd remove tsk_0123 --delete-files  # delete the file too
```

## Error codes

`error.code` values seen in the JSON:

| code | meaning |
|:--|:--|
| `usage` | Bad command or arguments (exit `2`). Re-read `ghd docs`. |
| `taskNotFound` | The taskId is unknown. Run `ghd tasks` to list valid IDs. |
| `parseFailed` | The URL/link could not be parsed. Try a different link or `ghd probe` first. |
| `addFailed` | The task could not be added (e.g. name conflict on a blocked folder). |
| `cannotPause` | The task is in a step that cannot be paused. |
| `cannotEdit`, `cannotRelink`, `editFailed`, `relinkFailed` | The task does not support that change, or the change failed. |
| `notQueued` | None of the tasks is waiting; start them first. |
| `cannotSeed` | None of the tasks is seedable. |
| `unsupported` | This build does not support the feature (e.g. categories). |
| `guideMissing` | The markdown guide is not bundled; use `ghd docs --json`. |
| `instanceUnavailable` | The desktop app did not answer; check `GhostDownloader.log`. |

## Recipes

```sh
# 1. Is the app reachable at all? (starts it silently in the background)
ghd status

# 2. Inspect before committing
ghd probe "magnet:?xt=urn:btih:abcd..."

# 3. Download a chosen subset to a folder
ghd add "magnet:?xt=urn:btih:abcd..." --select 1,4 -o ./downloads

# 4. Wait for completion
ghd wait tsk_0001

# 5. Confirm success from the data, not the exit code
ghd task tsk_0001   # expect "status": "completed"
```

To script against the exact argument surface, prefer the machine-readable manifest:

```sh
ghd docs --json
```
