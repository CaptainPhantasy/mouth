"""Settings manager for configurable hotkeys and preferences."""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from src.db.models import Setting, get_session

class SettingsManager:
    """Manage application settings stored in database."""
    
    DEFAULTS = {
        # Dictation hotkey (push-to-talk)
        "hotkey_dictate": "<ctrl>+<alt>",
        "hotkey_dictate_label": "Ctrl+Option",
        "hotkey_mode": "hold",  # "hold" or "toggle"
        
        # Quick paste hotkeys for favorites (Cmd+1 through Cmd+9)
        "hotkey_quick_paste_prefix": "<cmd>+",
        
        # Overlay window
        "overlay_enabled": "true",
        "overlay_always_on_top": "true",
        "overlay_opacity": "0.95",
        
        # Transcription
        "default_model": "base",
        "auto_punctuation": "true",
        "smart_quotes": "true",
        "auto_inject": "true",
        "copy_to_clipboard": "true",
    }
    
    def __init__(self, session: Session = None):
        self.session = session or get_session()
        self._cache: Dict[str, str] = {}
        self._load_cache()
    
    def _load_cache(self):
        """Load all settings into cache."""
        settings = self.session.query(Setting).all()
        for s in settings:
            self._cache[s.key] = s.value
    
    def get(self, key: str, default: str = None) -> str:
        """Get a setting value."""
        if key in self._cache:
            return self._cache[key]
        return default if default is not None else self.DEFAULTS.get(key, "")
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get a boolean setting."""
        val = self.get(key)
        if val:
            return val.lower() in ("true", "1", "yes", "on")
        return default
    
    def get_int(self, key: str, default: int = 0) -> int:
        """Get an integer setting."""
        val = self.get(key)
        if val:
            try:
                return int(val)
            except ValueError:
                pass
        return default
    
    def set(self, key: str, value: str) -> None:
        """Set a setting value."""
        setting = self.session.query(Setting).filter_by(key=key).first()
        if setting:
            setting.value = str(value)
        else:
            setting = Setting(key=key, value=str(value))
            self.session.add(setting)
        self.session.commit()
        self._cache[key] = str(value)
    
    def set_bool(self, key: str, value: bool) -> None:
        """Set a boolean setting."""
        self.set(key, "true" if value else "false")
    
    def get_all(self) -> Dict[str, str]:
        """Get all settings as dict."""
        result = dict(self.DEFAULTS)
        result.update(self._cache)
        return result
    
    def reset_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        for key, value in self.DEFAULTS.items():
            self.set(key, value)
    
    def get_dictation_hotkey(self) -> str:
        """Get the dictation hotkey pattern."""
        return self.get("hotkey_dictate", "<ctrl>+<alt>")
    
    def set_dictation_hotkey(self, hotkey: str, label: str) -> None:
        """Set the dictation hotkey."""
        self.set("hotkey_dictate", hotkey)
        self.set("hotkey_dictate_label", label)
    
    def get_dictation_mode(self) -> str:
        """Get dictation mode: 'hold' or 'toggle'."""
        return self.get("hotkey_mode", "hold")
    
    def set_dictation_mode(self, mode: str) -> None:
        """Set dictation mode."""
        if mode in ("hold", "toggle"):
            self.set("hotkey_mode", mode)
