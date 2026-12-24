"""Unload keeps the CTranslate2 object so its GPU handles are reused (#345).

Destroying a used ``ctranslate2.models.Whisper`` strands ~8 MB of VRAM and
~10 MB of committed memory each time, so an unload frees the weights but keeps
the object, and the next load refills it.
"""

from __future__ import annotations

import sys
from types import ModuleType
from typing import Any

import pytest

from dictatem.transcribe.faster_whisper_backend import FasterWhisperBackend


class _FakeEngine:
    """Stands in for ``ctranslate2.models.Whisper``."""

    def __init__(self) -> None:
        self.has_weights = True
        self.fail_load: Exception | None = None
        self.fail_unload: Exception | None = None

    def unload_model(self) -> None:
        if self.fail_unload is not None:
            raise self.fail_unload
        self.has_weights = False

    def load_model(self) -> None:
        if self.fail_load is not None:
            raise self.fail_load
        self.has_weights = True


@pytest.fixture
def built(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Fake faster-whisper; returns every ``WhisperModel`` constructed."""
    models: list[Any] = []

    class WhisperModel:
        def __init__(self, path: str, **kwargs: Any) -> None:
            self.model = _FakeEngine()
            models.append(self)

        def transcribe(self, audio: Any, hotwords: str | None = None) -> None: ...

    module = ModuleType("faster_whisper")
    module.WhisperModel = WhisperModel  # type: ignore[attr-defined]
    module.download_model = lambda name, **kwargs: name  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "faster_whisper", module)
    return models


def test_unload_frees_the_weights(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    backend.load_model()
    backend.unload_model()

    assert not backend.is_loaded
    assert not built[0].model.has_weights


def test_repeated_cycles_reuse_one_engine_object(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    for _ in range(3):
        backend.load_model()
        assert backend.is_loaded
        assert built[0].model.has_weights
        backend.unload_model()

    assert len(built) == 1


def test_failed_reload_builds_a_fresh_model(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    backend.load_model()
    backend.unload_model()
    built[0].model.fail_load = RuntimeError("model.bin is gone")

    backend.load_model()

    assert backend.is_loaded
    assert len(built) == 2


def test_failed_unload_still_drops_the_model(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    backend.load_model()
    built[0].model.fail_unload = RuntimeError("CUDA error")

    backend.unload_model()
    assert not backend.is_loaded

    backend.load_model()
    assert backend.is_loaded
    assert len(built) == 2


def test_unload_without_a_load_is_harmless(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    backend.unload_model()
    assert not backend.is_loaded


def test_second_unload_keeps_the_engine_object(built: list[Any]) -> None:
    backend = FasterWhisperBackend()
    backend.load_model()
    backend.unload_model()
    backend.unload_model()
    backend.load_model()
    assert len(built) == 1
