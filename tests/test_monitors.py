import asyncio
from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from freefall.config import Config
from freefall.server.session import Session
from freefall.server.monitors import Monitors
from freefall.types import Frame
from test_chatgpt_provider import run_memory, note, MSGS

pytest.importorskip("quickjs")


def fixture():
    s = Session(Config(), ws=AsyncMock())
    s.mode = "drive"
    s.owner = s.consent = True
    s.modes = {"drive"}
    s.current = s.tasks.add("check", activate=True).id
    s.user_tasks.add(s.current)
    s.state = {"frontmost_app": "Fixture"}
    b = s.planning = s.brain(provider="chatgpt:test", planning=True)
    b.monitor_action = AsyncMock(return_value=True)
    m = Monitors(s, b)

    def frame():
        buf = BytesIO()
        Image.new("RGB", (80, 60), (255, 0, 0)).save(buf, format="JPEG")
        s.ring.push(Frame(buf.getvalue(), 80, 60, s.clock.now()))

    frame()
    return s, b, m, frame


async def until(check):
    async with asyncio.timeout(4):
        while not check():
            await asyncio.sleep(0.01)


def test_lifecycle():
    async def run():
        s, b, m, frame = fixture()
        try:
            for name in ["a", "b"]:
                await m.call(
                    dict(
                        op="start",
                        name=name,
                        region=[10, 10, 20, 20],
                        code="state.n=(state.n||0)+1; return {actions:rgb(10,10)[0]>230?['press left']:[],report:state.n}",
                    )
                )
            assert s.monitor_count == 2
            frame()
            await until(lambda: all(j.status["actions"] for j in m.jobs.values()))
            await m.call(dict(op="pause", name="a"))
            assert s.monitor_count == 1
            prev = m.summary()
            frame()
            await until(lambda: m.summary()["b"]["actions"] > prev["b"]["actions"])
            assert m.summary()["a"] == prev["a"]
            await m.call(dict(op="resume", name="a"))
            frame()
            await until(lambda: m.summary()["a"]["actions"] > prev["a"]["actions"])
            assert int(m.summary()["a"]["report"]) > 1
            await m.call(dict(op="stop", name="b"))
            assert list(m.jobs) == ["a"]
            s.state["frontmost_app"] = "Different"
            frame()
            await until(lambda: m.jobs["a"].task.done())
            assert "foreground" in m.summary()["a"]["error"]
            await m.call(dict(op="stop_all"))
            assert not m.jobs and s.monitor_count == 0
        finally:
            await m.close()
            await s.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "code", ["while(true){}", "return {actions:['click 60 50']}", "return {actions:['press cmd+q']}", "require('fs')"]
)
def test_worker_limits(code):
    async def run():
        s, b, m, frame = fixture()
        try:
            await m.call(dict(op="start", name="x", region=[0, 0, 5, 5], code=code))
            frame()
            await until(lambda: m.jobs["x"].task.done())
            assert m.summary()["x"]["state"] in ("error", "timeout")
            b.monitor_action.assert_not_awaited()
        finally:
            await m.close()
            await s.close()

    asyncio.run(run())


def test_monitor_tool_dedup():
    async def turn(t):
        for i in [3, 4]:
            await t.from_codex.put(
                {"id": i, **note("item/tool/call", callId="c", tool="freefall_monitor", arguments={"op": "list"})}
            )
        await t.from_codex.put(note("turn/completed", turn={"id": "U", "status": "completed"}))

    async def consume(p):
        p.monitors = AsyncMock()
        p.monitors.call.return_value = {}
        assert [c async for c in p.plan_stream(MSGS)] == ["wait 50\n"]
        p.monitors.call.assert_awaited_once()
        await p.end_task_thread()

    _, t = run_memory(turn, consume)
    params = next(x["params"] for x in t.sent if x.get("method") == "thread/start")
    assert [tool["name"] for tool in params["dynamicTools"]] == ["freefall_commands", "freefall_monitor"]


def test_real_dispatch_to_mock_client():
    from freefall.server.dispatch import SessionBrain
    from freefall.safety.gate import Verdict

    async def run():
        s, b, m, frame = fixture()
        b.task = "Test"
        b._planner_turn = 1
        b.monitor_action = SessionBrain.monitor_action.__get__(b)
        b.gate.assess = AsyncMock(return_value=Verdict("allow", "fixture"))
        s.request = AsyncMock(return_value={"ok": True})
        try:
            frame()
            assert await b.monitor_action("press left", s.ring.newest(), lambda: True)
            b.gate.assess.assert_awaited_once()
            item = s.request.await_args.kwargs["cmds"][0]
            assert item["monitor_app"] == "Fixture" and item["line"] == "press left"
            assert not await b.monitor_action("click 12 12", s.ring.newest(), lambda: False)
            s.request.assert_awaited_once()
        finally:
            await m.close()
            await s.close()

    asyncio.run(run())
