"""First-pass Whisper decoder settings against repetition loops (#334).

On low-SNR audio (a quiet close-talk lapel mic) Whisper can loop, ending a
dictation in "yeah yeah yeah" the speaker never said. Two decoder settings
guard the regular-dictation pass, identically on faster-whisper and
mlx-whisper (both take these kwargs):

- ``condition_on_previous_text=False``: the previous window's text is no
  longer fed back as the prompt, the path a loop propagates along.
- ``hallucination_silence_threshold``: when a segment looks hallucinated,
  silent stretches longer than this many seconds around it are skipped. It
  needs ``word_timestamps=True``, the measurable latency cost (see the #334 PR).

The Borderline confirm pass (ADR-0028) does NOT get these: it re-decodes a
one-word command clip, where a loop can't reach the paste (the Trigger Word
decision rejects it) and word timestamps would only add latency.

PURE: no engine import, so it stays importable everywhere.
"""

from __future__ import annotations

from typing import Any

HALLUCINATION_SILENCE_THRESHOLD_S = 2.0
"""Silence (s) skipped around a suspected hallucination; Whisper's suggested value."""


def first_pass_decoder_kwargs() -> dict[str, Any]:
    """The loop-guard kwargs for a regular-dictation transcribe call."""
    return {
        "condition_on_previous_text": False,
        "word_timestamps": True,
        "hallucination_silence_threshold": HALLUCINATION_SILENCE_THRESHOLD_S,
    }
