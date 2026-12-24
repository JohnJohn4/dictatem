"""What audio reaches each engine, and what text comes back, around a sign-off (#334).

The same cases run on both backends, with the Silero VAD and the engine faked.
The fake VAD mimics the real one's blind spot: with its default options, a
pause under 2 s at the end never closes the speech span.
"""

from __future__ import annotations

import logging
import sys
import types
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import numpy as np
import pytest

from dictatem.transcribe.first_pass_audio import keep_speech
from dictatem.types import Transcript
from tests.fakes import install_fake_vad

if TYPE_CHECKING:
    from collections.abc import Callable

SR = 16_000
SPEECH_LEVEL = 0.3


@dataclass
class _Rig:
    """One backend around fakes: *segments* is what the engine will answer."""

    build: Callable[..., Any] | None = None
    backend: Any = None
    segments: list[dict[str, Any]] = field(default_factory=list)
    heard: list[np.ndarray] = field(default_factory=list)
    kwargs: list[dict[str, Any]] = field(default_factory=list)
    vad_error: Exception | None = None
    tail_vad_error: Exception | None = None


def _segment(text: str, start: float, end: float, seek: int) -> dict[str, Any]:
    return {
        "text": text, "start": start, "end": end, "seek": seek,
        "avg_logprob": -0.5, "no_speech_prob": 0.0,
    }


@pytest.fixture(params=["faster-whisper", "mlx"])
def rig(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> _Rig:
    rig = _Rig(segments=[_segment(" Hello.", 0.0, 1.0, 0)])

    def get_speech_timestamps(samples: np.ndarray, options: Any) -> list[dict[str, int]]:
        if rig.vad_error is not None:
            raise rig.vad_error
        if options is not None and rig.tail_vad_error is not None:
            raise rig.tail_vad_error
        loud = np.flatnonzero(np.abs(samples) >= 0.05)
        if not loud.size:
            return []
        end = int(loud[-1]) + 1
        if options is None and samples.size - end < 2 * SR:
            end = samples.size
        return [{"start": int(loud[0]), "end": end}]

    def mlx_transcribe(samples: np.ndarray, **kwargs: Any) -> dict[str, Any]:
        rig.heard.append(samples)
        rig.kwargs.append(kwargs)
        return {"text": "".join(s["text"] for s in rig.segments), "segments": rig.segments}

    class _Model:
        def transcribe(self, samples: np.ndarray, **kwargs: Any) -> tuple[Any, Any]:
            rig.heard.append(samples)
            rig.kwargs.append(kwargs)
            info = types.SimpleNamespace(duration_after_vad=samples.size / SR)
            return iter([types.SimpleNamespace(**s) for s in rig.segments]), info

    install_fake_vad(monkeypatch, get_speech_timestamps)
    mlx_whisper = types.ModuleType("mlx_whisper")
    mlx_whisper.transcribe = mlx_transcribe  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "mlx_whisper", mlx_whisper)

    def build(**kwargs: Any) -> Any:
        if request.param == "mlx":
            from dictatem.transcribe.mlx_backend import MlxBackend

            backend: Any = MlxBackend(model_name="tiny", **kwargs)
            backend._loaded = True
            backend._model_path = "/cache/whisper-tiny-mlx"
        else:
            from dictatem.transcribe.faster_whisper_backend import FasterWhisperBackend

            backend = FasterWhisperBackend(model_name="tiny", device="cpu", **kwargs)
            backend._model = _Model()
        return backend

    rig.build = build
    rig.backend = build()
    return rig


def _clip(speech_s: float, tail_s: float) -> np.ndarray:
    return np.concatenate(
        [
            np.full(round(speech_s * SR), SPEECH_LEVEL, dtype=np.float32),
            np.zeros(round(tail_s * SR), dtype=np.float32),
        ]
    )


def test_the_pause_before_the_hotkey_never_reaches_the_engine(
    rig: _Rig, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO):
        result = rig.backend.transcribe(_clip(3.0, 1.5))

    assert 3.2 <= rig.heard[0].size / SR <= 3.5
    assert isinstance(result, Transcript)
    assert result.speech_duration_s == pytest.approx(rig.heard[0].size / SR)
    assert "1.00 s" in caplog.text  # how much was cut
    assert "Hello" not in caplog.text


def test_an_invented_sign_off_is_dropped_and_logged_without_its_text(
    rig: _Rig, caplog: pytest.LogCaptureFixture
) -> None:
    rig.segments = [
        _segment(" The final draft.", 0.0, 29.9, 0),
        _segment(" Thank you.", 30.0, 30.04, 3000),
    ]

    with caplog.at_level(logging.INFO):
        result = rig.backend.transcribe(_clip(29.9, 1.0))

    assert result.text == " The final draft."
    assert "sign-off" in caplog.text
    assert "Thank" not in caplog.text


def test_a_spoken_sign_off_in_the_last_window_is_kept(rig: _Rig) -> None:
    rig.segments = [
        _segment(" The final draft.", 0.0, 29.9, 0),
        _segment(" Thank you.", 30.0, 30.6, 3000),
    ]

    result = rig.backend.transcribe(_clip(30.6, 1.0))

    assert result.text == " The final draft. Thank you."


def test_a_quiet_ending_after_a_long_pause_reaches_the_engine(rig: _Rig) -> None:
    quiet = np.full(SR // 2, 0.003, dtype=np.float32)  # too quiet for the plain VAD
    audio = np.concatenate([_clip(3.0, 3.0), quiet, np.zeros(SR, dtype=np.float32)])

    rig.backend.transcribe(audio)

    assert np.count_nonzero(rig.heard[0] == quiet[0]) == quiet.size


def test_a_blank_last_segment_does_not_hide_an_invented_sign_off(rig: _Rig) -> None:
    rig.segments = [
        _segment(" The final draft.", 0.0, 29.9, 0),
        _segment(" Thank you.", 30.0, 30.04, 3000),
        _segment("", 30.04, 30.04, 3004),
    ]

    assert rig.backend.transcribe(_clip(29.9, 1.0)).text == " The final draft."


def test_vad_filter_off_sends_everything_and_keeps_everything(rig: _Rig) -> None:
    rig.segments = [
        _segment(" The final draft.", 0.0, 29.9, 0),
        _segment(" Thank you.", 30.0, 30.04, 3000),
    ]
    audio = _clip(29.9, 1.0)

    result = rig.build(vad_filter=False).transcribe(audio)

    assert rig.heard[0].size == audio.size
    assert result.text == " The final draft. Thank you."


def test_a_failing_vad_transcribes_the_audio_untrimmed(rig: _Rig) -> None:
    rig.vad_error = RuntimeError("onnxruntime is broken")
    audio = _clip(3.0, 1.5)

    result = rig.backend.transcribe(audio)

    assert result.text == " Hello."
    assert rig.heard[0].size == audio.size
    # The engine must not run the same broken VAD again.
    assert not rig.kwargs[0].get("vad_filter", False)


def test_a_failing_tail_check_transcribes_the_audio_untrimmed(rig: _Rig) -> None:
    rig.tail_vad_error = RuntimeError("no such option")
    audio = _clip(3.0, 1.5)

    assert rig.backend.transcribe(audio).text == " Hello."
    assert rig.heard[0].size == audio.size


def test_silence_is_an_empty_transcript_without_running_the_engine(rig: _Rig) -> None:
    result = rig.backend.transcribe(_clip(0.0, 2.0))

    assert result == Transcript("", confidence=None, speech_duration_s=0.0)
    assert rig.heard == []


def test_the_confirm_pass_hears_the_whole_recording(rig: _Rig) -> None:
    audio = _clip(0.5, 1.5)

    rig.backend.transcribe_command(audio, ["paste"])

    assert rig.heard[0].size == audio.size


class TestKeepSpeech:
    def test_concatenates_the_speech_spans_in_order(self) -> None:
        audio = np.arange(10, dtype=np.float32)
        kept = keep_speech(audio, [{"start": 1, "end": 3}, {"start": 6, "end": 8}])
        assert kept.tolist() == [1.0, 2.0, 6.0, 7.0]
        assert kept.dtype == np.float32

    def test_no_speech_spans_yields_empty_audio(self) -> None:
        kept = keep_speech(np.ones(10, dtype=np.float32), [])
        assert kept.size == 0
