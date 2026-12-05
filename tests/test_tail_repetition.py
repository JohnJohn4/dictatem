"""Tail-repetition trim (#334): collapse Whisper's "yeah yeah yeah" loop tails."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from dictatem.transcribe.tail_repetition import trim_tail_for_paste, trim_tail_repetition

if TYPE_CHECKING:
    import pytest


def test_a_trailing_single_word_loop_collapses_to_one_instance() -> None:
    result = trim_tail_repetition("I'll send it yeah yeah yeah yeah")

    assert result.text == "I'll send it yeah"


def test_a_trailing_bigram_loop_collapses_to_one_instance() -> None:
    result = trim_tail_repetition("Okay thank you thank you thank you")

    assert result.text == "Okay thank you"


def test_the_spec_bigram_loop_collapses_to_one_instance() -> None:
    assert trim_tail_repetition("thank you thank you thank you").text == "thank you"


def test_a_loop_that_stops_mid_phrase_keeps_one_whole_phrase() -> None:
    result = trim_tail_repetition("Okay thank you thank you thank you thank")

    assert result.text == "Okay thank you"
    assert (result.tokens_removed, result.ngram_len) == (5, 2)


def test_a_legitimate_double_is_kept() -> None:
    assert trim_tail_repetition("no no").text == "no no"
    assert trim_tail_repetition("it was very very").text == "it was very very"


def test_repetition_mid_text_is_kept() -> None:
    text = "yeah yeah yeah I'll send it now"

    assert trim_tail_repetition(text).text == text


def test_an_all_repeat_transcript_keeps_one_instance() -> None:
    assert trim_tail_repetition("yeah yeah yeah").text == "yeah"


def test_case_and_punctuation_do_not_hide_a_loop_and_the_final_stop_survives() -> None:
    result = trim_tail_repetition(" I'll send it. Yeah, yeah, yeah.")

    assert result.text == " I'll send it. Yeah."


def test_a_trim_reports_counts_for_the_log() -> None:
    result = trim_tail_repetition("Okay thank you thank you thank you")

    assert (result.tokens_removed, result.ngram_len) == (4, 2)


def test_untrimmed_text_reports_nothing_removed() -> None:
    result = trim_tail_repetition("Send the report today.")

    assert result.text == "Send the report today."
    assert (result.tokens_removed, result.ngram_len) == (0, 0)


def test_empty_and_punctuation_only_text_is_unchanged() -> None:
    assert trim_tail_repetition("").text == ""
    assert trim_tail_repetition("... ... ...").text == "... ... ..."


def test_the_paste_seam_logs_counts_only_never_the_words(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="dictatem.transcribe.tail_repetition"):
        text = trim_tail_for_paste("Ship the fix banana banana banana banana")

    assert text == "Ship the fix banana"
    assert len(caplog.records) == 1
    message = caplog.records[0].getMessage()
    assert "3 token(s)" in message and "1-word" in message
    assert "banana" not in message.lower() and "ship" not in message.lower()


def test_the_paste_seam_is_silent_when_nothing_is_trimmed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG, logger="dictatem.transcribe.tail_repetition"):
        assert trim_tail_for_paste("no no") == "no no"

    assert caplog.records == []
