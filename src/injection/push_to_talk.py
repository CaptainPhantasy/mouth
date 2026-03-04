"""Push-to-talk hotkey listener with hold support."""
import logging
from pynput import keyboard
from typing import Callable, Optional, Set
from src.db.settings_manager import SettingsManager

logger = logging.getLogger('My_Whisper.push_to_talk')

class PushToTalkListener:
    """Listen for push-to-talk hotkey (hold to record)."""
    
    def __init__(
        self,
        on_record_start: Callable[[], None],
        on_record_stop: Callable[[], None],
        on_hotkey_triggered: Optional[Callable[[str], None]] = None
    ):
        self.on_record_start = on_record_start
        self.on_record_stop = on_record_stop
        self.on_hotkey_triggered = on_hotkey_triggered
        
        self.settings = SettingsManager()
        self._listener: Optional[keyboard.Listener] = None
        self._is_recording = False
        self._keys_pressed: Set[keyboard.Key] = set()
        self._favorite_hotkeys: dict = {}  # hotkey -> callback
        
    def _get_hotkey_keys(self, hotkey_str: str) -> Set:
        """Parse hotkey string into set of keys."""
        keys = set()
        parts = hotkey_str.lower().replace(" ", "").split("+")
        
        for part in parts:
            part = part.strip()
            if part in ("<ctrl>", "<control>", "ctrl", "control"):
                keys.add(keyboard.Key.ctrl)
            elif part in ("<alt>", "<option>", "alt", "option"):
                keys.add(keyboard.Key.alt)
            elif part in ("<cmd>", "<command>", "cmd", "command"):
                keys.add(keyboard.Key.cmd)
            elif part in ("<shift>", "shift"):
                keys.add(keyboard.Key.shift)
            elif part in ("<space>", "space"):
                keys.add(keyboard.Key.space)
            elif len(part) == 1:
                keys.add(keyboard.KeyCode.from_char(part))
            else:
                # Try as KeyCode
                try:
                    keys.add(keyboard.KeyCode.from_char(part))
                except:
                    pass
        return keys
    
    def _check_dictation_hotkey(self) -> bool:
        """Check if dictation hotkey combo is pressed."""
        hotkey_str = self.settings.get_dictation_hotkey()
        required_keys = self._get_hotkey_keys(hotkey_str)
        return required_keys.issubset(self._keys_pressed)
    
    def _on_press(self, key):
        """Handle key press."""
        self._keys_pressed.add(key)
        
        # Check for dictation hotkey (push-to-talk)
        if self._check_dictation_hotkey() and not self._is_recording:
            mode = self.settings.get_dictation_mode()
            if mode == "hold":
                self._is_recording = True
                self.on_record_start()
        
        # Check for favorite hotkeys
        for hotkey_str, callback in self._favorite_hotkeys.items():
            required = self._get_hotkey_keys(hotkey_str)
            if required.issubset(self._keys_pressed):
                if self.on_hotkey_triggered:
                    self.on_hotkey_triggered(hotkey_str)
                callback()
    
    def _on_release(self, key):
        """Handle key release."""
        # Check if we should stop recording (in hold mode)
        if self._is_recording and self.settings.get_dictation_mode() == "hold":
            hotkey_str = self.settings.get_dictation_hotkey()
            required_keys = self._get_hotkey_keys(hotkey_str)
            
            # If any required key was released, stop recording
            if key in required_keys or not required_keys.issubset(self._keys_pressed):
                self._is_recording = False
                self.on_record_stop()
        
        # Remove from pressed set
        self._keys_pressed.discard(key)
    
    def register_favorite_hotkey(self, hotkey: str, callback: Callable[[], None]):
        """Register a hotkey for a favorite transcript."""
        self._favorite_hotkeys[hotkey] = callback
    
    def unregister_favorite_hotkey(self, hotkey: str):
        """Unregister a favorite hotkey."""
        if hotkey in self._favorite_hotkeys:
            del self._favorite_hotkeys[hotkey]
    
    def clear_favorite_hotkeys(self):
        """Clear all favorite hotkeys."""
        self._favorite_hotkeys.clear()
    
    def start(self) -> None:
        """Start listening for hotkeys."""
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release
        )
        self._listener.start()
        label = self.settings.get("hotkey_dictate_label", "Ctrl+Option")
        mode = self.settings.get_dictation_mode()
        logger.info(f"Push-to-talk listener started: {label} ({mode} mode)")
    
    def stop(self) -> None:
        """Stop listening."""
        if self._listener:
            self._listener.stop()
            self._listener = None
    
    def reload_settings(self) -> None:
        """Reload settings from database."""
        self.settings = SettingsManager()
        label = self.settings.get("hotkey_dictate_label", "Ctrl+Option")
        logger.info(f"Hotkey settings reloaded: {label}")
