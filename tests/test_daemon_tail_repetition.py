"""Wiring test: the tail-repetition trim (#334) runs on regular dictation only.

Drives PTT -> transcription -> (optional trigger) -> paste through fakes: a
Whisper loop tail ("yeah yeah yeah") is collapsed before the paste, AFTER
Replacements, while the Trigger Word path and Transform output are untouched.
"""

from __future__ import annotations

import pytest

from dictatem.daemon import DaemonCore
from dictatem.state import Event, StateMachine
from dictatem.transcribe.lifecycle import TranscribeLifecycle
from dictatem.transcribe.replacements import Replacement
from dictatem.transform.lifecycle import TransformLifecycle
from dictatem.transform.recognizer import TriggerWordRecognizer
from tests.fakes import (
    FakeAudioCapture,
    FakeClipboardIO,
    FakeForegroundTracker,
    FakeKeystrokeSender,
    FakeOverlayRenderer,
    FakeTranscriberBackend,
    FakeTransformBackend,
    FakeTrayRenderer,
)

SUMMARIZE_PROMPT = "SYSTEM: summarize this text."
ALIASES = {"summarize": SUMMARIZE_PROMPT, "summarise": SUMMARIZE_PROMPT}


@pytest.fixture
def backend() -> FakeTranscriberBackend:
    return FakeTranscriberBackend(result="hello world")


@pytest.fixture
def clipboard() -> FakeClipboardIO:
    return FakeClipboardIO()


@pytest.fixture
def keystroke() -> FakeKeystrokeSender:
    return FakeKeystrokeSender()


@pytest.fixture
def transform_backend() -> FakeTransformBackend:
    return FakeTransformBackend()


def _make_core(
    *,
    backend: FakeTranscriberBackend,
    clipboard: FakeClipboardIO,
    keystroke: FakeKeystrokeSender,
    transform_backend: FakeTransformBackend,
    replacements: list[Replacement],
) -> DaemonCore:
    return DaemonCore(
        state_machine=StateMachine(tap_threshold_ms=200),
        audio_capture=FakeAudioCapture(duration_s=1.0),
        lifecycle=TranscribeLifecycle(backend=backend, clock=lambda: 0.0),
        overlay=FakeOverlayRenderer(),
        tray=FakeTrayRenderer(),
        clipboard=clipboard,
        keystroke=keystroke,
        foreground=FakeForegroundTracker(target_id=42),
        transform_lifecycle=TransformLifecycle(backend=transform_backend),
        trigger_recognizer=TriggerWordRecognizer(ALIASES),
        transform_enabled=True,
        last_paste_ttl_s=300.0,
        replacements=replacements,
    )


def _cycle(core: DaemonCore, *, start_ms: int, end_ms: int) -> None:
    core.on_hotkey_event(Event.KEY_DOWN, now_ms=start_ms)
    core.on_hotkey_event(Event.TIMER_EXPIRED, now_ms=start_ms + 200)
    core.on_hotkey_event(Event.KEY_UP, now_ms=end_ms)
    core.drain_transcription_for_test(now_ms=end_ms)


def _set_texts(clipboard: FakeClipboardIO) -> list[str]:
    return [c[1] for c in clipboard.calls if c[0] == "set_text"]


class TestTailTrimOnRegularDictation:
    def test_a_loop_tail_is_collapsed_before_paste(
        self,
        backend: FakeTranscriberBackend,
        clipboard: FakeClipboardIO,
        keystroke: FakeKeystrokeSender,
        transform_backend: FakeTransformBackend,
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend, replacements=[],
        )
        backend._result = "I'll send it yeah yeah yeah yeah"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["I'll send it yeah "]

    def test_the_trim_runs_after_replacements(
        self,
        backend: FakeTranscriberBackend,
        clipboard: FakeClipboardIO,
        keystroke: FakeKeystrokeSender,
        transform_backend: FakeTransformBackend,
    ) -> None:
        # The rule turns two "ok"s into "yeah", making a 3x tail only AFTER
        # Replacements: it is trimmed, so the trim sees the replaced text.
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
            replacements=[Replacement(source="ok", target="yeah")],
        )
        backend._result = "fine ok ok yeah"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["fine yeah "]


class TestTailTrimLeavesTheTriggerPathAlone:
    def test_transform_output_is_not_trimmed(
        self,
        backend: FakeTranscriberBackend,
        clipboard: FakeClipboardIO,
        keystroke: FakeKeystrokeSender,
        transform_backend: FakeTransformBackend,
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend, replacements=[],
        )
        backend._result = "the verbose text"
        _cycle(core, start_ms=0, end_ms=1_000)
        backend._result = "summarize"
        transform_backend.queue_result("go go go")
        _cycle(core, start_ms=2_000, end_ms=3_000)

        # The Trigger Word fired as before, and its output is typed verbatim.
        assert transform_backend.calls == [("the verbose text ", SUMMARIZE_PROMPT)]
        assert keystroke.typed_texts == ["go go go "]
