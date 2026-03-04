"""Global hotkey listener using pynput."""
import logging
from pynput import keyboard
from typing import Callable, Optional
from src.config import HOTKEY_START_STOP

logger = logging.getLogger('My_Whisper.hotkey')

class HotkeyListener:
    """Listen for global hotkeys."""
    
    def __init__(self, on_toggle: Callable[[], None]):
        self.on_toggle = on_toggle
        self._listener: Optional[keyboard.Listener] = None
        self._hotkey = keyboard.HotKey(
            keyboard.HotKey.parse(HOTKEY_START_STOP),
            self._on_activate
        )
    
    def _on_activate(self) -> None:
        """Called when hotkey is pressed."""
        self.on_toggle()
    
    def _for_canonical(self, f):
        """Convert key events to canonical form."""
        return lambda k: f(self._listener.canonical(k))
    
    def start(self) -> None:
        """Start listening for hotkeys."""
        self._listener = keyboard.Listener(
            on_press=self._for_canonical(self._hotkey.press),
            on_release=self._for_canonical(self._hotkey.release)
        )
        self._listener.start()
        logger.info(f"Hotkey listener started: {HOTKEY_START_STOP}")
    
    def stop(self) -> None:
        """Stop listening."""
        if self._listener:
            self._listener.stop()
