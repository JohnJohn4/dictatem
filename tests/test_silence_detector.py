"""Tests for SilenceDetector — the speech-aware Silence Timeout decision (#332).

The detector decides "the user has stopped speaking" from whether the trailing
window holds *speech*, not from its mean loudness. The speech source (Silero VAD
in production) is injected; without one — or when it fails — it falls back to a
per-frame level check: idle only if no ~100 ms frame exceeds the floor.
"""

from __future__ import annotations

import numpy as np

from dictatem.audio.buffer import AudioBuffer
from dictatem.audio.silence import SilenceDetector, SpeechMeterNotReady

SR = 16_000


def _quiet_speech(seconds: float, *, rms: float = 0.015, duty: float = 0.3) -> np.ndarray:
    """Syllable-like bursts at roughly -40 dBFS with natural gaps between them.

    Each 0.5 s cycle is a ``duty`` fraction of noise at ``rms`` then silence, so
    the whole-window mean (≈ sqrt(duty) * rms ≈ 0.008) sits UNDER the old 0.01
    floor even though every burst is above it — the owner's lapel-mic case.
    """
    rng = np.random.default_rng(0)
    cycle = SR // 2
    on = int(cycle * duty)
    out = np.zeros(int(SR * seconds), dtype=np.float32)
    for start in range(0, len(out), cycle):
        end = min(start + on, len(out))
        out[start:end] = rng.normal(0.0, rms, end - start)
    return out


def _buffer(*parts: np.ndarray) -> AudioBuffer:
    buf = AudioBuffer(sample_rate=SR)
    for part in parts:
        buf.append(part.astype(np.float32))
    return buf


class TestLevelFallback:
    def test_quiet_speech_through_the_window_is_not_idle(self) -> None:
        audio = _quiet_speech(8.0)
        assert float(np.sqrt(np.mean(audio**2))) < 0.01  # the old rule said idle
        detector = SilenceDetector(sample_rate=SR)
        verdict = detector.check(_buffer(audio), 6.0, session=1)
        assert verdict.idle is False

    def test_true_silence_for_the_timeout_is_idle(self) -> None:
        detector = SilenceDetector(sample_rate=SR)
        verdict = detector.check(_buffer(np.zeros(SR * 7)), 6.0, session=1)
        assert verdict.idle is True
        assert verdict.window_s == 6.0
        assert verdict.speech_s == 0.0

    def test_room_noise_below_the_floor_is_idle(self) -> None:
        # Owner's mic: ambient RMS ≈ 0.0027.
        noise = np.random.default_rng(1).normal(0.0, 0.0027, SR * 7)
        verdict = SilenceDetector(sample_rate=SR).check(_buffer(noise), 6.0, session=1)
        assert verdict.idle is True
        assert 0.002 < verdict.max_frame_level < 0.01

    def test_less_audio_than_the_timeout_is_not_idle(self) -> None:
        verdict = SilenceDetector(sample_rate=SR).check(_buffer(np.zeros(SR * 5)), 6.0, session=1)
        assert verdict.idle is False

    def test_one_loud_frame_late_in_the_window_keeps_it_active(self) -> None:
        audio = np.zeros(SR * 7, dtype=np.float32)
        audio[-SR // 2 : -SR // 2 + 1600] = 0.05
        verdict = SilenceDetector(sample_rate=SR).check(_buffer(audio), 6.0, session=1)
        assert verdict.idle is False

    def test_loud_mic_speech_then_a_real_pause_fires(self) -> None:
        loud = np.random.default_rng(2).normal(0.0, 0.2, SR * 4)
        verdict = SilenceDetector(sample_rate=SR).check(
            _buffer(loud, np.zeros(SR * 6)), 6.0, session=1
        )
        assert verdict.idle is True


class _SpanVad:
    """Returns spans relative to whatever it is handed: everything is speech."""

    def __call__(self, audio: np.ndarray) -> list[tuple[int, int]]:
        return [(0, len(audio))]


class _NoSpeechVad:
    def __call__(self, audio: np.ndarray) -> list[tuple[int, int]]:
        return []


class _BrokenVad:
    def __call__(self, audio: np.ndarray) -> list[tuple[int, int]]:
        raise RuntimeError("VAD not loaded")


class TestSpeechAware:
    def test_speech_the_level_check_misses_still_counts(self) -> None:
        # Whisper-quiet speech under every frame floor: VAD still hears it.
        whisper = np.random.default_rng(3).normal(0.0, 0.004, SR * 7)
        detector = SilenceDetector(sample_rate=SR, speech_meter=_SpanVad())
        verdict = detector.check(_buffer(whisper), 6.0, session=1)
        assert verdict.idle is False
        assert verdict.speech_s == 6.0
        assert verdict.source == "vad"

    def test_vad_finding_no_speech_fires_even_with_loud_noise(self) -> None:
        # A noisy room on a hot mic trips the level check but holds no speech.
        noise = np.random.default_rng(4).normal(0.0, 0.05, SR * 7)
        detector = SilenceDetector(sample_rate=SR, speech_meter=_NoSpeechVad())
        verdict = detector.check(_buffer(noise), 6.0, session=1)
        assert verdict.idle is True
        assert verdict.source == "vad"
        assert verdict.max_frame_level > 0.04

    def test_failing_vad_falls_back_to_frame_levels(self) -> None:
        detector = SilenceDetector(sample_rate=SR, speech_meter=_BrokenVad())
        assert detector.check(_buffer(_quiet_speech(7.0)), 6.0, session=1).idle is False
        silent = detector.check(_buffer(np.zeros(SR * 7)), 6.0, session=2)
        assert silent.idle is True
        assert silent.source == "level"


class _ScriptedVad:
    """Hears speech at fixed ABSOLUTE sample spans of the recording.

    It is told nothing about where its input sits, so it locates each call by
    content: the test audio is a ramp whose sample i is ``i / 1e9``.
    """

    def __init__(self, speech_abs: list[tuple[int, int]]) -> None:
        self.speech_abs = speech_abs
        self.call_lengths: list[int] = []

    def __call__(self, audio: np.ndarray) -> list[tuple[int, int]]:
        self.call_lengths.append(len(audio))
        origin = int(round(float(audio[0]) * 1e9))
        out = []
        for s, e in self.speech_abs:
            lo, hi = max(s - origin, 0), min(e - origin, len(audio))
            if lo < hi:
                out.append((lo, hi))
        return out


def _ramp(start: int, stop: int) -> np.ndarray:
    return (np.arange(start, stop, dtype=np.float64) / 1e9).astype(np.float32)


class TestIncrementalTicks:
    def test_speech_heard_on_an_earlier_tick_holds_off_the_timeout(self) -> None:
        # Speech at 1.0-1.5 s; ticks every ~5 s with a 6 s timeout.
        vad = _ScriptedVad([(SR, SR + SR // 2)])
        detector = SilenceDetector(sample_rate=SR, speech_meter=vad)
        buf = AudioBuffer(sample_rate=SR)
        buf.append(_ramp(0, 5 * SR))
        assert detector.check(buf, 6.0, session=1).idle is False
        buf.append(_ramp(5 * SR, 7 * SR))
        at7 = detector.check(buf, 6.0, session=1)
        assert at7.idle is False  # 1.0-1.5 s is inside the 1-7 s window
        assert at7.speech_s == 0.5
        buf.append(_ramp(7 * SR, 8 * SR))
        assert detector.check(buf, 6.0, session=1).idle is True  # 2-8 s: none

    def test_each_tick_analyses_only_new_audio_plus_bounded_context(self) -> None:
        vad = _ScriptedVad([])
        detector = SilenceDetector(sample_rate=SR, speech_meter=vad, context_s=1.0)
        buf = AudioBuffer(sample_rate=SR)
        for tick in range(1, 13):  # a minute of 5 s ticks
            buf.append(_ramp((tick - 1) * 5 * SR, tick * 5 * SR))
            detector.check(buf, 60.0, session=1)
        assert vad.call_lengths[0] == 5 * SR
        assert set(vad.call_lengths[1:]) == {6 * SR}  # 5 s new + 1 s context

    def test_a_long_backlog_analyses_no_more_than_the_window(self) -> None:
        vad = _ScriptedVad([])
        detector = SilenceDetector(sample_rate=SR, speech_meter=vad, context_s=1.0)
        buf = AudioBuffer(sample_rate=SR)
        buf.append(_ramp(0, 300 * SR))
        assert detector.check(buf, 6.0, session=1).idle is True
        assert vad.call_lengths == [7 * SR]  # 6 s window + 1 s context

    def test_a_new_session_starts_a_fresh_window(self) -> None:
        detector = SilenceDetector(sample_rate=SR)
        assert detector.check(_buffer(np.zeros(SR * 7)), 6.0, session=1).idle is True
        # Next dictation: the buffer was flushed and 2 s recorded so far.
        verdict = detector.check(_buffer(np.zeros(SR * 2)), 6.0, session=2)
        assert verdict.idle is False
        assert verdict.window_s == 2.0

    def test_a_new_session_that_already_outgrew_the_last_one_still_resets(self) -> None:
        loud = np.full(SR * 3, 0.5, dtype=np.float32)
        detector = SilenceDetector(sample_rate=SR)
        detector.check(_buffer(loud), 6.0, session=1)
        # A longer, silent recording: old loud frames must not leak in.
        assert detector.check(_buffer(np.zeros(SR * 7)), 6.0, session=2).idle is True

    def test_speech_found_in_a_later_tick_lands_at_its_true_time(self) -> None:
        # Speech at 5.5-6.0 s is analysed on the second tick, whose input starts
        # with 1 s of already-judged context (4-5 s).
        vad = _ScriptedVad([(int(5.5 * SR), 6 * SR)])
        detector = SilenceDetector(sample_rate=SR, speech_meter=vad, context_s=1.0)
        buf = AudioBuffer(sample_rate=SR)
        buf.append(_ramp(0, 5 * SR))
        detector.check(buf, 6.0, session=1)
        buf.append(_ramp(5 * SR, 7 * SR))
        assert detector.check(buf, 6.0, session=1).speech_s == 0.5
        buf.append(_ramp(7 * SR, int(11.9 * SR)))
        assert detector.check(buf, 6.0, session=1).idle is False  # 5.9-11.9 s window
        buf.append(_ramp(int(11.9 * SR), 12 * SR))
        assert detector.check(buf, 6.0, session=1).idle is True  # 6.0-12.0 s: no speech


class _LoadingThenReadyVad:
    """Not ready on the first call (still loading), then hears no speech."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, audio: np.ndarray) -> list[tuple[int, int]]:
        self.calls += 1
        if self.calls == 1:
            raise SpeechMeterNotReady("loading")
        return []


class TestVadStillLoading:
    def test_audio_waits_for_the_vad_instead_of_being_judged_by_level(self) -> None:
        # Owner's mic: ambient frames can graze the floor, so judging them by
        # level while the VAD loads could stop the timeout ever firing.
        noise = np.random.default_rng(5).normal(0.0, 0.02, SR * 7)
        vad = _LoadingThenReadyVad()
        detector = SilenceDetector(sample_rate=SR, speech_meter=vad)
        buf = _buffer(noise)
        assert detector.check(buf, 6.0, session=1).idle is False  # deferred
        ready = detector.check(buf, 6.0, session=1)  # same audio, now by VAD
        assert ready.idle is True
        assert ready.source == "vad"
