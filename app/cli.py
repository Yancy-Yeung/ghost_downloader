from __future__ import annotations

import json
from argparse import ArgumentParser, Namespace, RawDescriptionHelpFormatter
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TYPE_CHECKING

from app.config.cfg import cfg, currentHeaders, currentOutputFolder
from app.config.constants import VERSION
from app.models.task import Task, TaskError, TaskOptions, TaskStatus, toTaskError
from app.platform.instance import Invocation, Reply
from app.platform.url_scheme import isLaunchUri, isWakeUri
from app.services.task_service import NameConflictChoice

if TYPE_CHECKING:
    from app.services.speed_meter import SpeedMeter
    from app.services.task_service import TaskService

OUTPUT_CONTRACT = """\
stdout is one JSON object: {"result": ...} on success, {"error": {"code", "message"}} on failure.
Exit codes: 0 success, 1 operation failed (see JSON), 2 usage error.

sizes are bytes and speeds are bytes per second, as numbers; format them yourself if you show them.

for the complete guide (every option, output schema, error codes and recipes) run `ghd docs`.

examples:
  # show name, size and files before adding
  ghd probe "https://example.com/a.torrent"
  # download only files 0 and 3; the output has the taskId
  ghd add "https://example.com/a.torrent" --select 0,3 --folder ./downloads
  # block until it finishes; exit 0 only if completed
  ghd wait tsk_0123
  # poll progress while it runs; a stalled task has speed 0
  ghd task tsk_0123
"""


HEADER_HELP = "request header, e.g. 'Referer: https://example.com/'; repeatable"
TASK_ID_HELP = "task ID from `ghd add` or `ghd tasks`"
GUIDE_FILES = ("ghd.en.md", "ghd.zh.md")
REPO_DOCS_DIR = Path(__file__).resolve().parent.parent / "docs" / "cli"


class UsageError(Exception):
    pass


class TextRequested(Exception):
    pass


class CommandParser(ArgumentParser):
    """argparse 的 sys.exit 会结束 Primary Instance，所以改为抛出异常。"""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def _print_message(self, message: str, file=None) -> None:
        raise TextRequested(message)

    def error(self, message: str):
        raise UsageError(f"{message}. Run `ghd --help` for the command list or `ghd docs` for the full guide.")


def buildParser() -> CommandParser:
    parser = CommandParser(prog="ghd", description="Control Ghost Downloader from the terminal. "
                                                   "Starts it in the background if it is not running.",
                           epilog=OUTPUT_CONTRACT, formatter_class=RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=f"ghd (Ghost Downloader) {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    docs = commands.add_parser("docs", help="print the complete CLI guide for scripts and AI agents")
    docs.add_argument("--json", action="store_true", dest="asJson",
                      help="print the guide as a JSON manifest instead of markdown")

    add = commands.add_parser("add", help="add tasks and start them; prints task IDs")
    add.add_argument("urls", nargs="+", metavar="url", help="URL, magnet/ed2k link, or local file such as a .torrent")
    add.add_argument("-o", "--folder", help="output folder (default: the folder set in Ghost Downloader)")
    add.add_argument("--name", help="file name; only with a single URL")
    add.add_argument("--select", metavar="INDEXES",
                     help="comma-separated file indexes from probe, e.g. 0,3,5; only with a single URL "
                          "(default: the files probe marks isSelected)")
    add.add_argument("-H", "--header", action="append", default=[], metavar="'NAME: VALUE'", help=HEADER_HELP)
    add.add_argument("--user-agent", metavar="UA", help="User-Agent to send with the request")
    add.add_argument("--client-profile", metavar="PROFILE",
                     help="browser fingerprint to imitate, e.g. chrome-124; 'auto' follows settings")
    add.add_argument("--chunks", type=int, metavar="N", help="number of parallel chunks per file")
    add.add_argument("--category", metavar="ID", help="download category ID from `ghd categories`; "
                                                      "use '' to leave the task uncategorized")
    add.add_argument("--no-start", action="store_true", help="add paused instead of starting right away")
    add.add_argument("--conflict", choices=("keep", "overwrite"), default="keep",
                     help="when the name is taken: keep both or overwrite (default: keep)")

    wait = commands.add_parser("wait", help="block until tasks stop downloading; exit 0 only if all completed")
    wait.add_argument("taskIds", nargs="+", metavar="taskId", help=TASK_ID_HELP)

    tasks = commands.add_parser("tasks", help="list tasks")
    tasks.add_argument("-s", "--status", choices=[status.name.lower() for status in TaskStatus],
                       help="only list tasks in this status (default: all)")

    commands.add_parser("task", help="show one task with its files").add_argument("taskId", help=TASK_ID_HELP)

    commands.add_parser("status", help="show queue state: running count, overall progress and speed")

    pause = commands.add_parser("pause", help="pause tasks")
    pause.add_argument("taskIds", nargs="*", metavar="taskId", help=TASK_ID_HELP)
    pause.add_argument("--all", action="store_true", dest="allTasks", help="pause every running or waiting task")

    start = commands.add_parser("start", help="start paused or failed tasks")
    start.add_argument("taskIds", nargs="*", metavar="taskId", help=TASK_ID_HELP)
    start.add_argument("--all", action="store_true", dest="allTasks", help="start every paused or failed task")

    front = commands.add_parser("front", help="move waiting tasks to the front of the queue")
    front.add_argument("taskIds", nargs="+", metavar="taskId", help=TASK_ID_HELP)

    remove = commands.add_parser("remove", help="remove tasks; unfinished files are always deleted")
    remove.add_argument("taskIds", nargs="+", metavar="taskId", help=TASK_ID_HELP)
    remove.add_argument("--delete-files", action="store_true", help="also delete completed files")

    again = commands.add_parser("redownload", help="discard progress and download the task from the start")
    again.add_argument("taskIds", nargs="+", metavar="taskId", help=TASK_ID_HELP)

    relink = commands.add_parser("relink", help="give a task a new URL and keep its progress")
    relink.add_argument("taskId", help=TASK_ID_HELP)
    relink.add_argument("url", help="the new URL for the same file")
    relink.add_argument("-H", "--header", action="append", default=[], metavar="'NAME: VALUE'", help=HEADER_HELP)

    edit = commands.add_parser("edit", help="change a task's folder, files, headers or chunk count")
    edit.add_argument("taskId", help=TASK_ID_HELP)
    edit.add_argument("-o", "--folder", help="move the task's files to this output folder")
    edit.add_argument("--select", metavar="INDEXES", help="comma-separated file indexes to download, e.g. 0,3,5")
    edit.add_argument("-H", "--header", action="append", default=[], metavar="'NAME: VALUE'",
                      help="replace the request headers; repeatable")
    edit.add_argument("--user-agent", metavar="UA", help="User-Agent to send with the request")
    edit.add_argument("--client-profile", metavar="PROFILE", help="browser fingerprint to imitate")
    edit.add_argument("--chunks", type=int, metavar="N", help="number of parallel chunks per file")
    edit.add_argument("--category", metavar="ID", help="download category ID from `ghd categories`")

    commands.add_parser("categories", help="list download categories, for use with add --category")

    seed = commands.add_parser("seed", help="turn seeding on or off for completed torrent tasks")
    seed.add_argument("taskIds", nargs="+", metavar="taskId", help=TASK_ID_HELP)
    seed.add_argument("--off", action="store_true", help="stop seeding instead of starting it")

    probe = commands.add_parser("probe", help="show name, size and files of a URL without adding a task")
    probe.add_argument("url")
    probe.add_argument("-H", "--header", action="append", default=[], metavar="'NAME: VALUE'", help=HEADER_HELP)
    return parser


def isSilent(argv: list[str]) -> bool:
    if argv[:1] == ["ghd"]:
        return True
    return "--silence" in argv or any(isWakeUri(arg) for arg in argv)


def toResult(result, exitCode: int = 0) -> Reply:
    return Reply(json.dumps({"result": result}), exitCode)


def toError(code: str, message: str, exitCode: int = 1) -> Reply:
    return Reply(json.dumps({"error": {"code": code, "message": message}}), exitCode)


def toBlockedNotice(blocked: list[tuple[int, int]]) -> str:
    if not blocked:
        return ""
    free, needed = blocked[-1]
    return (f"Only {free} bytes are free on the output folder and the task needs {needed}. "
            f"It was added paused.")


def toSummary(task: Task) -> dict:
    error = task.lastError if task.status == TaskStatus.FAILED else None
    progress, speed, receivedBytes = task.currentSnapshot()
    return {
        "taskId": task.taskId,
        "name": task.name,
        "status": task.status.name.lower(),
        "progress": round(progress, 1),
        "speed": speed,
        "receivedBytes": receivedBytes,
        "fileSize": task.fileSize,
        "outputFolder": str(task.outputFolder),
        "canPause": task.canPause,
        "canEdit": task.canEdit,
        "canSeed": task.canSeed,
        "isSeeding": task.isSeeding,
        "error": str(error) if error else None,
    }


def toFiles(task: Task) -> list[dict]:
    return [{"index": file.index, "path": file.relativePath, "fileSize": file.size,
             "receivedBytes": file.downloadedBytes, "isCompleted": file.completed, "isSelected": file.selected}
            for file in task.files or []]


def toUrl(arg: str, cwd: str) -> str:
    if arg.find(":") > 1:
        return arg
    path = Path(cwd, arg)
    return path.resolve().as_uri() if path.is_file() else arg


def toHeaders(lines: list[str]) -> dict[str, str]:
    headers = currentHeaders()
    for line in lines:
        name, _, value = line.partition(":")
        headers[name.strip()] = value.strip()
    return headers


def parseIndexes(text: str) -> list[int] | None:
    try:
        return [int(index) for index in text.split(",") if index.strip() != ""]
    except ValueError:
        return None


def guideFolder() -> Path | None:
    from app.config.paths import EXECUTABLE_DIR

    for folder in (EXECUTABLE_DIR / "bin" / "docs", REPO_DOCS_DIR):
        if folder.is_dir():
            return folder
    return None


def loadGuide() -> str | None:
    folder = guideFolder()
    if folder is None:
        return None
    for name in GUIDE_FILES:
        if (path := folder / name).is_file():
            return path.read_text(encoding="utf-8")
    return None


def buildManifest() -> dict:
    parser = buildParser()
    commands = {}
    for action in parser._subparsers._group_actions:
        for name, subparser in action.choices.items():
            options = []
            for option in subparser._actions:
                if option.dest in ("help", "command"):
                    continue
                flags = option.option_strings or [option.metavar or option.dest]
                options.append({"flags": flags, "metavar": option.metavar, "required": option.required,
                                "help": option.help, "default": option.default})
            commands[name] = {"help": subparser.description or "", "usage": subparser.format_usage().strip(),
                              "options": options}
    return {
        "prog": "ghd",
        "version": VERSION,
        "description": parser.description,
        "contract": OUTPUT_CONTRACT,
        "commands": commands,
    }


class Cli:
    def __init__(
        self,
        taskService: TaskService,
        parse: Callable[[TaskOptions], Awaitable[Task]],
        submit: Callable[..., str],
        open: Callable[[list[str]], object],
        activate: Callable[[], object],
        speedMeter: "SpeedMeter | None" = None,
        categoryService=None,
    ) -> None:
        self._taskService = taskService
        self._parse = parse
        self._submit = submit
        self._openUris = open
        self._activate = activate
        self._speedMeter = speedMeter
        self._categoryService = categoryService
        self._parser = buildParser()
        self._handlers = {"docs": self._docs, "probe": self._probe, "add": self._add, "tasks": self._tasks,
                          "task": self._task,
                          "status": self._status, "pause": self._pause, "start": self._start, "front": self._front,
                          "remove": self._remove, "redownload": self._redownload, "relink": self._relink,
                          "edit": self._edit, "categories": self._categories, "seed": self._seed,
                          "wait": self._wait}

    def run(self, invocation: Invocation) -> None:
        argv, cwd, reply = invocation.argv, invocation.cwd, invocation.reply
        if argv[:1] != ["ghd"]:
            self._open(argv, cwd)
            reply(Reply("", 0))
            return
        try:
            args = self._parser.parse_args(argv[1:] or ["--help"])
        except TextRequested as text:
            reply(Reply(str(text).rstrip("\n"), 0))
            return
        except UsageError as error:
            reply(toError("usage", str(error), 2))
            return
        self._handlers[args.command](args, cwd, reply)

    def _open(self, argv: list[str], cwd: str) -> None:
        if any(isWakeUri(arg) for arg in argv):
            return
        uris = [toUrl(arg, cwd) for arg in argv if not arg.startswith("-") and not isLaunchUri(arg)]
        uris = [uri for uri in uris if uri.find(":") > 1]
        if uris:
            self._openUris(uris)
        elif not isSilent(argv):
            self._activate()

    def _docs(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if args.asJson:
            reply(toResult(buildManifest()))
            return
        guide = loadGuide()
        if guide is None:
            reply(toError("guideMissing", "The markdown guide is not bundled with this build. Run `ghd docs --json`."))
            return
        reply(Reply(guide, 0))

    def _tasksOf(self, taskIds: list[str], reply: Callable[[Reply], None]) -> list[Task] | None:
        tasks = [self._taskService.taskById(taskId) for taskId in taskIds]
        if None in tasks:
            missing = taskIds[tasks.index(None)]
            reply(toError("taskNotFound", f"No task with ID {missing}. Run `ghd tasks` to list task IDs."))
            return None
        return tasks

    def _probe(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        def onParsed(task: Task) -> None:
            reply(toResult({"name": task.name, "fileSize": task.fileSize, "files": toFiles(task)}))

        def onParseFailed(error: Exception) -> None:
            reply(toError("parseFailed", str(toTaskError(error))))

        options = TaskOptions(url=toUrl(args.url, cwd), headers=toHeaders(args.header))
        self._submit(self._parse(options), onParsed, onParseFailed)

    def _add(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if len(args.urls) > 1 and (args.name is not None or args.select is not None):
            reply(toError("usage", "--name and --select take a single URL.", 2))
            return
        selection = None
        if args.select is not None:
            selection = parseIndexes(args.select)
            if selection is None:
                reply(toError("usage", "--select takes comma-separated file indexes, e.g. 0,3,5.", 2))
                return
        if args.chunks is not None and args.chunks < 1:
            reply(toError("usage", "--chunks takes a positive number.", 2))
            return
        folder = Path(cwd, args.folder).resolve() if args.folder else currentOutputFolder()
        choice = NameConflictChoice.OVERWRITE if args.conflict == "overwrite" else NameConflictChoice.KEEP_BOTH
        items: list[dict | None] = [None] * len(args.urls)
        blocked: list[tuple[int, int]] = []

        def onDiskFull(free: int, needed: int) -> None:
            blocked.append((free, needed))

        self._taskService.diskSpaceInsufficient.connect(onDiskFull)

        def collect(index: int, item: dict) -> None:
            items[index] = {"url": args.urls[index], **item}
            if None in items:
                return
            self._taskService.diskSpaceInsufficient.disconnect(onDiskFull)
            isDone = all("error" not in item and (args.no_start or item.get("status") != "paused")
                         for item in items)
            reply(toResult(items, 0 if isDone else 1))

        def onParsed(task: Task, index: int) -> None:
            if args.name:
                task.setName(args.name)
            if selection is not None:
                task.setSelection(selection)
            if args.category is not None:
                task.category = args.category
            try:
                self._taskService.add(task, autoStart=not args.no_start, choice=choice)
            except TaskError as e:
                collect(index, {"error": {"code": "addFailed", "message": str(e)}})
                return
            item = {"taskId": task.taskId, "name": task.name, "status": task.status.name.lower(),
                    "fileSize": task.fileSize, "outputFolder": str(task.outputFolder)}
            if task.status == TaskStatus.PAUSED and not args.no_start:
                item["notice"] = toBlockedNotice(blocked)
            collect(index, item)

        def onParseFailed(error: Exception, index: int) -> None:
            collect(index, {"error": {"code": "parseFailed", "message": str(toTaskError(error))}})

        for index, url in enumerate(args.urls):
            options = TaskOptions(url=toUrl(url, cwd), headers=toHeaders(args.header), outputFolder=folder,
                                  clientProfile=args.client_profile or "", userAgent=args.user_agent or "",
                                  subworkerCount=args.chunks if args.chunks is not None else cfg.preBlockNum.value)
            self._submit(self._parse(options), onParsed, onParseFailed, index)

    def _tasks(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._taskService.tasks
        if args.status:
            tasks = [task for task in tasks if task.status.name.lower() == args.status]
        reply(toResult([toSummary(task) for task in tasks]))

    def _task(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if tasks := self._tasksOf([args.taskId], reply):
            reply(toResult({**toSummary(tasks[0]), "files": toFiles(tasks[0])}))

    def _status(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        counts = {status.name.lower(): 0 for status in TaskStatus}
        for task in self._taskService.tasks:
            counts[task.status.name.lower()] += 1
        reply(toResult({
            "counts": counts,
            "running": self._taskService.runningCount(),
            "maxConcurrent": cfg.maxTaskNum.value,
            "waiting": self._taskService.waitingOrder(),
            "overallProgress": (round(progress, 1) if (progress := self._taskService.overallProgress()) is not None
                                else None),
            "speed": self._speedMeter.currentSpeed if self._speedMeter is not None else 0,
            "isSpeedLimitEnabled": cfg.isSpeedLimitEnabled.value,
            "speedLimit": cfg.speedLimitation.value if cfg.isSpeedLimitEnabled.value else None,
        }))

    def _pause(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if args.allTasks and args.taskIds:
            reply(toError("usage", "Give task IDs or --all, not both.", 2))
            return
        if args.allTasks:
            self._taskService.pauseAll()
            reply(toResult([toSummary(task) for task in self._taskService.tasks]))
            return
        if not args.taskIds:
            reply(toError("usage", "Give task IDs or --all.", 2))
            return
        tasks = self._tasksOf(args.taskIds, reply)
        if tasks is None:
            return
        downloading = [task for task in tasks if task.status in (TaskStatus.WAITING, TaskStatus.RUNNING)]
        if unpausable := [task for task in downloading if not task.canPause]:
            reply(toError("cannotPause", f"Task {unpausable[0].taskId} is in a step that cannot be paused."))
            return
        for task in downloading:
            self._taskService.pause(task)
        reply(toResult([toSummary(task) for task in tasks]))

    def _start(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if args.allTasks and args.taskIds:
            reply(toError("usage", "Give task IDs or --all, not both.", 2))
            return
        if args.allTasks:
            self._taskService.startAll()
            reply(toResult([toSummary(task) for task in self._taskService.tasks]))
            return
        if not args.taskIds:
            reply(toError("usage", "Give task IDs or --all.", 2))
            return
        tasks = self._tasksOf(args.taskIds, reply)
        if tasks is None:
            return
        for task in tasks:
            if task.status in (TaskStatus.PAUSED, TaskStatus.FAILED):
                self._taskService.start(task)
        reply(toResult([toSummary(task) for task in tasks]))

    def _front(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if self._tasksOf(args.taskIds, reply) is None:
            return
        waiting = set(self._taskService.waitingOrder())
        if not (queued := [taskId for taskId in args.taskIds if taskId in waiting]):
            reply(toError("notQueued", "None of these tasks is waiting. Start them with `ghd start` first."))
            return
        self._taskService.moveToFront(queued)
        reply(toResult(self._taskService.waitingOrder()))

    def _remove(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._tasksOf(args.taskIds, reply)
        if tasks is None:
            return
        for task in tasks:
            self._taskService.delete(task, shouldDeleteFiles=args.delete_files)
        reply(toResult(args.taskIds))

    def _redownload(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if self._tasksOf(args.taskIds, reply) is None:
            return
        for taskId in args.taskIds:
            if task := self._taskService.taskById(taskId):
                self._taskService.redownload(task)
        reply(toResult(args.taskIds))

    def _relink(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._tasksOf([args.taskId], reply)
        if tasks is None:
            return
        task = tasks[0]
        if not task.canEdit:
            reply(toError("cannotRelink", f"Task {task.taskId} does not support changing its URL."))
            return
        if task.status == TaskStatus.COMPLETED:
            reply(toError("cannotRelink", "The task is already completed. Use `ghd redownload` instead."))
            return

        def onParsed(newTask: Task) -> None:
            self._applyEdit(task, {}, newTask, None, reply, code="relinkFailed")

        def onParseFailed(error: Exception) -> None:
            reply(toError("parseFailed", str(toTaskError(error))))

        options = TaskOptions(url=toUrl(args.url, cwd), headers=toHeaders(args.header))
        self._submit(self._parse(options), onParsed, onParseFailed)

    def _edit(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._tasksOf([args.taskId], reply)
        if tasks is None:
            return
        task = tasks[0]
        if not task.canEdit:
            reply(toError("cannotEdit", f"Task {task.taskId} does not support editing."))
            return
        if args.chunks is not None and args.chunks < 1:
            reply(toError("usage", "--chunks takes a positive number.", 2))
            return
        options: dict = {}
        if args.folder:
            options["outputFolder"] = Path(cwd, args.folder).resolve()
        if args.header:
            options["headers"] = toHeaders(args.header)
        if args.user_agent is not None:
            options["userAgent"] = args.user_agent
        if args.client_profile is not None:
            options["clientProfile"] = args.client_profile
        if args.chunks is not None:
            options["subworkerCount"] = args.chunks
        if args.category is not None:
            options["category"] = args.category
        selection = None
        if args.select is not None:
            selection = parseIndexes(args.select)
            if selection is None:
                reply(toError("usage", "--select takes comma-separated file indexes, e.g. 0,3,5.", 2))
                return
        self._applyEdit(task, options, None, selection, reply)

    def _applyEdit(self, task: Task, options: dict, newTask: Task | None, selection: list[int] | None,
                   reply: Callable[[Reply], None], code: str = "editFailed") -> None:
        """edit 对未运行的 Task 同步落定（含 editFailed），对运行中的 Task 转入后台重启。
        这里只回报同步可见的结果；运行中 Task 稍后的移动失败与界面一样经 editFailed 通知，不阻塞本次回复。"""
        failures: list[TaskError] = []

        def onEditFailed(changed: Task, error: TaskError) -> None:
            if changed is task:
                failures.append(error)

        self._taskService.editFailed.connect(onEditFailed)
        try:
            if options or newTask is not None:
                self._taskService.edit(task, options, newTask)
            if selection is not None:
                self._taskService.updateSelection(task, set(selection))
        except TaskError as e:
            failures.append(e)
        finally:
            self._taskService.editFailed.disconnect(onEditFailed)
        if failures:
            reply(toError(code, str(failures[-1])))
        else:
            reply(toResult({**toSummary(task), "files": toFiles(task)}))

    def _categories(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        if self._categoryService is None:
            reply(toError("unsupported", "Categories are not available in this build."))
            return
        reply(toResult({
            "isEnabled": cfg.isCategoryEnabled.value,
            "categories": [{"categoryId": category.categoryId, "name": category.name,
                            "extensions": category.extensions, "folder": category.folder}
                           for category in self._categoryService.categories()],
        }))

    def _seed(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._tasksOf(args.taskIds, reply)
        if tasks is None:
            return
        seedable = [task for task in tasks if task.canSeed]
        if not seedable:
            reply(toError("cannotSeed", "None of these tasks can be seeded."))
            return
        for task in seedable:
            if args.off:
                self._taskService.stopSeeding(task)
            else:
                self._taskService.startSeeding(task)
        reply(toResult([{"taskId": task.taskId, "isSeeding": task.isSeeding} for task in seedable]))

    def _wait(self, args: Namespace, cwd: str, reply: Callable[[Reply], None]) -> None:
        tasks = self._tasksOf(args.taskIds, reply)
        if tasks is None:
            return
        signals = (self._taskService.taskCompleted, self._taskService.taskFailed,
                   self._taskService.taskPaused, self._taskService.taskRemoved)

        def onChanged(_=None) -> None:
            remaining = [task for task in tasks if self._taskService.taskById(task.taskId)]
            if any(task.status in (TaskStatus.WAITING, TaskStatus.RUNNING) for task in remaining):
                return
            for signal in signals:
                signal.disconnect(onChanged)
            items = [toSummary(task) if task in remaining
                     else {"taskId": task.taskId, "error": {"code": "taskRemoved", "message": "The task was removed."}}
                     for task in tasks]
            isAllCompleted = all(item.get("status") == "completed" for item in items)
            reply(toResult(items, 0 if isAllCompleted else 1))

        for signal in signals:
            signal.connect(onChanged)
        onChanged()
