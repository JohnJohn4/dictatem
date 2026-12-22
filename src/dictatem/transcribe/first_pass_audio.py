"""The audio a first pass sends to Whisper, prepared alike for both engines (#334).

Thin adapter over the Silero VAD bundled with faster-whisper (always installed:
it is the fallback engine on every platform). The decisions live in the pure
:mod:`dictatem.transcribe.trailing_speech`.

A failing VAD never costs a dictation: each step falls back to the audio it was
given. Logs carry durations and counts only, never text (S-2 / #188).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from dictatem.transcribe.trailing_speech import (
    find_tail_speech,
    invented_tail_length,
    trim_after_speech,
)
from dictatem.types import SAMPLE_RATE

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from dictatem.transcribe.trailing_speech import Span, TailSpeech
    from dictatem.types import AudioChunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FirstPassAudio:
    """*samples* for the engine, and the speech known at their end (if any)."""

    samples: AudioChunk
    tail: TailSpeech | None = None

    def spoken_segments(self, segments: Sequence[tuple[str, int]]) -> int:
        """How many leading *segments* (text, ``seek``) to keep; logs a drop."""
        dropped = invented_tail_length(segments, self.tail) if self.tail else 0
        if dropped:
            logger.info(
                "Invented sign-off dropped: %d segment(s) from a window without speech",
                dropped,
            )
        return len(segments) - dropped


def keep_speech(
    audio: AudioChunk, spans: Iterable[Mapping[str, int]]
) -> AudioChunk:
    """Concatenate the ``{"start", "end"}`` sample spans of *audio*, in order. Pure."""
    pieces = [audio[span["start"] : span["end"]] for span in spans]
    if not pieces:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(pieces).astype(np.float32, copy=False)


def speech_only(samples: AudioChunk) -> AudioChunk | None:
    """*samples* without the long pauses; ``None`` if the VAD failed."""
    try:
        from faster_whisper.vad import get_speech_timestamps  # type: ignore[import-not-found]

        return keep_speech(samples, get_speech_timestamps(samples))
    except Exception:
        logger.warning("VAD failed; using the whole recording", exc_info=True)
        return None


def without_trailing_non_speech(speech: AudioChunk) -> FirstPassAudio:
    """Cut the pause between the last word and the hotkey from *speech*.

    :func:`speech_only` can't: with Silero's defaults a final pause under 2 s
    never closes the speech span, so it survives to the end of the clip.
    """
    try:
        tail = find_tail_speech(speech, _detect)
    except Exception:
        logger.warning("Tail VAD failed; audio left untrimmed", exc_info=True)
        return FirstPassAudio(speech)
    if not tail.spans:
        return FirstPassAudio(speech)
    trimmed = trim_after_speech(speech, tail.spans)
    cut = speech.size - trimmed.size
    if cut:
        logger.info("Trailing non-speech trimmed: %.2f s", cut / SAMPLE_RATE)
    return FirstPassAudio(trimmed, tail)


def _detect(samples: AudioChunk, threshold: float) -> list[Span]:
    from faster_whisper.vad import (  # type: ignore[import-not-found]
        VadOptions,
        get_speech_timestamps,
    )

    # A short min-silence closes the last span where the speech ends; no padding
    # keeps it there.
    options = VadOptions(threshold=threshold, min_silence_duration_ms=100, speech_pad_ms=0)
    spans = get_speech_timestamps(np.ascontiguousarray(samples), options)
    return [(int(span["start"]), int(span["end"])) for span in spans]
