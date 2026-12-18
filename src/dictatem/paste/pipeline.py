"""Pure paste pipeline — depends only on Protocol contracts, no OS imports."""

from __future__ import annotations

import logging
import re
import time
import unicodedata
from typing import TYPE_CHECKING

from dictatem.exceptions import ClipboardContentionError, ModifiersHeldError
from dictatem.interfaces import InjectionDiagnostics
from dictatem.paste.keystroke_pacing import PHASE_GAP_S
from dictatem.paste.modifier_wait import (
    MODIFIER_WAIT_CAP_S,
    wait_for_modifiers_released,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from dictatem.interfaces import ClipboardIO, ForegroundTracker, KeystrokeSender

    # Runs ``callback`` after ``delay_s`` seconds without blocking the caller
    # (the daemon backs this with a Qt single-shot timer).
    RestoreScheduler = Callable[[float, Callable[[], None]], None]

logger = logging.getLogger(__name__)

_MAX_RETRIES = 5
_RETRY_DELAY_S = 0.010
# SendInput is asynchronous — Ctrl+V is queued, not delivered. The target
# window's message pump may not process it for tens of milliseconds. If we
# restore the saved clipboard too soon, the target reads the *old* contents
# and the paste silently fails.
_POST_PASTE_SETTLE_S = 0.100
# When the caller provides a restore scheduler, defer the clipboard restore by
# this much instead — long enough that the target has processed the async
# Ctrl+V and read our text before we put the user's clipboard back, even on
# slow or security-hooked machines where the 100 ms settle loses the race and
# pastes the OLD clipboard (#66). The synchronous settle is the fallback only.
_RESTORE_DELAY_S = 1.5


# Control characters that read as a line or word break become a single space,
# preserving the long-standing "newline -> space" behaviour. Tab is in this set
# on purpose: a *typed* Tab (Trigger Fire sends keystrokes) moves focus in a
# form or triggers shell completion, so it must never reach the target as-is.
_SPACE_CONTROLS = "\t\n\v\f\r\x85\u2028\u2029"


def _build_control_table() -> dict[int, str | None]:
    # Drop every other C0 control, DEL, and C1 control (incl. 8-bit CSI U+009B):
    # typed into a terminal these are live keystrokes/escape sequences — a lone
    # \r is Enter, ESC starts a sequence — bypassing bracketed-paste protection
    # (pre-launch review S-4 / #199).
    table: dict[int, str | None] = dict.fromkeys(
        [*range(0x00, 0x20), 0x7F, *range(0x80, 0xA0)]
    )
    for ch in _SPACE_CONTROLS:
        table[ord(ch)] = " "
    return table


_CONTROL_TABLE = _build_control_table()

# The controls that are a line break proper. With ``keep_line_breaks`` each
# becomes one LF; tab, VT and FF stay a space and every other control is still
# dropped, exactly as in the flattening table above.
_LINE_BREAK_CONTROLS = "\n\r\x85\u2028\u2029"
_LINE_BREAK_TABLE: dict[int, str | None] = {
    **_CONTROL_TABLE,
    **{ord(ch): "\n" for ch in _LINE_BREAK_CONTROLS},
}
# At most one blank line between paragraphs, whatever the model emitted.
_EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


def _normalize_keeping_line_breaks(text: str) -> str:
    text = text.replace("\r\n", "\n").translate(_LINE_BREAK_TABLE)
    text = unicodedata.normalize("NFC", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    # No trailing space: the text ends where its last line ends (for the email
    # Transform, right after "Kind regards,").
    return _EXTRA_BLANK_LINES.sub("\n\n", text).strip()


def normalize_pasted_text(text: str, *, keep_line_breaks: bool = False) -> str:
    """Return *text* as it will actually be placed on the clipboard.

    Public because the daemon snapshots the post-normalisation form into
    ``LastPaste`` so backspace counts line up with what the user sees.

    Line/word-break controls (``\\r``, ``\\n``, tab, VT, FF, NEL, U+2028/U+2029)
    become a space (``\\r\\n`` is one space); every other control character is
    removed, so neither the clipboard paste nor the typed Trigger-Fire path can
    deliver a keystroke-equivalent control code to the target.

    The result is NFC-composed (after the control strip, so a mark separated
    from its base by a removed control still composes): decomposed accents
    land as the single characters apps expect, and the Last Paste's Backspace
    Unit count matches what is on screen (#242).

    With *keep_line_breaks* (a Prompt File's ``line_breaks: true``, ADR-0033)
    line breaks survive instead: ``\\r\\n``, ``\\r``, ``\\n``, NEL and
    U+2028/U+2029 each become one ``\\n`` — the only control character in the
    result. Spaces at line edges are trimmed, runs of blank lines collapse to
    one, and no trailing space is added, so the text ends at its last visible
    character. Such text must be PASTED, never typed: :func:`paste` does that.
    """
    if keep_line_breaks:
        return _normalize_keeping_line_breaks(text)
    text = text.replace("\r\n", " ").translate(_CONTROL_TABLE)
    text = unicodedata.normalize("NFC", text)
    # faster-whisper prefixes transcribed segments with a space; strip both
    # ends so we don't paste double spaces between consecutive transcriptions.
    return text.strip() + " "


def _open_with_retry(
    clipboard: ClipboardIO, sleep: Callable[[float], None]
) -> None:
    for attempt in range(_MAX_RETRIES):
        try:
            clipboard.open()
            return
        except OSError:
            if attempt == _MAX_RETRIES - 1:
                raise ClipboardContentionError from None
            sleep(_RETRY_DELAY_S)


def _wait_for_modifier_release(
    keystroke: KeystrokeSender,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> None:
    """Block (bounded) until no modifier is held; raise if the cap expires.

    Logs only modifier names and timings — never dictated text.
    """
    result = wait_for_modifiers_released(
        keystroke.held_modifiers, clock=clock, sleep=sleep
    )
    if not result.needed:
        return
    held = ", ".join(sorted(result.initially_held))
    if result.released:
        logger.info(
            "Paste: waited %d ms for held modifier(s) [%s] to be released",
            round(result.waited_s * 1000),
            held,
        )
        return
    logger.warning(
        "Paste: modifier(s) [%s] still held after %d ms (cap %.1fs); "
        "nothing injected",
        ", ".join(sorted(result.still_held)),
        round(result.waited_s * 1000),
        MODIFIER_WAIT_CAP_S,
    )
    raise ModifiersHeldError(result.still_held, result.waited_s)


def _report_injection(keystroke: KeystrokeSender, target_id: int, kind: str) -> None:
    """Ask a diagnostics-capable sender to log its per-injection line (#269).

    Best-effort and fenced: a diagnostics failure is logged at DEBUG and can
    never reach (or abort) the paste path.
    """
    if not isinstance(keystroke, InjectionDiagnostics):
        return
    try:
        keystroke.report_injection(target_id, kind)
    except Exception:
        logger.debug("Paste diagnostics failed", exc_info=True)


def paste(
    text: str,
    *,
    clipboard: ClipboardIO,
    keystroke: KeystrokeSender,
    foreground: ForegroundTracker,
    replace_chars: int = 0,
    keep_line_breaks: bool = False,
    target_id: int | None = None,
    schedule_restore: RestoreScheduler | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    """Paste *text* into the focused window.

    When *replace_chars* is zero (regular dictation), the text is placed on
    the clipboard and Ctrl+V is sent. When *replace_chars* is positive
    (Trigger Fire), the previously-pasted text is deleted via backspaces
    and the new text is *typed* directly via ``send_text`` — bypassing the
    clipboard entirely. Typing avoids the race between the daemon's
    clipboard-restore and the target window's paste handler (see #23) and
    leaves the user's clipboard untouched as a bonus.

    *keep_line_breaks* keeps the text's line breaks (see
    :func:`normalize_pasted_text`). A Trigger Fire replacement that then
    contains a line break is not typed, because a typed newline is the Enter
    key and would send a chat message or run a shell command (#199). It is
    pasted instead: clipboard written first, then the Backspaces, a
    ``PHASE_GAP_S`` pause, and Ctrl+V (ADR-0033). The deferred restore is what
    keeps that clear of the #23 race.

    *target_id*, when given, is the foreground identity to restore focus to —
    the single source of truth for *where* this paste lands. The daemon passes
    the same value it compared for focus drift and records as the Last Paste
    (#97), so the drift decision, the restore target, and the Last Paste can
    never disagree from re-capturing the foreground at slightly different
    instants. When omitted (direct callers/tests) the foreground is captured
    here as before.

    *schedule_restore*, when given, defers the clipboard restore off-thread by
    ``_RESTORE_DELAY_S`` so the target reads our text before the user's
    clipboard is put back (#66). Without it, the restore runs synchronously
    after a short settle — the legacy path, which can lose that race on slow or
    security-hooked machines.

    Before ANY side effect (clipboard write, focus restore, keystroke), the
    pipeline waits — bounded by ``MODIFIER_WAIT_CAP_S`` — until no modifier is
    held (``keystroke.held_modifiers()``), so a still-held hotkey can't turn
    the injected Ctrl+V into Ctrl+Alt+V / Win+Ctrl+V or corrupt the typed
    Trigger Fire path (#269). If the cap expires, :class:`ModifiersHeldError`
    is raised with nothing injected, and the caller holds the dictation for
    recovery. *clock* and *sleep* drive that wait (injected for tests); it
    blocks the calling thread, which is why the cap is short.
    """
    normalized = normalize_pasted_text(text, keep_line_breaks=keep_line_breaks)
    # The typed path must never see a line break: typed, it is the Enter key.
    type_replacement = replace_chars > 0 and "\n" not in normalized
    if target_id is None:
        target_id = foreground.capture()
    logger.info(
        "Paste: captured foreground target_id=%s, text length=%d, replace_chars=%d",
        target_id,
        len(normalized),
        replace_chars,
    )

    _wait_for_modifier_release(keystroke, clock=clock, sleep=sleep)

    if type_replacement:
        # Typed-replacement path: no clipboard, no settle, no race.
        foreground.restore(target_id)
        keystroke.send_backspaces(replace_chars)
        keystroke.send_text(normalized)
        _report_injection(keystroke, target_id, "trigger-fire")
        logger.info("Paste: typed-replacement complete")
        return

    # Clipboard + Ctrl+V: regular dictation, or a Trigger Fire replacement that
    # keeps line breaks. The clipboard is written BEFORE any Backspace, so a
    # clipboard failure leaves the Last Paste on screen untouched.
    saved = clipboard.save()
    _open_with_retry(clipboard, sleep)
    clipboard.set_text(normalized)
    clipboard.close()
    logger.info("Paste: clipboard set, restoring foreground and sending Ctrl+V")
    foreground.restore(target_id)
    if replace_chars > 0:
        keystroke.send_backspaces(replace_chars)
        # Same gap the typed path leaves, so the target has finished deleting
        # before Ctrl+V arrives (#275).
        sleep(PHASE_GAP_S)
    keystroke.send_paste()
    _report_injection(
        keystroke, target_id, "trigger-fire-paste" if replace_chars > 0 else "paste"
    )

    def _restore() -> None:
        # restore() can race the target window's Ctrl+V handler — both call
        # OpenClipboard. Swallow the resulting Access-denied; losing the race
        # is the correct outcome (target reads the new text we just put on the
        # clipboard). Retrying would put the old text back before the target
        # reads it. See #23.
        try:
            clipboard.restore(saved)
        except OSError as exc:
            logger.warning(
                "Clipboard restore lost race with target's paste handler "
                "(%s); user's original clipboard not restored",
                exc,
            )

    if schedule_restore is None:
        # Legacy fallback (tests/headless): restore synchronously after a short
        # settle. Can lose the race on slow/secured machines — see #66.
        time.sleep(_POST_PASTE_SETTLE_S)
        logger.info("Paste: complete")
        _restore()
    else:
        # Defer the restore so the target reads our text first (#66).
        schedule_restore(_RESTORE_DELAY_S, _restore)
        logger.info("Paste: sent; clipboard restore deferred %.1fs", _RESTORE_DELAY_S)
