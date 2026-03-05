"""Main application entry point."""
import sys
import uuid
import argparse
import logging
import platform
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QObject, pyqtSignal, QThread

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import APP_NAME, APP_VERSION, ensure_directories, setup_logging, get_logger
from src.db.models import init_db
from src.db.repository import HistoryRepository
from src.service.transcriber import Transcriber
from src.service.audio_capture import AudioCapture
from src.service.formatter import Formatter
from src.service.scheduler import scheduler
from src.injection.hotkey import HotkeyListener
from src.injection.text_injector import TextInjector


def check_accessibility_permission() -> bool:
    """Check if the app has macOS Accessibility permissions.
    
    Returns:
        True if Accessibility is granted, False otherwise.
    """
    if platform.system() != 'Darwin':
        # Not macOS - assume permissions are fine
        return True
    
    try:
        import ctypes
        import ctypes.util
        
        # Load ApplicationServices framework
        app_services = ctypes.cdll.LoadLibrary(
            ctypes.util.find_library('ApplicationServices')
        )
        
        # AXIsProcessTrusted() returns 1 if the process is trusted
        app_services.AXIsProcessTrusted.restype = ctypes.c_bool
        return app_services.AXIsProcessTrusted()
    except Exception:
        # If we can't check, assume it's fine
        return True


def prompt_accessibility_permission(parent=None) -> bool:
    """Show a dialog prompting the user to enable Accessibility.
    
    Args:
        parent: Parent widget for the dialog.
    
    Returns:
        True if user acknowledges, False if they cancel.
    """
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle("Accessibility Permission Required")
    msg.setText(
        "Mouth requires Accessibility permission to inject text "
        "into other applications."
    )
    msg.setInformativeText(
        "To enable:\n"
        "1. Open System Settings → Privacy & Security → Accessibility\n"
        "2. Click the '+' button and add this application\n"
        "3. Restart Mouth\n\n"
        "The app will continue, but text injection may not work. "
        "Transcripts will be copied to clipboard instead."
    )
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    return msg.exec() == QMessageBox.StandardButton.Ok

class TranscriptionWorker(QThread):
    """Background worker for transcription."""
    finished = pyqtSignal(str, str, float, str)  # raw_text, formatted_text, duration, language
    error = pyqtSignal(str)
    
    def __init__(self, audio_path: str, transcriber: Transcriber, formatter: Formatter):
        super().__init__()
        self.audio_path = audio_path
        self.transcriber = transcriber
        self.formatter = formatter
    
    def run(self):
        import os
        try:
            result = self.transcriber.transcribe(self.audio_path)
            raw_text = self.transcriber.get_transcript_text(result)
            formatted_text = self.formatter.format(raw_text)
            
            # Calculate duration from audio
            import wave
            with wave.open(self.audio_path, 'rb') as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                duration = frames / float(rate)
            
            language = result.get("language", "en")
            self.finished.emit(raw_text, formatted_text, duration, language)
            
            # Cleanup temp audio file
            os.unlink(self.audio_path)
        except Exception as e:
            self.error.emit(str(e))

class MyWhisperApp(QObject):
    """Main application controller."""
    
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    transcription_ready = pyqtSignal(str, str)  # raw_text, formatted_text
    
    def __init__(self):
        super().__init__()
        self.logger = get_logger('main')
        ensure_directories()
        init_db()
        
        self.transcriber = Transcriber()
        self.audio_capture = AudioCapture(on_level_callback=self._on_audio_level)
        self.formatter = Formatter()
        self.hotkey_listener = HotkeyListener(self.toggle_recording)
        self.history_repo = HistoryRepository()
        
        self.is_recording = False
        self._worker: Optional[TranscriptionWorker] = None
        self._audio_level = 0.0
        
    def start(self):
        """Start the application."""
        self.hotkey_listener.start()
        scheduler.start()
        self.logger.info(f"{APP_NAME} v{APP_VERSION} started")
        self.logger.info("Press Cmd+Shift+Space to start/stop recording")
    
    def _on_audio_level(self, level: float):
        """Handle audio level updates for visualization."""
        self._audio_level = level
    
    def toggle_recording(self):
        """Toggle recording state."""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()
    
    def start_recording(self):
        """Start audio capture."""
        self.is_recording = True
        self.audio_capture.start_recording()
        self.recording_started.emit()
        self.logger.debug("Recording started")
    
    def stop_recording(self):
        """Stop audio capture and transcribe."""
        self.is_recording = False
        audio_path = self.audio_capture.stop_recording()
        self.recording_stopped.emit()
        self.logger.debug("Recording stopped. Transcribing...")
        
        # Start transcription in background
        self._worker = TranscriptionWorker(
            audio_path, self.transcriber, self.formatter
        )
        self._worker.finished.connect(self._on_transcription_done)
        self._worker.error.connect(self._on_transcription_error)
        self._worker.start()
    
    def _on_transcription_done(self, raw_text: str, formatted_text: str, duration: float, language: str):
        """Handle completed transcription."""
        self.transcription_ready.emit(raw_text, formatted_text)
        
        # Inject into active application
        if TextInjector.inject(formatted_text):
            self.logger.info(f"Injected: {formatted_text[:50]}...")
        else:
            self.logger.warning("Injection failed - text copied to clipboard")
            import pyperclip
            pyperclip.copy(formatted_text)
        
        # Save to history
        self._save_to_history(raw_text, formatted_text, duration, language)
    
    def _on_transcription_error(self, error: str):
        """Handle transcription error."""
        self.logger.error(f"Transcription error: {error}")
    
    def _save_to_history(self, raw_text: str, formatted_text: str, duration: float, language: str):
        """Save transcription to history database."""
        self.history_repo.create(
            uuid=str(uuid.uuid4()),
            asr_text=raw_text,
            formattedText=formatted_text,
            durationSeconds=duration,
            numWords=len(formatted_text.split()),
            language=language,
            modelUsed=self.transcriber.model_name
        )
        self.logger.debug("Saved to history")

def main():
    """Application entry point."""
    # Parse arguments
    parser = argparse.ArgumentParser(description=f"{APP_NAME} - Speech-to-Text Application")
    parser.add_argument(
        "--version", action="store_true",
        help="Show version and exit"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug logging"
    )
    args = parser.parse_args()
    
    # Handle --version flag
    if args.version:
        print(f"{APP_NAME} v{APP_VERSION}")
        sys.exit(0)
    
    # Initialize logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(level=log_level)
    logger = get_logger('main')
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    # Check Accessibility permission on macOS
    if platform.system() == 'Darwin':
        if not check_accessibility_permission():
            logger.warning("Accessibility permission not granted")
            prompt_accessibility_permission()
        else:
            logger.debug("Accessibility permission granted")
    
    # Apply stylesheet
    from src.ui.styles import get_stylesheet
    app.setStyleSheet(get_stylesheet())
    
    # Create system tray icon
    tray_menu = QMenu()
    
    show_action = QAction("Show Window", app)
    quit_action = QAction("Quit", app)
    quit_action.triggered.connect(app.quit)
    
    tray_menu.addAction(show_action)
    tray_menu.addSeparator()
    tray_menu.addAction(quit_action)
    
    tray_icon = QSystemTrayIcon()
    icon_path = Path(__file__).parent.parent / "assets" / "logo.png"
    if icon_path.exists():
        tray_icon.setIcon(QIcon(str(icon_path)))
    else:
        # Fallback: create a simple colored icon
        from PyQt6.QtGui import QPixmap, QColor, QPainter
        px = QPixmap(22, 22)
        px.fill(QColor(0, 0, 0, 0))
        painter = QPainter(px)
        painter.setBrush(QColor("#EF4444"))
        painter.setPen(QColor("#EF4444"))
        painter.drawEllipse(3, 3, 16, 16)
        painter.end()
        tray_icon.setIcon(QIcon(px))
    tray_icon.setContextMenu(tray_menu)
    tray_icon.setToolTip(f"{APP_NAME}")
    tray_icon.show()
    
    # Start main app
    main_app = MyWhisperApp()
    main_app.start()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
