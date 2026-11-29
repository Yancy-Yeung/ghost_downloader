from __future__ import annotations

import asyncio
import json

import pytest

from app.cli import Cli
from app.config.cfg import cfg
from app.models.task import Task, TaskOptions, TaskStatus
from app.platform.instance import Invocation
from tests.conftest import FakeStep
from tests.helpers import buildFileContent, buildRangeHandler, waitUntil


class Window:
    def open(self, uris):
        pass

    def activate(self):
        pass


@pytest.fixture
def cli(engine):
    window = Window()
    return Cli(engine.taskService, engine.featureService.parse, engine.coroutineRunner.submit,
               window.open, window.activate, engine.speedMeter, engine.categoryService)


@pytest.fixture
def oneSlot(engine):
    cfg.set(cfg.maxTaskNum, 1)
    return engine


async def run(cli, *argv, cwd=".") -> tuple[dict, int]:
    replied = asyncio.get_running_loop().create_future()
    cli.run(Invocation(["ghd", *argv], str(cwd), replied.set_result))
    reply = await asyncio.wait_for(replied, 5)
    return json.loads(reply.output), reply.exitCode


def buildHangingTask(name: str) -> Task:
    return Task(name=name, url=f"http://test/{name}", packId="test",
                steps=[FakeStep(stepIndex=0, outcome="hang")])


async def test_task_reports_speed_and_bytes(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task, autoStart=False)
    task.steps[0].receivedBytes = 400
    task.steps[0].speed = 1234

    output, _ = await run(cli, "task", task.taskId)

    assert output["result"]["receivedBytes"] == 400
    assert output["result"]["speed"] == 1234


async def test_running_task_shows_bytes_moved(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task)
    await waitUntil(lambda: task.steps[0].receivedBytes == 4)

    output, _ = await run(cli, "task", task.taskId)

    assert output["result"]["status"] == "running"
    assert output["result"]["receivedBytes"] == 4


async def test_add_without_space_reports_paused_with_notice(cli, engine, monkeypatch, tmp_path):
    import app.services.task_service as taskServiceModule
    monkeypatch.setattr(taskServiceModule, "disk_usage", lambda path: type("Usage", (), {"free": 10})())
    folder = tmp_path / "out"
    folder.mkdir()
    task = Task(name="big.bin", url="http://test/big.bin", packId="test",
                steps=[FakeStep(stepIndex=0, outcome="hang")], fileSize=10_000, outputFolder=folder)

    async def parse(options):
        return task

    cli._parse = parse
    output, exitCode = await run(cli, "add", task.url)

    assert exitCode == 1
    [item] = output["result"]
    assert item["status"] == "paused"
    assert "needs 10000" in item["notice"]


async def test_add_no_start_exits_zero_while_paused(cli, engine, tmp_path):
    folder = tmp_path / "out"
    folder.mkdir()

    output, exitCode = await run(cli, "add", "http://test/a.zip", "--folder", str(folder), "--no-start")

    assert exitCode == 0
    [item] = output["result"]
    assert item["status"] == "paused"
    assert "notice" not in item
    assert engine.taskService.taskById(item["taskId"]).status == TaskStatus.PAUSED


async def test_front_reorders_waiting_queue(cli, oneSlot):
    first = buildHangingTask("a.zip")
    second = buildHangingTask("b.zip")
    third = buildHangingTask("c.zip")
    for task in (first, second, third):
        oneSlot.taskService.add(task)
    await waitUntil(lambda: oneSlot.taskService.waitingOrder() == [second.taskId, third.taskId])

    output, exitCode = await run(cli, "front", third.taskId)

    assert exitCode == 0
    assert output["result"] == [third.taskId, second.taskId]


async def test_front_on_paused_task_reports_not_queued(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "front", task.taskId)

    assert exitCode == 1
    assert output["error"]["code"] == "notQueued"


async def test_start_all_starts_every_paused_task(cli, engine):
    tasks = [buildHangingTask(f"{n}.zip") for n in "ab"]
    for task in tasks:
        engine.taskService.add(task)
    await waitUntil(lambda: all(t.status == TaskStatus.RUNNING for t in tasks))
    engine.taskService.pause(tasks[0])
    await waitUntil(lambda: tasks[0].status == TaskStatus.PAUSED)

    _, exitCode = await run(cli, "start", "--all")

    assert exitCode == 0
    await waitUntil(lambda: tasks[0].status == TaskStatus.RUNNING)
    assert [t.status for t in tasks] == [TaskStatus.RUNNING, TaskStatus.RUNNING]


async def test_pause_all_pauses_everything(cli, engine):
    tasks = [buildHangingTask(f"{n}.zip") for n in "ab"]
    for task in tasks:
        engine.taskService.add(task)
    await waitUntil(lambda: all(t.status == TaskStatus.RUNNING for t in tasks))

    _, exitCode = await run(cli, "pause", "--all")

    assert exitCode == 0
    assert all(t.status == TaskStatus.PAUSED for t in tasks)


async def test_pause_requires_ids_or_all(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task, autoStart=False)

    missing, _ = await run(cli, "pause")
    both, exitCode = await run(cli, "pause", task.taskId, "--all")

    assert missing["error"]["code"] == "usage"
    assert both["error"]["code"] == "usage"
    assert exitCode == 2


async def test_redownload_restarts_completed_task(cli, engine):
    task = Task(name="a.zip", url="http://test/a.zip", packId="test", steps=[FakeStep(stepIndex=0)])
    engine.taskService.add(task)
    await waitUntil(lambda: task.status == TaskStatus.COMPLETED)

    output, exitCode = await run(cli, "redownload", task.taskId)

    assert exitCode == 0
    assert output["result"] == [task.taskId]


async def test_edit_rejects_task_without_support(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "edit", task.taskId, "--chunks", "4")

    assert exitCode == 1
    assert output["error"]["code"] == "cannotEdit"


async def test_edit_chunks_is_applied(cli, httpEngine, startServer):
    url = await startServer(buildRangeHandler(buildFileContent(1000)))
    task = await httpEngine.featureService.parse(TaskOptions(url=url))
    httpEngine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "edit", task.taskId, "--chunks", "6")

    assert exitCode == 0
    assert task.steps[0].subworkerCount == 6
    await run(cli, "remove", task.taskId, "--delete-files")
    await waitUntil(lambda: httpEngine.taskService.taskById(task.taskId) is None)
    await asyncio.sleep(0.1)


async def test_edit_blocked_folder_reports_edit_failed(cli, httpEngine, startServer, blockedFolder):
    url = await startServer(buildRangeHandler(buildFileContent(1000)))
    task = await httpEngine.featureService.parse(TaskOptions(url=url))
    httpEngine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "edit", task.taskId, "--folder", str(blockedFolder))

    assert exitCode == 1
    assert output["error"]["code"] == "editFailed"
    assert task.outputFolder != blockedFolder
    await run(cli, "remove", task.taskId, "--delete-files")
    await waitUntil(lambda: httpEngine.taskService.taskById(task.taskId) is None)
    await asyncio.sleep(0.1)


@pytest.fixture
def httpEngine(engine, httpPack):
    return engine


async def test_edit_running_task_does_not_hang(cli, engine, downloadFolder):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task)
    await waitUntil(lambda: task.status == TaskStatus.RUNNING)
    task.canEdit = True

    output, exitCode = await run(cli, "edit", task.taskId, "--chunks", "5")

    assert exitCode == 0
    assert output["result"]["taskId"] == task.taskId
    await run(cli, "remove", task.taskId)


async def test_relink_of_other_content_rejects(cli, httpEngine, startServer):
    oldUrl = await startServer(buildRangeHandler(buildFileContent(1000)))
    otherUrl = await startServer(buildRangeHandler(buildFileContent(500)))
    task = await httpEngine.featureService.parse(TaskOptions(url=oldUrl))
    httpEngine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "relink", task.taskId, otherUrl)

    assert exitCode == 1
    assert output["error"]["code"] == "relinkFailed"


async def test_categories_lists_categories(cli, engine):
    output, exitCode = await run(cli, "categories")

    assert exitCode == 0
    assert [c["categoryId"] for c in output["result"]["categories"]]
    assert output["result"]["isEnabled"] is False


async def test_status_reports_queue_and_limit(cli, oneSlot):
    first = buildHangingTask("a.zip")
    second = buildHangingTask("b.zip")
    oneSlot.taskService.add(first)
    oneSlot.taskService.add(second)
    await waitUntil(lambda: oneSlot.taskService.waitingOrder() == [second.taskId])

    output, exitCode = await run(cli, "status")

    assert exitCode == 0
    result = output["result"]
    assert result["counts"]["running"] == 1
    assert result["counts"]["waiting"] == 1
    assert result["running"] == 1
    assert result["maxConcurrent"] == 1
    assert result["waiting"] == [second.taskId]
    assert result["isSpeedLimitEnabled"] is False


async def test_seed_rejects_task_that_cannot_seed(cli, engine):
    task = buildHangingTask("a.zip")
    engine.taskService.add(task, autoStart=False)

    output, exitCode = await run(cli, "seed", task.taskId)

    assert exitCode == 1
    assert output["error"]["code"] == "cannotSeed"


async def test_add_uses_settings_chunk_count(cli, engine):
    seen = []
    original = engine.featureService.parse

    async def spy(options):
        seen.append(options.subworkerCount)
        return await original(options)

    cli._parse = spy
    cfg.set(cfg.preBlockNum, 3)

    await run(cli, "add", "http://test/a.zip")
    await run(cli, "add", "http://test/b.zip", "--chunks", "7")

    assert seen == [3, 7]