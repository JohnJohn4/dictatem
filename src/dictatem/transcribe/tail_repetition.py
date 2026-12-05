"""Tail-repetition trim — collapse Whisper's repetition-loop tails (#334).

On low-SNR audio (a quiet close-talk lapel mic) Whisper can fall into a loop
and end a dictation with a run like "yeah yeah yeah yeah" the speaker never
said. This trims such a **trailing** run where the same word or short n-gram
(1-3 words) repeats **3 or more times** in a row, keeping one instance.

Deliberately narrow, so real speech survives:

- only the END of the transcript is examined, so repetition mid-text stays;
- a double ("no no", "very very") is below the threshold and stays;
- one instance is always kept, so the transcript is never emptied.

Words are compared case-insensitively with surrounding punctuation ignored, so
"Yeah, yeah. Yeah." is a run too. The FIRST instance is kept (its casing
follows the sentence) with the LAST instance's trailing punctuation, so the
transcript keeps its final full stop: "send it. Yeah, yeah, yeah." becomes
"send it. Yeah."

:func:`trim_tail_repetition` is PURE (string in, value out).
:func:`trim_tail_for_paste` is the thin seam the daemon calls on the
regular-dictation path only, right after Replacements (so Trigger Words are
never touched): it logs a trim with counts only, never words (S-2 / #188).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

MIN_REPEATS = 3
"""A run must repeat at least this many times to be a loop; doubles are speech."""

MAX_NGRAM = 3
"""The longest repeating unit considered, in words."""

_TOKEN = re.compile(r"\S+")
_EDGE_PUNCTUATION = re.compile(r"^[^\w']+|[^\w']+$")
_TRAILING_PUNCTUATION = re.compile(r"[^\w']+$")


@dataclass(frozen=True)
class TailTrim:
    """The trimmed *text*, plus what was removed (counts only, for logging).

    ``tokens_removed`` is 0 and ``ngram_len`` is 0 when nothing was trimmed.
    """

    text: str
    tokens_removed: int = 0
    ngram_len: int = 0


def trim_tail_repetition(text: str) -> TailTrim:
    """Collapse a trailing 1-3 word run repeated >= 3 times to one instance."""
    spans = [m.span() for m in _TOKEN.finditer(text)]
    words = [_normalise(text[start:end]) for start, end in spans]
    for n in range(1, MAX_NGRAM + 1):
        repeats = _trailing_repeats(words, n)
        if repeats >= MIN_REPEATS:
            run_start = spans[len(spans) - repeats * n][0]
            first_end = spans[len(spans) - repeats * n + n - 1][1]
            kept = _TRAILING_PUNCTUATION.sub("", text[run_start:first_end])
            final_punctuation = _TRAILING_PUNCTUATION.search(text[spans[-1][0] :])
            ending = final_punctuation.group() if final_punctuation else ""
            return TailTrim(
                text=text[:run_start] + kept + ending,
                tokens_removed=(repeats - 1) * n,
                ngram_len=n,
            )
    return TailTrim(text=text)


def trim_tail_for_paste(text: str) -> str:
    """Trim a repetition-loop tail from regular-dictation *text*; log counts only."""
    result = trim_tail_repetition(text)
    if result.tokens_removed:
        logger.info(
            "Tail repetition trimmed: %d token(s) removed (%d-word unit)",
            result.tokens_removed,
            result.ngram_len,
        )
    return result.text


def _trailing_repeats(words: list[str], n: int) -> int:
    """How many times the last *n* words repeat back-to-back at the end."""
    if len(words) < n:
        return 0
    unit = words[-n:]
    if not all(unit):
        return 0  # a punctuation-only token is never a repeating unit
    repeats = 1
    end = len(words) - n
    while end - n >= 0 and words[end - n : end] == unit:
        repeats += 1
        end -= n
    return repeats


def _normalise(token: str) -> str:
    return _EDGE_PUNCTUATION.sub("", token).lower()
