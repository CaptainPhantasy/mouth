"""System tray icon handler."""
from pathlib import Path
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import pyqtSignal, QObject

from src.config import APP_NAME

class TrayIcon(QObject):
    """System tray icon manager."""

    show_window = pyqtSignal()
    quit_app = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tray = QSystemTrayIcon()
        icon_path = Path(__file__).parent.parent.parent / "assets" / "logo.png"
        if icon_path.exists():
            self.tray.setIcon(QIcon(str(icon_path)))
        self.tray.setToolTip(APP_NAME)
        self._setup_menu()
    
    def _setup_menu(self):
        """Setup context menu."""
        menu = QMenu()
        
        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self.show_window.emit)
        menu.addAction(show_action)
        
        menu.addSeparator()
        
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_app.emit)
        menu.addAction(quit_action)
        
        self.tray.setContextMenu(menu)
    
    def show(self):
        """Show tray icon."""
        self.tray.show()
    
    def hide(self):
        """Hide tray icon."""
        self.tray.hide()
    
    def set_recording(self, is_recording: bool):
        """Update tray icon to show recording state."""
        if is_recording:
            self.tray.setToolTip(f"{APP_NAME} - Recording...")
        else:
            self.tray.setToolTip(APP_NAME)
