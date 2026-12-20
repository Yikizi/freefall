import asyncio
from brain_host import as_brain_host
from freefall.brain.prompt import system_prompt
from freefall.commands import parse_line
from freefall.decide.fake import FakeDecider
from freefall.safety.gate import SafetyGate


def test_mac_drive_arrow_hold_instructions_match_gate(monkeypatch):
    as_brain_host(monkeypatch, "macos")
    prompt = system_prompt(platform="macos", app_client=True)
    assert "modifiers only" not in prompt and "hold up" in prompt

    async def sequence():
        gate = SafetyGate(FakeDecider({"risk": 0}), live=True, platform="macos")
        for line in ("hold up", "wait 500", "release up"):
            assert (await gate.check(parse_line(line))).action == "allow"
        assert not gate.held

    asyncio.run(sequence())
