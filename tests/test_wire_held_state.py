"""Remote held-input report is not a list of keyboard keys."""

from types import SimpleNamespace

import pytest

from freefall.act.events import release_all
from freefall.clock import SessionClock
from freefall.server.dispatch import WireSink


@pytest.mark.parametrize("button", ["left", "right", "middle"])
def test_wire_held_mouse_is_not_a_keyboard_key(button):
    s = SimpleNamespace(clock=SessionClock(), state={"held": ["shift", "mouse_" + button]})
    sink = WireSink(s)
    sink.sync_reported_held()
    assert sink.held.keys == ["shift"]
    assert sink.held.button == button
    events = release_all(sink.held)
    assert [(e.kind, e.button if e.kind == "mouse_up" else e.key) for e in events] == [
        ("mouse_up", button),
        ("key_up", "shift"),
    ]
    assert not sink.held.keys and sink.held.button is None


def test_wire_held_normalizes_aliases_ignores_unknown_and_clears():
    s = SimpleNamespace(clock=SessionClock(), state={"held": ["ctrl", "control", "unknown", "mouse_left"]})
    sink = WireSink(s)
    sink.sync_reported_held()
    assert sink.held.keys == ["control"]
    assert sink.held.button == "left"
    s.state["held"] = []
    sink.sync_reported_held()
    assert sink.held.describe() == "none"


def test_new_brain_can_release_reported_mouse_button():
    from freefall.config import Config
    from freefall.server.session import Session

    session = Session(Config())
    try:
        session.state = {"held": ["mouse_left"]}
        brain = session.brain(provider="fake:demo")
        events = release_all(brain.executor.held)
        assert [(event.kind, event.button) for event in events] == [("mouse_up", "left")]
    finally:
        session.tasks.close()
