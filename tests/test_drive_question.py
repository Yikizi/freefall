import asyncio
from unittest.mock import AsyncMock

import pytest

from freefall.config import Config
from freefall.server.session import Session
from test_brain import make


@pytest.mark.parametrize("reply", ["speech", "typed", "stop", "review"])
def test_drive_wait(reply):
    async def run():
        s = Session(Config(), ws=AsyncMock())
        s.owner = True
        s.mode = "drive"
        task = s.tasks.add("choose a profile", activate=True)
        s.current = task.id
        s.user_tasks.add(task.id)
        first = ['done "Which profile?"\n', 'say "ASK"\n'] if reply == "review" else ['say "ASK: Which profile?"\n']
        b, provider, _, _ = make(first + ['done "Selected"\n', 'say "PASS"\n'], dry_run=True)
        b.goal_review = True
        provider.plan_stream = provider.stream
        provider.end_task_thread = AsyncMock()
        provider.task_threads = provider.task_turns = 1
        events = []
        waiting = asyncio.Event()

        async def emit(kind, **data):
            if kind == "task.updated":
                events.append(data)
                if data.get("question"):
                    waiting.set()

        s.emit = emit
        s.job = asyncio.create_task(s.plan(b, task))
        try:
            await asyncio.wait_for(waiting.wait(), 2)
            assert s.describe_mcp(task)["outcome"] == "needs_input"
            assert events[-1]["state"] == "active"
            provider.end_task_thread.assert_not_awaited()
            if reply == "stop":
                await s.stop()
                assert events[-1]["state"] == "stopped"
            else:
                if reply == "speech":
                    await s.heard("Blue profile")
                else:
                    assert s.steer("Blue profile")
                await asyncio.wait_for(s.job, 2)
                assert "Blue profile" in provider.calls[len(first)]["messages"][-1].content
                assert [e["state"] for e in events][-2:] == ["active", "done"]
            assert s.question is None and all("question" not in e for e in events[-1:])
            assert all(e["task_id"] == task.id for e in events)
            provider.end_task_thread.assert_awaited_once()
        finally:
            await s.close()

    asyncio.run(run())
