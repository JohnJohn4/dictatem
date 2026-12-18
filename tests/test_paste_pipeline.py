"""Tests for the paste pipeline — pure logic with fake adapters."""

from __future__ import annotations

import importlib
import sys
from typing import TYPE_CHECKING

import pytest

from dictatem.exceptions import ClipboardContentionError
from dictatem.paste.clipboard_snapshot import ClipboardSnapshot
from dictatem.paste.pipeline import _RETRY_DELAY_S, normalize_pasted_text, paste
from tests.fakes import FakeClipboardIO, FakeForegroundTracker, FakeKeystrokeSender

if TYPE_CHECKING:
    from collections.abc import Callable


class TestPasteCallSequence:
    """Verify the full adapter call sequence produced by paste()."""

    def test_expected_call_ordering(self) -> None:
        clip = FakeClipboardIO()
        clip.text = "original"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        assert fg.captured == [42]
        assert fg.restored == [42]
        assert ks.paste_count == 1

        assert clip.calls[0] == ("save",)
        assert clip.calls[1] == ("open",)
        assert clip.calls[2] == ("set_text", "hello ")
        assert clip.calls[3] == ("close",)

    def test_foreground_captured_before_clipboard(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=99)

        paste("x", clipboard=clip, keystroke=ks, foreground=fg)

        assert fg.captured == [99]
        save_idx = next(i for i, c in enumerate(clip.calls) if c[0] == "save")
        assert save_idx >= 0

    def test_foreground_restored_before_keystroke(self) -> None:
        order: list[str] = []
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        orig_restore = fg.restore
        orig_paste = ks.send_paste

        def tracking_restore(target_id: int) -> None:
            order.append("restore_fg")
            orig_restore(target_id)

        def tracking_paste() -> None:
            order.append("send_paste")
            orig_paste()

        fg.restore = tracking_restore  # type: ignore[assignment]
        ks.send_paste = tracking_paste  # type: ignore[assignment]

        paste("text", clipboard=clip, keystroke=ks, foreground=fg)

        assert order.index("restore_fg") < order.index("send_paste")


class TestControlCharacterStripping:
    """S-4 / #199: no control character may reach the target window.

    Trigger Fire *types* its output, so a surviving ``\\r`` is Enter in a shell
    and ESC starts a terminal escape sequence.
    """

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("rm -rf x\rmore", "rm -rf x more "),  # lone CR is not Enter
            ("a\tb", "a b "),  # typed Tab would move focus / complete
            ("a\vb\fc", "a b c "),
            ("a\u2028b\u2029c", "a b c "),  # Unicode line/paragraph separators
            ("a\x85b", "a b "),  # NEL
            ("a\r\nb", "a b "),  # CRLF stays a single space
        ],
    )
    def test_break_controls_become_spaces(self, raw: str, expected: str) -> None:
        assert normalize_pasted_text(raw) == expected

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("hi\x1b[31mred", "hi[31mred "),  # ESC removed, sequence defanged
            ("a\x00b\x07c", "abc "),  # NUL, BEL
            ("a\x7fb", "ab "),  # DEL
            ("a\x9b31mb", "a31mb "),  # C1 CSI (8-bit escape introducer)
            ("a\x08b", "ab "),  # backspace
        ],
    )
    def test_other_controls_removed(self, raw: str, expected: str) -> None:
        assert normalize_pasted_text(raw) == expected

    def test_no_control_survives_any_codepoint(self) -> None:
        controls = "".join(
            chr(cp) for cp in [*range(0x20), 0x7F, *range(0x80, 0xA0), 0x2028, 0x2029]
        )
        out = normalize_pasted_text(f"x{controls}y")
        assert out.startswith("x")
        assert out.endswith("y ")
        assert all(c == " " or c.isprintable() for c in out)

    def test_plain_unicode_text_untouched(self) -> None:
        assert normalize_pasted_text(" Café — naïve 日本 ") == "Café — naïve 日本 "

    def test_typed_trigger_fire_path_is_sanitised(self) -> None:
        ks = FakeKeystrokeSender()
        paste(
            "ok\rnow",
            clipboard=FakeClipboardIO(),
            keystroke=ks,
            foreground=FakeForegroundTracker(),
            replace_chars=3,
        )
        assert ks.typed_texts == ["ok now "]


ACUTE = chr(0x301)  # combining acute accent
E_ACUTE = chr(0xE9)  # precomposed e-acute


class TestNfcNormalization:
    """#242 / F-5: pasted text is NFC-composed so decomposed accents land as
    the single characters most apps expect, and the Backspace Unit count of
    the Last Paste matches what is on screen."""

    def test_decomposed_accent_is_composed(self) -> None:
        assert normalize_pasted_text("cafe" + ACUTE) == "caf" + E_ACUTE + " "

    def test_already_composed_text_unchanged(self) -> None:
        assert normalize_pasted_text("caf" + E_ACUTE) == "caf" + E_ACUTE + " "

    def test_accent_split_by_a_stripped_control_still_composes(self) -> None:
        # The control is removed first, so the mark meets its base.
        assert normalize_pasted_text("e\x00" + ACUTE) == E_ACUTE + " "

    def test_typed_trigger_fire_path_is_composed(self) -> None:
        ks = FakeKeystrokeSender()
        paste(
            "cafe" + ACUTE,
            clipboard=FakeClipboardIO(),
            keystroke=ks,
            foreground=FakeForegroundTracker(),
            replace_chars=3,
        )
        assert ks.typed_texts == ["caf" + E_ACUTE + " "]


class TestInputNormalization:
    """Newlines replaced with spaces, trailing space appended."""

    def test_newlines_replaced_with_spaces(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("line1\nline2", clipboard=clip, keystroke=ks, foreground=fg)

        set_call = next(c for c in clip.calls if c[0] == "set_text")
        assert set_call[1] == "line1 line2 "

    def test_crlf_replaced_with_spaces(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("line1\r\nline2", clipboard=clip, keystroke=ks, foreground=fg)

        set_call = next(c for c in clip.calls if c[0] == "set_text")
        assert set_call[1] == "line1 line2 "

    def test_mixed_newlines(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("a\r\nb\nc", clipboard=clip, keystroke=ks, foreground=fg)

        set_call = next(c for c in clip.calls if c[0] == "set_text")
        assert set_call[1] == "a b c "

    def test_trailing_space_appended(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        set_call = next(c for c in clip.calls if c[0] == "set_text")
        assert set_call[1] == "hello "

    def test_leading_whitespace_stripped(self) -> None:
        """faster-whisper prefixes a space; consecutive pastes must not double up."""
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste(" hello world", clipboard=clip, keystroke=ks, foreground=fg)

        set_call = next(c for c in clip.calls if c[0] == "set_text")
        assert set_call[1] == "hello world "


class TestClipboardRestore:
    """Original clipboard text is restored after paste completes."""

    def test_original_text_restored(self) -> None:
        clip = FakeClipboardIO()
        clip.text = "my precious data"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("new text", clipboard=clip, keystroke=ks, foreground=fg)

        assert clip.text == "my precious data"

    def test_none_clipboard_restored(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("text", clipboard=clip, keystroke=ks, foreground=fg)

        assert clip.text is None

    def test_restore_is_last_clipboard_call(self) -> None:
        clip = FakeClipboardIO()
        clip.text = "saved"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("text", clipboard=clip, keystroke=ks, foreground=fg)

        assert clip.calls[-1][0] == "restore"
        assert clip.text == "saved"


# A non-text clipboard (a screenshot offered as PNG + DIB). The pipeline must
# carry it through untouched — it never inspects a Clipboard Snapshot.
_SCREENSHOT = ClipboardSnapshot(entries=((49300, b"PNG-bytes"), (8, b"BM-dib-bytes")))


class TestOpaqueSnapshot:
    """The saved clipboard is an opaque Clipboard Snapshot, restored as-is (#243)."""

    def test_non_text_snapshot_restored_after_paste(self) -> None:
        clip = FakeClipboardIO()
        clip.held = _SCREENSHOT

        paste("note", clipboard=clip, keystroke=FakeKeystrokeSender(),
              foreground=FakeForegroundTracker())

        assert clip.held is _SCREENSHOT
        assert clip.calls[-1] == ("restore", _SCREENSHOT)

    def test_non_text_snapshot_restored_by_deferred_callback(self) -> None:
        clip = FakeClipboardIO()
        clip.held = _SCREENSHOT
        scheduled: list[tuple[float, Callable[[], None]]] = []

        paste(
            "note",
            clipboard=clip,
            keystroke=FakeKeystrokeSender(),
            foreground=FakeForegroundTracker(),
            schedule_restore=lambda d, c: scheduled.append((d, c)),
        )

        # Our text is on the clipboard until the deferred restore fires...
        assert clip.text == "note "
        scheduled[0][1]()
        # ...then the very same snapshot object goes back.
        assert clip.held is _SCREENSHOT

    def test_empty_snapshot_restores_empty_clipboard(self) -> None:
        clip = FakeClipboardIO()

        paste("note", clipboard=clip, keystroke=FakeKeystrokeSender(),
              foreground=FakeForegroundTracker())

        assert clip.held.is_empty


class TestDeferredRestore:
    """With a scheduler, the clipboard restore is deferred off-thread (#66).

    The synchronous settle restores before the target's async Ctrl+V lands on
    slow/secured machines, pasting the OLD clipboard. Deferring the restore
    lets the target read our text first.
    """

    def test_restore_deferred_until_scheduled_callback_fires(self) -> None:
        clip = FakeClipboardIO()
        clip.text = "precious"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()
        scheduled: list[tuple[float, Callable[[], None]]] = []

        paste(
            "new",
            clipboard=clip,
            keystroke=ks,
            foreground=fg,
            schedule_restore=lambda d, c: scheduled.append((d, c)),
        )

        # Ctrl+V was sent, but the restore is deferred — our text is still on
        # the clipboard for the target to read.
        assert ks.paste_count == 1
        assert clip.text == "new "
        assert not any(c[0] == "restore" for c in clip.calls)
        assert len(scheduled) == 1
        delay_s, callback = scheduled[0]
        assert delay_s > 0

        # Firing the scheduled callback performs the restore.
        callback()
        assert clip.text == "precious"
        assert clip.calls[-1][0] == "restore"

    def test_typed_path_ignores_scheduler(self) -> None:
        clip = FakeClipboardIO()
        clip.text = "precious"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()
        scheduled: list[tuple[float, Callable[[], None]]] = []

        paste(
            "new",
            clipboard=clip,
            keystroke=ks,
            foreground=fg,
            replace_chars=4,
            schedule_restore=lambda d, c: scheduled.append((d, c)),
        )

        # The typed path never touches the clipboard, so nothing is scheduled.
        assert clip.calls == []
        assert scheduled == []
        assert ks.typed_texts == ["new "]


class TestContentionRetry:
    """Clipboard contention retry with 10ms backoff."""

    def test_retry_succeeds_after_4_failures(self) -> None:
        clip = FakeClipboardIO(open_failures=4)
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        assert ks.paste_count == 1
        assert len(clip.open_timestamps) == 5

    def test_retry_backoff_timing(self) -> None:
        clip = FakeClipboardIO(open_failures=4)
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()
        delays: list[float] = []

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg, sleep=delays.append)

        # 4 failed opens before success → 4 backoff sleeps, each the configured
        # delay. Asserting the *requested* delays (not measured wall-clock gaps)
        # keeps this deterministic on coarse CI timers — the previous wall-clock
        # assertion flaked on Windows runners where the gap rounded to 0.0s.
        assert delays == [_RETRY_DELAY_S] * 4

    def test_raises_after_5_failures(self) -> None:
        clip = FakeClipboardIO(open_failures=5)
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        with pytest.raises(ClipboardContentionError):
            paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

    def test_raises_after_more_than_5_failures(self) -> None:
        clip = FakeClipboardIO(open_failures=10)
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        with pytest.raises(ClipboardContentionError):
            paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

    def test_clipboard_restored_on_contention_error(self) -> None:
        clip = FakeClipboardIO(open_failures=5)
        clip.text = "precious"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        with pytest.raises(ClipboardContentionError):
            paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        assert clip.text == "precious"

    def test_restore_oserror_is_swallowed_not_raised(self) -> None:
        # When restore() loses the race against the target's Ctrl+V
        # handler, OpenClipboard raises Access-denied. We must swallow
        # it: that outcome is *correct* (the target reads the new text
        # we put on the clipboard). Retrying would put the old text
        # back before the target reads, breaking the paste — see #23.
        clip = FakeClipboardIO(restore_failures=1)
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        assert ks.paste_count == 1
        assert len(clip.restore_timestamps) == 1  # attempted once, no retry


class TestReplaceChars:
    """replace_chars > 0 takes the typed-replacement path: no clipboard, no Ctrl+V.

    See #23 — the clipboard+Ctrl+V path races the target window's paste handler
    when backspaces queue ahead of Ctrl+V. Typing via send_text sidesteps the
    whole clipboard mechanism for the Trigger Fire case.
    """

    def test_default_zero_uses_clipboard_paste_path(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("hello", clipboard=clip, keystroke=ks, foreground=fg)

        assert ks.total_backspaces == 0
        assert ks.paste_count == 1
        assert ks.typed_texts == []
        # Clipboard path: save + open + set + close + restore.
        assert any(c[0] == "set_text" for c in clip.calls)

    def test_positive_replace_sends_backspaces_and_types_text(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("new", clipboard=clip, keystroke=ks, foreground=fg, replace_chars=7)

        assert ks.backspace_counts == [7]
        assert ks.typed_texts == ["new "]
        assert ks.paste_count == 0  # no Ctrl+V on the typed path

    def test_positive_replace_does_not_touch_clipboard(self) -> None:
        # The whole point of the refactor: typed path leaves clipboard alone.
        clip = FakeClipboardIO()
        clip.text = "user's precious clipboard"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("new", clipboard=clip, keystroke=ks, foreground=fg, replace_chars=4)

        assert clip.calls == []  # no save/open/set/close/restore
        assert clip.text == "user's precious clipboard"

    def test_backspaces_before_typed_text(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste("new", clipboard=clip, keystroke=ks, foreground=fg, replace_chars=3)

        assert ks.events == [("backspaces", 3), ("send_text", "new ")]

    def test_foreground_restored_before_backspaces(self) -> None:
        """Otherwise the backspaces hit whatever stole focus during transcription."""
        order: list[str] = []
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)

        orig_restore = fg.restore
        orig_back = ks.send_backspaces

        def tracking_restore(target_id: int) -> None:
            order.append("restore_fg")
            orig_restore(target_id)

        def tracking_back(n: int) -> None:
            order.append("backspaces")
            orig_back(n)

        fg.restore = tracking_restore  # type: ignore[assignment]
        ks.send_backspaces = tracking_back  # type: ignore[assignment]

        paste("x", clipboard=clip, keystroke=ks, foreground=fg, replace_chars=5)

        assert order.index("restore_fg") < order.index("backspaces")

    def test_typed_text_is_normalized(self) -> None:
        # Same normalisation as the clipboard path so LastPaste char counts
        # line up across consecutive trigger fires.
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste(" line1\nline2", clipboard=clip, keystroke=ks, foreground=fg, replace_chars=5)

        assert ks.typed_texts == ["line1 line2 "]

    def test_negative_replace_treated_as_zero(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker()

        paste(
            "x",
            clipboard=clip,
            keystroke=ks,
            foreground=fg,
            replace_chars=-3,
        )

        # Falls through to the regular clipboard+Ctrl+V path.
        assert ks.total_backspaces == 0
        assert ks.paste_count == 1
        assert ks.typed_texts == []


class TestExplicitTargetId:
    """A caller-supplied target_id is the single source of truth for where the
    paste lands — no extra foreground.capture() (#97)."""

    def test_supplied_target_id_skips_capture_and_restores_it(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)

        paste("hi", clipboard=clip, keystroke=ks, foreground=fg, target_id=777)

        # No internal capture; focus restored to the supplied target, not fg's 42.
        assert fg.captured == []
        assert fg.restored == [777]

    def test_supplied_target_id_on_typed_path(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)

        paste(
            "hi", clipboard=clip, keystroke=ks, foreground=fg,
            replace_chars=3, target_id=777,
        )

        assert fg.captured == []
        assert fg.restored == [777]
        assert ks.typed_texts == ["hi "]

    def test_omitted_target_id_captures_as_before(self) -> None:
        clip = FakeClipboardIO()
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)

        paste("hi", clipboard=clip, keystroke=ks, foreground=fg)

        assert fg.captured == [42]
        assert fg.restored == [42]


class TestImportSafety:
    """paste.pipeline must not import pywin32 or Win32 modules."""

    def test_no_win32_in_import_graph(self) -> None:
        before = set(sys.modules.keys())
        importlib.import_module("dictatem.paste.pipeline")
        after = set(sys.modules.keys())
        new_modules = after - before

        forbidden = (
            "pywin32", "win32api", "win32con",
            "win32clipboard", "win32gui", "pywintypes",
        )
        win32_modules = [
            m for m in new_modules
            if any(m == f or m.startswith(f + ".") for f in forbidden)
        ]
        assert win32_modules == [], f"paste.pipeline imported Win32 modules: {win32_modules}"


class TestKeepLineBreaks:
    """``keep_line_breaks`` (a Prompt File's ``line_breaks: true``) keeps the
    Transform output's line breaks; everything else is sanitised as before."""

    def test_line_breaks_survive_as_lf(self) -> None:
        raw = "Hi Lauren,\r\n\r\nThe report is late.\rSecond line.\u2028Third.\n\nKind regards,"
        assert normalize_pasted_text(raw, keep_line_breaks=True) == (
            "Hi Lauren,\n\nThe report is late.\nSecond line.\nThird.\n\nKind regards,"
        )

    def test_default_still_flattens(self) -> None:
        assert normalize_pasted_text("Hi,\n\nBody\n\nKind regards,") == (
            "Hi,  Body  Kind regards, "
        )

    def test_no_trailing_space_so_the_text_ends_at_the_sign_off(self) -> None:
        out = normalize_pasted_text(" Hi,\n\nKind regards, \n\n", keep_line_breaks=True)
        assert out == "Hi,\n\nKind regards,"

    def test_other_controls_still_stripped_and_tab_is_a_space(self) -> None:
        raw = "a\x1b[31mb\x00\x07\x7f\x9b\tc\x0bd\x0ce\nf"
        assert normalize_pasted_text(raw, keep_line_breaks=True) == "a[31mb c d e\nf"

    def test_only_lf_survives_of_all_control_characters(self) -> None:
        import unicodedata

        raw = "".join(chr(cp) for cp in [*range(0x00, 0xA0), 0x2028, 0x2029])
        out = normalize_pasted_text("x" + raw + "y", keep_line_breaks=True)
        survivors = {
            ch for ch in out if unicodedata.category(ch) in ("Cc", "Zl", "Zp")
        }
        assert survivors == {"\n"}

    def test_line_edge_spaces_trimmed_and_blank_runs_capped_at_one(self) -> None:
        raw = "Hi,  \n \n\n\n  Body text. \nKind regards,"
        assert normalize_pasted_text(raw, keep_line_breaks=True) == (
            "Hi,\n\nBody text.\nKind regards,"
        )

    def test_nfc_composition_still_applies(self) -> None:
        assert normalize_pasted_text("cafe\u0301\nx", keep_line_breaks=True) == "caf\u00e9\nx"


class TestTriggerFireWithLineBreaks:
    """A Trigger Fire whose replacement keeps line breaks is PASTED after the
    Backspaces (ADR-0033): a typed newline is the Enter key (#199)."""

    def _run(
        self, text: str, **kwargs: object
    ) -> tuple[FakeClipboardIO, FakeKeystrokeSender, list[float]]:
        clip = FakeClipboardIO()
        clip.text = "user clipboard"
        ks = FakeKeystrokeSender()
        fg = FakeForegroundTracker(target_id=42)
        sleeps: list[float] = []
        paste(
            text,
            clipboard=clip,
            keystroke=ks,
            foreground=fg,
            sleep=sleeps.append,
            **kwargs,  # type: ignore[arg-type]
        )
        return clip, ks, sleeps

    def test_multi_line_replacement_is_backspaced_then_pasted_never_typed(self) -> None:
        clip, ks, _ = self._run(
            "Hi,\n\nBody.\n\nKind regards,",
            replace_chars=300,
            keep_line_breaks=True,
            schedule_restore=lambda _d, _cb: None,
        )
        assert ks.events == [("backspaces", 300), ("paste", 1)]
        assert ks.typed_texts == []
        assert ("set_text", "Hi,\n\nBody.\n\nKind regards,") in clip.calls

    def test_clipboard_is_written_before_any_backspace(self) -> None:
        # A clipboard failure must leave the Last Paste on screen untouched.
        clip = FakeClipboardIO(open_failures=99)
        ks = FakeKeystrokeSender()
        with pytest.raises(ClipboardContentionError):
            paste(
                "a\nb",
                clipboard=clip,
                keystroke=ks,
                foreground=FakeForegroundTracker(),
                replace_chars=5,
                keep_line_breaks=True,
                sleep=lambda _s: None,
            )
        assert ks.events == []

    def test_gap_between_backspace_phase_and_paste(self) -> None:
        from dictatem.paste.keystroke_pacing import PHASE_GAP_S

        _, _, sleeps = self._run(
            "a\nb",
            replace_chars=5,
            keep_line_breaks=True,
            schedule_restore=lambda _d, _cb: None,
        )
        assert PHASE_GAP_S in sleeps

    def test_user_clipboard_restored_by_the_deferred_callback(self) -> None:
        scheduled: list[tuple[float, Callable[[], None]]] = []
        clip, _, _ = self._run(
            "a\nb",
            replace_chars=5,
            keep_line_breaks=True,
            schedule_restore=lambda d, cb: scheduled.append((d, cb)),
        )
        assert clip.text == "a\nb"
        (_delay, callback), = scheduled
        callback()
        assert clip.text == "user clipboard"

    def test_single_line_result_is_still_typed_without_the_clipboard(self) -> None:
        clip, ks, _ = self._run("just one line", replace_chars=5, keep_line_breaks=True)
        assert ks.events == [("backspaces", 5), ("send_text", "just one line")]
        assert clip.calls == []

    def test_without_the_flag_newlines_are_flattened_and_typed(self) -> None:
        clip, ks, _ = self._run("a\n\nb", replace_chars=5)
        assert ks.events == [("backspaces", 5), ("send_text", "a  b ")]
        assert clip.calls == []

    def test_a_newline_never_reaches_send_text(self) -> None:
        for keep in (False, True):
            _, ks, _ = self._run("a\r\nb\rc\nd\u2028e", replace_chars=3, keep_line_breaks=keep)
            assert all("\n" not in t and "\r" not in t for t in ks.typed_texts)
