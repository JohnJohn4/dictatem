"""The Silero VAD adapter for the Silence Timeout (#332)."""

from __future__ import annotations

import numpy as np
import pytest

from dictatem.audio.silero_meter import SileroSpeechMeter, SpeechMeterNotReady

pytest.importorskip("faster_whisper")


def test_not_ready_until_loaded_then_measures() -> None:
    meter = SileroSpeechMeter()
    silence = np.zeros(16_000 * 2, dtype=np.float32)
    with pytest.raises(SpeechMeterNotReady):
        meter(silence)  # first use only starts the background load
    meter.start_loading().join(timeout=60)  # the loader the first call started
    assert meter(silence) == []


def test_room_noise_is_not_speech() -> None:
    meter = SileroSpeechMeter()
    meter.start_loading().join(timeout=60)
    noise = np.random.default_rng(0).normal(0.0, 0.0027, 16_000 * 6).astype(np.float32)
    assert meter(noise) == []
