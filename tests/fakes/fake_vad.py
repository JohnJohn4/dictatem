"""Fake for the Silero VAD bundled with faster-whisper (no model, no onnxruntime)."""

from __future__ import annotations

import sys
import types
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    import numpy as np
    import pytest

    Detect = Callable[[np.ndarray, Any], list[dict[str, int]]]


def install_fake_vad(monkeypatch: pytest.MonkeyPatch, detect: Detect) -> None:
    """Answer ``get_speech_timestamps(samples, options=None)`` with *detect*."""
    vad = types.ModuleType("faster_whisper.vad")
    vad.get_speech_timestamps = (  # type: ignore[attr-defined]
        lambda samples, options=None: detect(samples, options)
    )
    vad.VadOptions = types.SimpleNamespace  # type: ignore[attr-defined]
    faster_whisper = types.ModuleType("faster_whisper")
    faster_whisper.vad = vad  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "faster_whisper", faster_whisper)
    monkeypatch.setitem(sys.modules, "faster_whisper.vad", vad)
