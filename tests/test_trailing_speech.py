"""Pure trailing-audio decisions behind the invented sign-off fix (#334)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pytest

from dictatem.transcribe.trailing_speech import (
    TailSpeech,
    find_tail_speech,
    invented_tail_length,
    trim_after_speech,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

SR = 16_000


def _seconds(s: float) -> int:
    return round(s * SR)


# -- trim_after_speech ---------------------------------------------------------


def test_trailing_non_speech_is_cut_leaving_a_margin() -> None:
    samples = np.arange(_seconds(5), dtype=np.float32)

    trimmed = trim_after_speech(samples, [(0, _seconds(1)), (_seconds(2), _seconds(3))])

    assert _seconds(3.2) <= trimmed.size <= _seconds(3.5)
    assert np.array_equal(trimmed, samples[: trimmed.size])


def test_speech_up_to_the_end_is_not_cut() -> None:
    samples = np.ones(_seconds(3), dtype=np.float32)

    assert trim_after_speech(samples, [(0, _seconds(2.9))]).size == samples.size


def test_no_speech_found_means_no_cut() -> None:
    samples = np.ones(_seconds(3), dtype=np.float32)

    assert trim_after_speech(samples, []).size == samples.size


# -- find_tail_speech ----------------------------------------------------------


def _level_detector(floor: float):  # noqa: ANN202
    """A VAD that, like Silero, is deaf to audio under a level."""

    def detect(samples: np.ndarray, threshold: float) -> Sequence[tuple[int, int]]:
        loud = np.flatnonzero(np.abs(samples) >= floor)
        return [(int(loud[0]), int(loud[-1]) + 1)] if loud.size else []

    return detect


def test_a_quiet_last_word_after_a_pause_is_still_found() -> None:
    samples = np.zeros(_seconds(5), dtype=np.float32)
    samples[: _seconds(2)] = 0.3
    samples[_seconds(3) : _seconds(3.5)] = 0.002  # far below the first listen

    tail = find_tail_speech(samples, _level_detector(0.05))

    assert tail.spans[-1] == (_seconds(3), _seconds(3.5))


def test_digital_silence_after_speech_is_not_speech() -> None:
    samples = np.zeros(_seconds(4), dtype=np.float32)
    samples[: _seconds(2)] = 0.3

    tail = find_tail_speech(samples, _level_detector(0.05))

    assert tail.spans == ((0, _seconds(2)),)


def test_a_long_recording_reports_speech_at_its_real_position() -> None:
    samples = np.zeros(_seconds(60), dtype=np.float32)
    samples[_seconds(57) : _seconds(58)] = 0.3

    tail = find_tail_speech(samples, _level_detector(0.05))

    assert tail.spans == ((_seconds(57), _seconds(58)),)
    assert 0 < tail.examined_from < _seconds(57)


# -- invented_tail_length ------------------------------------------------------

# Speech ends at 29.9 s of a 30.2 s clip; the second window starts at 30.0 s.
SPOKEN_TO_29_9 = TailSpeech(
    spans=((_seconds(22), _seconds(29.9)),), examined_from=_seconds(20)
)


def test_a_sign_off_from_a_window_without_speech_is_invented() -> None:
    segments = [(" The final draft.", 0), (" Thank you.", 3000)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 1


def test_a_stock_phrase_with_an_apostrophe_is_recognised() -> None:
    segments = [(" The final draft.", 0), (" We'll be right back.", 3000)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 1


def test_a_sign_off_split_over_two_segments_is_dropped_whole() -> None:
    segments = [(" The final draft.", 0), (" Thank", 3000), (" you.", 3000)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 2


def test_a_spoken_sign_off_in_its_own_window_is_kept() -> None:
    tail = TailSpeech(
        spans=((_seconds(22), _seconds(29)), (_seconds(30.5), _seconds(30.9))),
        examined_from=_seconds(20),
    )

    assert invented_tail_length([(" Draft.", 0), (" Thank you.", 3000)], tail) == 0


def test_a_sign_off_decoded_with_the_speech_before_it_is_kept() -> None:
    segments = [(" The final draft.", 0), (" Thank you.", 0)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 0


@pytest.mark.parametrize("text", [" Send it Friday.", " Thank you, Sam.", " Yes.", ""])
def test_anything_but_a_stock_phrase_is_kept(text: str) -> None:
    assert invented_tail_length([(" Draft.", 0), (text, 3000)], SPOKEN_TO_29_9) == 0


def test_a_word_that_finishes_the_sentence_before_it_is_kept() -> None:
    segments = [(" I will call", 0), (" you.", 3000)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 0


def test_sign_offs_from_two_empty_windows_are_both_dropped() -> None:
    segments = [(" Draft.", 0), (" Thank you.", 3000), (" Thank you.", 3004)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 2


def test_the_only_window_is_never_dropped() -> None:
    silent = TailSpeech(spans=(), examined_from=0)

    assert invented_tail_length([(" Thank you.", 0)], silent) == 0


def test_a_window_reaching_back_before_the_examined_audio_is_kept() -> None:
    tail = TailSpeech(spans=(), examined_from=_seconds(40))

    assert invented_tail_length([(" Draft.", 0), (" Thank you.", 3000)], tail) == 0


def test_a_blank_segment_alone_drops_nothing() -> None:
    segments = [(" Draft.", 0), ("", 3000)]

    assert invented_tail_length(segments, SPOKEN_TO_29_9) == 0


def test_no_segments_is_nothing_to_drop() -> None:
    assert invented_tail_length([], SPOKEN_TO_29_9) == 0
