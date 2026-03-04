"""Main tabbed window."""
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel
)
from PyQt6.QtCore import Qt

from src.config import APP_NAME, DesignTokens
from src.ui.windows.home_tab import HomeTab
from src.ui.windows.dictionary_tab import DictionaryTab
from src.ui.windows.snippets_tab import SnippetsTab
from src.ui.windows.style_tab import StyleTab
from src.ui.windows.notes_tab import NotesTab

class MainWindow(QMainWindow):
    """Main application window with tabs."""
    
    def __init__(self, app_controller=None):
        super().__init__()
        self.app_controller = app_controller
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(800, 600)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the UI components."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Add tabs
        self.home_tab = HomeTab(self.app_controller)
        self.dictionary_tab = DictionaryTab()
        self.snippets_tab = SnippetsTab()
        self.style_tab = StyleTab()
        self.notes_tab = NotesTab()
        
        self.tabs.addTab(self.home_tab, "Home")
        self.tabs.addTab(self.dictionary_tab, "Dictionary")
        self.tabs.addTab(self.snippets_tab, "Snippets")
        self.tabs.addTab(self.style_tab, "Style")
        self.tabs.addTab(self.notes_tab, "Notes")
    
    def update_recording_state(self, is_recording: bool):
        """Update UI to reflect recording state."""
        self.home_tab.update_recording_state(is_recording)
    
    def add_transcript(self, raw_text: str, formatted_text: str):
        """Add a new transcript to the home tab."""
        self.home_tab.add_transcript(raw_text, formatted_text)
