"""Wiring test: the Final Full Stop applies to regular dictation only (#333).

Drives PTT → transcription → (optional trigger) → paste through fakes. The
stop is the last text step before paste — after Replacements — and never
touches a Trigger Word, a Transform's output, or the confirm pass.
"""

from __future__ import annotations

import pytest

from dictatem.daemon import DaemonCore
from dictatem.state import Event, StateMachine
from dictatem.transcribe.lifecycle import TranscribeLifecycle
from dictatem.transcribe.replacements import Replacement
from dictatem.transform.lifecycle import TransformLifecycle
from dictatem.transform.recognizer import TriggerWordRecognizer
from dictatem.types import SegmentConfidence, Transcript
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
CONFIDENT = SegmentConfidence(avg_logprob=-0.3, no_speech_prob=0.05)
# A Borderline first pass (fuzzy near-miss of "summarise") -> confirm pass.
SOME_OF_US = Transcript("some of us", confidence=CONFIDENT, speech_duration_s=0.7)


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
    ensure_final_period: bool = True,
    replacements: list[Replacement] | None = None,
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
        replacements=replacements or [],
        ensure_final_period=ensure_final_period,
    )


def _cycle(core: DaemonCore, *, start_ms: int, end_ms: int) -> None:
    core.on_hotkey_event(Event.KEY_DOWN, now_ms=start_ms)
    core.on_hotkey_event(Event.TIMER_EXPIRED, now_ms=start_ms + 200)
    core.on_hotkey_event(Event.KEY_UP, now_ms=end_ms)
    core.drain_transcription_for_test(now_ms=end_ms)


def _set_texts(clipboard: FakeClipboardIO) -> list[str]:
    return [c[1] for c in clipboard.calls if c[0] == "set_text"]


class TestRegularDictation:
    def test_full_stop_goes_before_the_trailing_space(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        backend._result = " hello world"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["hello world. "]

    def test_question_keeps_its_question_mark(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        backend._result = " is it ready?"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["is it ready? "]

    def test_opt_out_pastes_text_as_transcribed(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend, ensure_final_period=False,
        )
        backend._result = " hello world"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["hello world "]


class TestOrderAfterReplacements:
    def test_stop_follows_a_replacement_target(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        # Applied after Replacements, so it sees the replaced ending.
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
            replacements=[Replacement(source="dot com", target="example.com")],
        )
        backend._result = "visit dot com"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["visit example.com. "]

    def test_deleted_trailing_word_leaves_no_dangling_stop(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
            replacements=[Replacement(source="um", target="")],
        )
        backend._result = "hello there um"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["hello there. "]

    def test_trailing_word_deleted_after_punctuation_adds_nothing(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
            replacements=[Replacement(source="um", target="")],
        )
        backend._result = "is it ready? um"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["is it ready? "]

    def test_text_emptied_by_replacements_gets_no_stop(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
            replacements=[Replacement(source="um", target="")],
        )
        backend._result = "um um"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert "." not in "".join(_set_texts(clipboard))


class TestOrderAfterTailTrim:
    """#334's tail-repetition trim runs first; the full stop is still last."""

    def test_trimmed_loop_tail_then_gets_the_stop(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        backend._result = " I'll send it yeah yeah yeah yeah"
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["I'll send it yeah. "]

    def test_trimmed_tail_keeps_its_own_stop_without_doubling(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        backend._result = " send it. Yeah, yeah, yeah."
        _cycle(core, start_ms=0, end_ms=1_000)
        assert _set_texts(clipboard) == ["send it. Yeah. "]


class TestTriggerWordsAndTransformsUntouched:
    def test_trigger_word_still_fires_and_output_gets_no_stop(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        backend._result = "the verbose text"
        _cycle(core, start_ms=0, end_ms=1_000)

        backend._result = "summarize"
        transform_backend.queue_result("condensed")
        _cycle(core, start_ms=2_000, end_ms=3_000)

        # The trigger fired on the (stopped) Last Paste; the Transform's output
        # is typed verbatim — no stop appended to it.
        assert transform_backend.calls == [("the verbose text. ", SUMMARIZE_PROMPT)]
        assert keystroke.typed_texts == ["condensed "]


class TestConfirmPassUntouched:
    def test_confirmed_borderline_fires_on_the_stopped_last_paste(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        _cycle(core, start_ms=0, end_ms=1_000)  # "hello world" -> "hello world. "

        backend._result = SOME_OF_US
        backend.command_result = Transcript("Summarise.", confidence=CONFIDENT)
        transform_backend.queue_result("condensed")
        _cycle(core, start_ms=2_000, end_ms=3_000)

        assert transform_backend.calls == [("hello world. ", SUMMARIZE_PROMPT)]
        assert keystroke.typed_texts == ["condensed "]

    def test_unconfirmed_borderline_pastes_nothing(
        self, backend, clipboard, keystroke, transform_backend
    ) -> None:
        core = _make_core(
            backend=backend, clipboard=clipboard, keystroke=keystroke,
            transform_backend=transform_backend,
        )
        _cycle(core, start_ms=0, end_ms=1_000)

        backend._result = SOME_OF_US
        backend.command_result = Transcript("some of us", confidence=CONFIDENT)
        _cycle(core, start_ms=2_000, end_ms=3_000)

        # Say-again: the Borderline utterance never becomes "some of us." text.
        assert _set_texts(clipboard) == ["hello world. "]
        assert keystroke.typed_texts == []
