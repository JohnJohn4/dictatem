"""Speech-aware Silence Timeout decision (#332). Pure core; numpy + stdlib only.

The Silence Timeout should fire only when the user has stopped *speaking*. The
old rule (one RMS over the whole window vs a fixed 0.01 floor) let the gaps
between words dilute quiet speech under the floor, so a close-talk lapel mic
was cut off mid-sentence while the VAD in transcription still heard speech.

The window is kept as a bounded deque of ~100 ms **frames**, each with its level
and a speech flag. Each check analyses only the audio that arrived since the
last check, so a tick costs O(new audio), never O(window) or O(recording).
The speech flags come from an injected :data:`SpeechMeter` (the Silero VAD
adapter in production). If none is given, or it raises, the frame's flag falls
back to *level >= floor*: idle only if no short frame exceeds the floor. A
meter that is still loading raises :class:`SpeechMeterNotReady`; that audio then
waits, unjudged, for the next check rather than being judged by level.
"""

from __future__ import annotations

import logging
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, NamedTuple

import numpy as np

if TYPE_CHECKING:
    from dictatem.audio.buffer import AudioBuffer
    from dictatem.types import AudioChunk

logger = logging.getLogger(__name__)

#: Given 16 kHz-style mono samples, the ``(start, end)`` sample spans holding
#: speech, relative to the array. Raises if speech can't be measured right now.
SpeechMeter = Callable[["AudioChunk"], Sequence[tuple[int, int]]]

SILENCE_FLOOR = 0.01
FRAME_MS = 100

DetectorSource = Literal["vad", "level"]


class SpeechMeterNotReady(RuntimeError):
    """The speech meter is still loading: defer the audio, don't fall back."""


class _Frame(NamedTuple):
    level: float
    is_speech: bool
    by_vad: bool


@dataclass(frozen=True)
class SilenceVerdict:
    """What the trailing window held. Counts and levels only; never content."""

    idle: bool
    window_s: float
    speech_s: float
    max_frame_level: float
    source: DetectorSource  # "vad" only if every frame in the window was VAD-judged


class SilenceDetector:
    def __init__(
        self,
        *,
        sample_rate: int,
        speech_meter: SpeechMeter | None = None,
        silence_floor: float = SILENCE_FLOOR,
        context_s: float = 1.0,
    ) -> None:
        self._sample_rate = sample_rate
        self._meter = speech_meter
        self._floor = silence_floor
        self._frame = max(1, int(sample_rate * FRAME_MS / 1000))
        self._context = int(sample_rate * context_s)
        self._session: int | None = None
        self._timeout_s: float | None = None
        self._analysed_until = 0
        self._frames: deque[_Frame] = deque()  # newest last
        self._meter_failed_logged = False

    def check(self, buffer: AudioBuffer, timeout_s: float, *, session: int) -> SilenceVerdict:
        """Analyse audio new since the last check; judge the trailing window."""
        window_frames = max(1, int(round(timeout_s * self._sample_rate / self._frame)))
        if session != self._session or timeout_s != self._timeout_s:
            self._session = session
            self._timeout_s = timeout_s
            self._analysed_until = 0
            self._frames = deque(maxlen=window_frames)
        self._analyse_new(buffer, window_frames)
        return self._verdict(window_frames)

    def _analyse_new(self, buffer: AudioBuffer, window_frames: int) -> None:
        with_context = max(0, self._analysed_until - self._context)
        samples, total = buffer.samples_from(with_context)
        if total < self._analysed_until:  # buffer flushed under us: start over
            self._analysed_until = 0
            self._frames.clear()
            with_context = 0
            samples, total = buffer.samples_from(0)
        new_frames = (total - self._analysed_until) // self._frame
        if new_frames <= 0:
            return
        # Frames older than the window can never matter: skip them unanalysed.
        skip = max(0, new_frames - window_frames)
        first = self._analysed_until + skip * self._frame
        end = self._analysed_until + new_frames * self._frame
        offset = with_context  # absolute index of samples[0]
        if skip:
            offset_trim = max(0, first - self._context) - offset
            samples = samples[offset_trim:]
            offset += offset_trim
        audio = samples[: end - offset]
        new = audio[first - offset :]
        levels = np.sqrt(np.mean(new.reshape(-1, self._frame) ** 2, axis=1))

        judged = self._speech_flags(audio, offset, first, levels)
        if judged is None:
            return  # meter still loading: leave this audio for the next check
        flags, by_vad = judged
        for level, flag in zip(levels.tolist(), flags, strict=True):
            self._frames.append(_Frame(min(float(level), 1.0), flag, by_vad))
        self._analysed_until = end

    def _speech_flags(
        self, audio: AudioChunk, offset: int, first: int, levels: np.ndarray
    ) -> tuple[list[bool], bool] | None:
        if self._meter is not None:
            try:
                spans = self._meter(audio)
            except SpeechMeterNotReady:
                return None
            except Exception:
                if not self._meter_failed_logged:
                    logger.warning(
                        "Speech detection unavailable for the Silence Timeout; "
                        "using the frame-level fallback",
                        exc_info=True,
                    )
                    self._meter_failed_logged = True
            else:
                flags = [False] * len(levels)
                for start, stop in spans:
                    lo = max(0, (start + offset - first) // self._frame)
                    hi = min(len(flags), -(-(stop + offset - first) // self._frame))
                    for i in range(lo, hi):
                        flags[i] = True
                return flags, True
        return [bool(level >= self._floor) for level in levels.tolist()], False

    def _verdict(self, window_frames: int) -> SilenceVerdict:
        frames = self._frames
        speech_frames = sum(1 for frame in frames if frame.is_speech)
        frame_s = self._frame / self._sample_rate
        return SilenceVerdict(
            idle=len(frames) >= window_frames and speech_frames == 0,
            window_s=len(frames) * frame_s,
            speech_s=speech_frames * frame_s,
            max_frame_level=max((frame.level for frame in frames), default=0.0),
            source="vad" if frames and all(frame.by_vad for frame in frames) else "level",
        )
