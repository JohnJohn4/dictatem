"""Final Full Stop for regular dictation (#333).

Whisper often drops the closing period when the user finishes a sentence and
stops recording. :func:`ensure_final_period` appends one when the dictation
ends in a letter or digit (Unicode-aware) and leaves any other ending — ``?``,
``!``, ``:``, ``…``, a closing quote or bracket — alone.

PURE: string in, string out. The daemon applies it to regular dictation only,
as the LAST text step before paste (after Replacements), and only when
``[paste].ensure_final_period`` is on (the default — see ADR-0024's amendment).
"""

from __future__ import annotations


def ensure_final_period(text: str) -> str:
    """Return *text* with a ``.`` after its last visible character if that is alphanumeric.

    Trailing whitespace is kept and the stop goes before it (``"hi "`` ->
    ``"hi. "``). Empty or blank text is returned unchanged.
    """
    body = text.rstrip()
    if not body[-1:].isalnum():
        return text
    return body + "." + text[len(body):]
