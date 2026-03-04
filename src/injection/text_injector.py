"""Inject text into active application via clipboard."""
import subprocess
import time
import pyperclip
import logging
from typing import Optional

logger = logging.getLogger('My_Whisper.injector')

class TextInjector:
    """Inject text into the currently focused application."""
    
    @staticmethod
    def inject(text: str, delay: float = 0.1) -> bool:
        """
        Inject text by copying to clipboard and simulating Cmd+V.
        
        Args:
            text: Text to inject
            delay: Delay between copy and paste (seconds)
        
        Returns:
            True if injection succeeded
        """
        try:
            # Save current clipboard
            old_clipboard = None
            try:
                old_clipboard = pyperclip.paste()
            except:
                pass
            
            # Set new clipboard content
            pyperclip.copy(text)
            time.sleep(delay)
            
            # Simulate Cmd+V using AppleScript
            script = '''
            tell application "System Events"
                keystroke "v" using command down
            end tell
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
                text=True
            )
            
            # Restore old clipboard after delay
            time.sleep(0.2)
            if old_clipboard:
                try:
                    pyperclip.copy(old_clipboard)
                except:
                    pass
            
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Injection failed: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Injection failed: {e}")
            return False
    
    @staticmethod
    def test_injection() -> bool:
        """Test injection capability (requires user to focus a text field)."""
        test_text = "【MY_WHISPER_TEST】"
        return TextInjector.inject(test_text)
