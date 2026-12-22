"""In-memory fake implementations of all Protocol contracts.

Each fake is deterministic and records call history for assertions.
"""

from tests.fakes.fake_audio import FakeAudioCapture
from tests.fakes.fake_autostart import FakeAutostartRegistrar
from tests.fakes.fake_clipboard import FakeClipboardIO
from tests.fakes.fake_daemon_stopper import FakeDaemonStopper
from tests.fakes.fake_foreground import FakeForegroundTracker
from tests.fakes.fake_hardware_probe import FakeHardwareProbe
from tests.fakes.fake_keyboard_hook import FakeKeyboardHook
from tests.fakes.fake_keystroke import FakeKeystrokeSender
from tests.fakes.fake_overlay import FakeOverlayRenderer
from tests.fakes.fake_transcriber import FakeTranscriberBackend
from tests.fakes.fake_transform import FakeTransformBackend
from tests.fakes.fake_tray import FakeTrayRenderer
from tests.fakes.fake_vad import install_fake_vad

__all__ = [
    "FakeAudioCapture",
    "FakeAutostartRegistrar",
    "FakeClipboardIO",
    "FakeDaemonStopper",
    "FakeForegroundTracker",
    "FakeHardwareProbe",
    "FakeKeyboardHook",
    "FakeKeystrokeSender",
    "FakeOverlayRenderer",
    "FakeTranscriberBackend",
    "FakeTransformBackend",
    "FakeTrayRenderer",
    "install_fake_vad",
]
