from contextlib import nullcontext
import asyncio
from unittest.mock import patch

from test_brain import make
from freefall.server.session import Session
from freefall.config import Config


def run(script, **kwargs):
    brain, provider, backend, _ = make(script, dry_run=False, early_done_threshold=None, **kwargs)
    brain.goal_review = True
    with patch.object(brain, "acting", return_value=nullcontext()):
        res = asyncio.run(brain.run("Beat the game yourself."))
    assert "Drive execution policy" in provider.calls[0]["messages"][0].content
    return res, backend


def test_advice():
    r, b = run(
        ['answer "Try it yourself"\ndone "Gave advice"\n', 'say "RETRY"\n', 'done "Victory screen"\n', 'say "PASS"\n']
    )
    assert r.status == "done" and r.turns == 2 and r.summary == "Victory screen"


def test_comment():
    r, b = run(['say "I will try again"\n', "click 55 55\n", 'done "Win"\n', 'say "PASS"\n'])
    assert len([e for e in b.posted if e.kind == "mouse_down"]) == 1
    assert r.turns == 3


def test_question():
    r, b = run(['say "ASK: Which profile should I use?"\n', 'say "ASK"\n'])
    assert r.status == "asked" and not b.posted


def test_no_execution():
    r, b = run(['done "Finished"\n', "click 40 40\n"])
    assert r.status == "unverified" and not b.posted


def test_modes():
    s = Session(Config())
    for mode in ("guide", "drive", "background", "dry-run"):
        s.mode = mode
        b = s.brain(provider="chatgpt:test", planning=True)
        assert b.goal_review == (mode == "drive")


def test_mid_task_speech():
    from unittest.mock import AsyncMock

    async def test():
        s = Session(Config())
        s.owner = True
        s.mode = "drive"
        s.user_tasks.add(7)
        s.current = 7
        b, _, _, _ = make('done "OK"\n')
        b.goal_review = True
        s.planning = b
        s.start = AsyncMock()
        s.stop = AsyncMock()
        await s.heard("Try the other side")
        assert b.transcript == ["Try the other side"]
        s.start.assert_not_awaited()
        s.stop.assert_not_awaited()
        await s.heard("stop")
        s.stop.assert_awaited_once()
        s.owner = False
        assert not s.steer("should not be added")

    asyncio.run(test())


def test_say_and_act_in_one_turn():
    r, b = run(['say "I will try again"\nclick 55 55\n', 'done "Victory"\n', 'say "PASS"\n'])
    assert any(e.kind == "mouse_down" for e in b.posted)
    assert r.turns == 2
