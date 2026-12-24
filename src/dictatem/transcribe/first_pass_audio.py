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
    TAIL_MARGIN_S,
    find_quiet_speech,
    find_tail_speech,
    invented_tail_length,
    trim_after_speech,
)
from dictatem.types import SAMPLE_RATE

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from dictatem.transcribe.trailing_speech import DecodedSegment, Span, TailSpeech
    from dictatem.types import AudioChunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FirstPassAudio:
    """What a first pass decodes, and what the VAD learned about it."""

    samples: AudioChunk
    """The audio for the engine; empty when a working VAD heard no speech."""

    speech: AudioChunk | None = None
    """The speech to detect the language on; ``None`` if it wasn't measured."""

    tail: TailSpeech | None = None

    def count_spoken(self, segments: Sequence[DecodedSegment]) -> int:
        """How many leading *segments* to keep; the rest are an invented sign-off."""
        dropped = invented_tail_length(segments, self.tail) if self.tail else 0
        if dropped:
            logger.info(
                "Invented sign-off dropped: %d segment(s) from a window without speech",
                dropped,
            )
        return len(segments) - dropped


def prepare_first_pass(
    samples: AudioChunk, *, vad_filter: bool, measure_speech: bool
) -> FirstPassAudio:
    """Ready *samples* for a first pass.

    *vad_filter* removes long pauses and everything after the last word.
    *measure_speech* runs the VAD for language detection even with the filter off.
    """
    if not (vad_filter or measure_speech):
        return FirstPassAudio(samples)
    try:
        speech = _without_long_pauses(samples)
    except Exception:
        logger.warning("VAD failed; using the whole recording", exc_info=True)
        return FirstPassAudio(samples)
    if not vad_filter:
        return FirstPassAudio(samples, speech=speech)
    try:
        tail = find_tail_speech(speech, _detect)
    except Exception:
        logger.warning("Tail VAD failed; audio left untrimmed", exc_info=True)
        return FirstPassAudio(speech, speech=speech)
    if not tail.spans:
        return FirstPassAudio(speech, speech=speech)
    trimmed = trim_after_speech(speech, tail.spans)
    if trimmed.size < speech.size:
        cut_s = (speech.size - trimmed.size) / SAMPLE_RATE
        logger.info("Trailing non-speech trimmed: %.2f s", cut_s)
    return FirstPassAudio(trimmed, speech=speech, tail=tail)


def keep_speech(
    audio: AudioChunk, spans: Iterable[Mapping[str, int]]
) -> AudioChunk:
    """Concatenate the ``{"start", "end"}`` sample spans of *audio*, in order. Pure."""
    pieces = [audio[span["start"] : span["end"]] for span in spans]
    if not pieces:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(pieces).astype(np.float32, copy=False)


def _without_long_pauses(samples: AudioChunk) -> AudioChunk:
    """*samples* without the pauses the VAD finds, quiet endings included.

    With Silero's defaults a final pause under 2 s never closes the speech span
    and so survives here; that is what the tail trim is for. After a longer
    pause the VAD can miss a quiet ending altogether, so listen again there.
    """
    from faster_whisper.vad import get_speech_timestamps  # type: ignore[import-not-found]

    spans = list(get_speech_timestamps(samples))
    if spans:
        after = int(spans[-1]["end"])
        try:
            quiet = find_quiet_speech(samples, after, _detect)
        except Exception:
            logger.warning("Quiet-ending VAD failed; skipped", exc_info=True)
            quiet = []
        if quiet:
            pad = round(TAIL_MARGIN_S * SAMPLE_RATE)
            spans.append({"start": max(after, quiet[0][0] - pad), "end": quiet[-1][1] + pad})
    return keep_speech(samples, spans)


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
