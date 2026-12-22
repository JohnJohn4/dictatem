"""First-pass decoder settings against Whisper repetition loops (#334).

Pins the kwargs both engines receive: the regular-dictation pass stops
feeding the previous window's text back as a prompt (a loop's propagation
path) and skips hallucinated silent stretches; the Borderline confirm pass
(ADR-0028) is left exactly as it was.
"""

from __future__ import annotations

import sys
import types
from typing import Any

import numpy as np
import pytest

AUDIO = np.ones(32_000, dtype=np.float32)  # 2 s at 16 kHz

LOOP_GUARD_KEYS = (
    "condition_on_previous_text",
    "word_timestamps",
    "hallucination_silence_threshold",
)


def _assert_loop_guard(kwargs: dict[str, Any]) -> None:
    assert kwargs["condition_on_previous_text"] is False
    # hallucination_silence_threshold only works with word timestamps on.
    assert kwargs["word_timestamps"] is True
    assert kwargs["hallucination_silence_threshold"] > 0


def _assert_no_loop_guard(kwargs: dict[str, Any]) -> None:
    assert not any(key in kwargs for key in LOOP_GUARD_KEYS)


# -- faster-whisper ------------------------------------------------------------


class _Seg:
    text = " hello"
    start = 0.0
    end = 1.0
    avg_logprob = -0.2
    no_speech_prob = 0.01
    seek = 0


class _FakeWhisperModel:
    def __init__(self) -> None:
        self.model = types.SimpleNamespace(is_multilingual=True)
        self.calls: list[dict[str, Any]] = []

    def transcribe(self, audio: Any, **kwargs: Any) -> tuple[list[_Seg], Any]:
        self.calls.append(kwargs)
        return [_Seg()], types.SimpleNamespace(duration_after_vad=1.0)


@pytest.fixture(autouse=True)
def fake_vad(monkeypatch: pytest.MonkeyPatch) -> None:
    """Silero, faked: the first second is speech, whatever the options."""
    vad = types.ModuleType("faster_whisper.vad")
    vad.get_speech_timestamps = (  # type: ignore[attr-defined]
        lambda samples, options=None: [{"start": 0, "end": 16_000}]
    )
    vad.VadOptions = types.SimpleNamespace  # type: ignore[attr-defined]
    faster_whisper = types.ModuleType("faster_whisper")
    faster_whisper.vad = vad  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "faster_whisper", faster_whisper)
    monkeypatch.setitem(sys.modules, "faster_whisper.vad", vad)


@pytest.fixture
def fw_model() -> _FakeWhisperModel:
    return _FakeWhisperModel()


def _fw(model: _FakeWhisperModel) -> Any:
    from dictatem.transcribe.faster_whisper_backend import FasterWhisperBackend

    backend = FasterWhisperBackend(model_name="tiny", device="cpu")
    backend._model = model  # type: ignore[attr-defined]
    return backend


def test_faster_whisper_first_pass_sends_the_loop_guard(fw_model: _FakeWhisperModel) -> None:
    _fw(fw_model).transcribe(AUDIO)

    _assert_loop_guard(fw_model.calls[0])


def test_faster_whisper_confirm_pass_is_unchanged(fw_model: _FakeWhisperModel) -> None:
    _fw(fw_model).transcribe_command(AUDIO, ["paste"])

    _assert_no_loop_guard(fw_model.calls[0])


# -- mlx-whisper -----------------------------------------------------------------


@pytest.fixture
def mlx_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def transcribe(samples: np.ndarray, **kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {"text": " hello", "segments": []}

    mlx_whisper = types.ModuleType("mlx_whisper")
    mlx_whisper.transcribe = transcribe  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "mlx_whisper", mlx_whisper)
    return calls


def _mlx() -> Any:
    from dictatem.transcribe.mlx_backend import MlxBackend

    backend = MlxBackend(model_name="tiny")
    backend._loaded = True  # type: ignore[attr-defined]
    backend._model_path = "/cache/whisper-tiny-mlx"  # type: ignore[attr-defined]
    return backend


def test_mlx_first_pass_sends_the_loop_guard(mlx_calls: list[dict[str, Any]]) -> None:
    _mlx().transcribe(AUDIO)

    _assert_loop_guard(mlx_calls[0])


def test_mlx_confirm_pass_is_unchanged(mlx_calls: list[dict[str, Any]]) -> None:
    _mlx().transcribe_command(AUDIO, ["paste"])

    _assert_no_loop_guard(mlx_calls[0])
