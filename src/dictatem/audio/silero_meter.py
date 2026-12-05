"""Silero VAD speech meter for the Silence Timeout (#332). Thin adapter.

Wraps the Silero VAD bundled with faster-whisper (always installed: it is the
fallback engine on every platform, and the VAD the mlx path already borrows),
so it works the same whatever capture backend fills the buffer.

The first use starts loading faster-whisper + the ONNX model on a background
thread and raises :class:`SpeechMeterNotReady` until it is ready: the check runs
on the Qt tick, which must never stall on an import or a model load. Meanwhile
:class:`~dictatem.audio.silence.SilenceDetector` holds that audio for the next
check. If the load fails, it raises :class:`SpeechMeterUnavailable` and the
detector falls back to its frame-level check.
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from dictatem.types import AudioChunk

from dictatem.audio.silence import SpeechMeterNotReady

logger = logging.getLogger(__name__)


class SpeechMeterUnavailable(RuntimeError):
    """The VAD failed to load; the detector uses its frame-level fallback."""


class SileroSpeechMeter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._detect: Callable[[AudioChunk], Sequence[tuple[int, int]]] | None = None
        self._failed = False

    def start_loading(self) -> threading.Thread:
        """Begin the background load (once); returns the loader thread."""
        with self._lock:
            if self._thread is None:
                self._thread = threading.Thread(
                    target=self._load, name="silero-vad-load", daemon=True
                )
                self._thread.start()
            return self._thread

    def __call__(self, audio: AudioChunk) -> Sequence[tuple[int, int]]:
        detect = self._detect
        if detect is None:
            if self._failed:
                raise SpeechMeterUnavailable("Silero VAD failed to load")
            self.start_loading()
            raise SpeechMeterNotReady("Silero VAD loading")
        return detect(audio)

    def _load(self) -> None:
        try:
            from faster_whisper.vad import (  # type: ignore[import-not-found]
                VadOptions,
                get_speech_timestamps,
                get_vad_model,
            )

            get_vad_model()  # load the ONNX session now, off the tick thread
            # No padding and a 250 ms minimum: a click or a cough is not speech,
            # and the spans stay where the speech actually is. A short
            # min-silence matters too: with the 2 s default, speech near the end
            # of a tick's chunk can't be closed off, so its span runs to the
            # chunk end and the timeout fires ~2 s late (measured on #332).
            options: Any = VadOptions(
                min_speech_duration_ms=250, speech_pad_ms=0, min_silence_duration_ms=300
            )

            def detect(audio: AudioChunk) -> list[tuple[int, int]]:
                return [
                    (int(s["start"]), int(s["end"]))
                    for s in get_speech_timestamps(audio, options)
                ]

            self._detect = detect
        except Exception:
            self._failed = True
            logger.warning(
                "Silero VAD unavailable; Silence Timeout uses the frame-level check",
                exc_info=True,
            )
