"""Where the speech ends, and whether a closing phrase was really said (#334).

Whisper decodes in windows of up to 30 s. When a recording runs just past a
window's edge, the last window holds only the sliver of silence or breath after
the final word, and Whisper fills it with a stock sign-off ("Thank you.") the
speaker never said. Its own confidence is no help: measured on such windows,
``no_speech_prob`` is 0.0 and the word probability 1.0. Two guards:

- :func:`trim_after_speech` cuts the audio after the last speech, so there is
  rarely a sliver to decode. :func:`find_tail_speech` finds that last speech. It
  listens twice, because the VAD is deaf to a quiet last word: the second listen
  amplifies whatever follows the speech already found.
- :func:`invented_tail_length` catches the rest (the margin can itself cross the
  edge). It condemns a closing phrase only when it is a stock phrase, follows a
  finished sentence, AND the window it was decoded from holds practically no
  speech. Never on its text alone: people do say "thank you".

Losing real speech is worse than an occasional invented ending, so every doubt
(no speech found, window not fully examined) keeps the audio and the text.

PURE: the VAD is injected.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from dictatem.types import SAMPLE_RATE, AudioChunk

Span = tuple[int, int]
"""A ``(start, end)`` sample range holding speech."""

SpeechDetector = Callable[[AudioChunk, float], Sequence[Span]]
"""Given samples and a speech-probability threshold, the unpadded speech spans."""

TAIL_MARGIN_S = 0.5
"""Audio kept after the last speech, so a word's soft ending is never clipped.

Measured with large-v3-turbo: at 0.3 s Whisper left out more quiet last words it
had been given in full; from 0.5 s it kept as many as with no trim at all.
"""

EXAMINED_TAIL_S = 10.0
"""Only the end of the recording matters here; keeps the extra VAD cost constant."""

FIRST_LISTEN_THRESHOLD = 0.35
SECOND_LISTEN_THRESHOLD = 0.2
"""Both below Silero's usual 0.5: mistaking a breath for speech costs little."""

_BOOST_TO_LEVEL = 0.1
_MIN_REMAINDER_S = 0.1
_MAX_BOOSTED_LISTENS = 3

MIN_SPOKEN_PHRASE_S = 0.2
"""No stock phrase can be said in less speech than this."""

_SAMPLES_PER_SEEK_FRAME = SAMPLE_RATE // 100  # Whisper's ``seek`` counts 10 ms frames

_STOCK_PHRASES = frozenset(
    {
        "you",
        "thanks",
        "thank you",
        "thank you very much",
        "thank you so much",
        "thanks for watching",
        "thank you for watching",
        "thanks for listening",
        "thank you for listening",
        "please subscribe",
        "bye",
        "bye bye",
        "music",
        "we ll be right back",
        "for more information visit www fema gov",
        "for more information visit www fema org",
    }
)
"""What Whisper is known to write for silence, as lower-case words (an apostrophe splits)."""

_SENTENCE_END = re.compile(r"[.!?…。！？][\"'”’)\]]*\s*$")


class DecodedSegment(NamedTuple):
    """One Whisper segment: its text and where its decode window started."""

    text: str
    seek_frames: int  # 10 ms frames from the start of the engine's audio


@dataclass(frozen=True)
class TailSpeech:
    """The speech found at the end of a recording.

    Positions are samples from the start of the recording; nothing is known
    about the audio before ``examined_from``.
    """

    spans: tuple[Span, ...]
    examined_from: int


def trim_after_speech(samples: AudioChunk, spans: Sequence[Span]) -> AudioChunk:
    """Cut *samples* a small margin after the last of *spans*; no spans, no cut."""
    if not spans:
        return samples
    return samples[: spans[-1][1] + round(TAIL_MARGIN_S * SAMPLE_RATE)]


def find_tail_speech(samples: AudioChunk, detect: SpeechDetector) -> TailSpeech:
    """Find the speech in the last seconds of *samples*, quiet words included."""
    examined_from = max(0, samples.size - round(EXAMINED_TAIL_S * SAMPLE_RATE))
    spans = _shifted(detect(samples[examined_from:], FIRST_LISTEN_THRESHOLD), examined_from)
    if spans:
        spans += find_quiet_speech(samples, spans[-1][1], detect)
    return TailSpeech(spans=tuple(spans), examined_from=examined_from)


def find_quiet_speech(samples: AudioChunk, after: int, detect: SpeechDetector) -> list[Span]:
    """Speech the VAD missed in *samples* from *after* on, heard by amplifying it."""
    spans: list[Span] = []
    for _ in range(_MAX_BOOSTED_LISTENS):
        remainder = samples[after:]
        if remainder.size < _MIN_REMAINDER_S * SAMPLE_RATE:
            break
        found = _shifted(detect(_boosted(remainder), SECOND_LISTEN_THRESHOLD), after)
        if not found:
            break
        spans += found
        after = found[-1][1]
    return spans


def invented_tail_length(
    segments: Sequence[DecodedSegment | tuple[str, int]], tail: TailSpeech
) -> int:
    """How many trailing *segments* are sign-offs nobody said (0 = keep all).

    The decode window is judged, not the phrase's own timestamps, which are
    unreliable for invented words. Several windows can each hold one.
    """
    decoded = [DecodedSegment(*segment) for segment in segments]
    kept = len(decoded)
    while (start := _invented_window_start(decoded[:kept], tail)) is not None:
        kept = start
    return len(decoded) - kept


def _invented_window_start(segments: list[DecodedSegment], tail: TailSpeech) -> int | None:
    """Index where the last window's segments start, if that window is invented."""
    last = len(segments)
    while last and not segments[last - 1].text.strip():
        last -= 1  # mlx-whisper can leave blank segments behind
    if not last:
        return None
    seek = segments[last - 1].seek_frames
    window_start = seek * _SAMPLES_PER_SEEK_FRAME
    if seek <= 0 or window_start < tail.examined_from:
        return None
    start = last
    while start and segments[start - 1].seek_frames == seek:
        start -= 1
    phrase = " ".join(segment.text for segment in segments[start:last]).lower()
    if " ".join(re.findall(r"\w+", phrase)) not in _STOCK_PHRASES:
        return None
    before = "".join(segment.text for segment in segments[:start])
    if not _SENTENCE_END.search(before):
        return None  # "I will call" + "you.": the window's edge split a sentence
    speech = sum(max(0, end - max(begin, window_start)) for begin, end in tail.spans)
    return start if speech < MIN_SPOKEN_PHRASE_S * SAMPLE_RATE else None


def _shifted(spans: Sequence[Span], offset: int) -> list[Span]:
    return [(start + offset, end + offset) for start, end in spans]


def _boosted(samples: AudioChunk) -> AudioChunk:
    """Amplify quiet *samples* to a level the VAD hears; never attenuates.

    Scaled by the 99th percentile, not the peak, so the click of the hotkey
    doesn't hide a quiet word.
    """
    level = float(np.percentile(np.abs(samples), 99))
    if not 0.0 < level < _BOOST_TO_LEVEL:
        return samples
    return np.clip(samples * (_BOOST_TO_LEVEL / level), -1.0, 1.0).astype(np.float32)
