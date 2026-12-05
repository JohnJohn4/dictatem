"""Final Full Stop: a regular dictation ending in a letter or digit gets a '.' (#333).

Pure rule only — the daemon wiring is covered in
``test_daemon_final_period.py``.
"""

from __future__ import annotations

import pytest

from dictatem.transcribe.final_period import ensure_final_period


class TestAppendsFullStop:
    def test_plain_sentence_gets_a_full_stop(self) -> None:
        assert ensure_final_period("hello world") == "hello world."


class TestLeavesNonAlphanumericEndingsAlone:
    @pytest.mark.parametrize(
        "text",
        [
            "really?",
            "done.",
            "list:",
            "wow!",
            "first; second;",
            "and then…",
            'she said "stop."',
            "(see above.)",
            "a dash -",
            # Any closing quote/bracket counts as an ending, even after a
            # letter: we can't tell where the stop belongs, so add none.
            'she said "hello"',
            "(see above)",
        ],
    )
    def test_unchanged(self, text: str) -> None:
        assert ensure_final_period(text) == text


class TestWhitespaceAndEmpty:
    def test_period_goes_before_trailing_whitespace(self) -> None:
        # Never "hello world ." — the stop attaches to the last word.
        assert ensure_final_period("hello world  ") == "hello world.  "

    def test_leading_whitespace_is_preserved(self) -> None:
        # faster-whisper prefixes a space; normalisation strips it later.
        assert ensure_final_period(" hello") == " hello."

    @pytest.mark.parametrize("text", ["", " ", "\t\n"])
    def test_empty_or_blank_text_gets_nothing(self, text: str) -> None:
        assert ensure_final_period(text) == text

    def test_punctuation_before_trailing_whitespace_is_left_alone(self) -> None:
        assert ensure_final_period("really? ") == "really? "


class TestUnicodeAlphanumerics:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("ça va", "ça va."),
            ("naïve café", "naïve café."),
            ("你好世界", "你好世界."),
            ("Привет", "Привет."),
            ("room 42", "room 42."),
            ("٣", "٣."),  # Arabic-Indic digit three
        ],
    )
    def test_non_ascii_letters_and_digits_count(self, text: str, expected: str) -> None:
        assert ensure_final_period(text) == expected
