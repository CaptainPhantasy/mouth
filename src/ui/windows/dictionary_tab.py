"""Dictionary manager tab."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QDialog, QFormLayout
)
from PyQt6.QtCore import Qt

from src.config import DesignTokens
from src.db.repository import DictionaryRepository
from src.service.formatter import Formatter

class AddEntryDialog(QDialog):
    """Dialog for adding a new dictionary entry."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Dictionary Entry")
        self.setMinimumWidth(400)
        
        layout = QFormLayout(self)
        
        self.phrase_input = QLineEdit()
        self.phrase_input.setPlaceholderText("Phrase to replace")
        layout.addRow("Phrase:", self.phrase_input)
        
        self.replacement_input = QLineEdit()
        self.replacement_input.setPlaceholderText("Replacement text")
        layout.addRow("Replacement:", self.replacement_input)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addRow(btn_layout)
    
    def get_values(self):
        """Return entered values."""
        return self.phrase_input.text(), self.replacement_input.text()

class DictionaryTab(QWidget):
    """Dictionary management tab."""
    
    def __init__(self):
        super().__init__()
        self.repo = DictionaryRepository()
        self._setup_ui()
        self._load_entries()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Header
        header = QHBoxLayout()
        label = QLabel("Dictionary Entries")
        label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        header.addWidget(label)
        
        header.addStretch()
        
        add_btn = QPushButton("Add Entry")
        add_btn.clicked.connect(self._add_entry)
        header.addWidget(add_btn)
        
        layout.addLayout(header)
        
        # Entry list
        self.entry_list = QListWidget()
        layout.addWidget(self.entry_list)
        
        # Actions
        action_layout = QHBoxLayout()
        
        delete_btn = QPushButton("Delete Selected")
        delete_btn.clicked.connect(self._delete_selected)
        action_layout.addWidget(delete_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
    
    def _load_entries(self):
        """Load dictionary entries."""
        self.entry_list.clear()
        entries = self.repo.get_all_enabled()
        
        for entry in entries:
            text = f"{entry.phrase} → {entry.replacement}"
            if entry.frequencyUsed:
                text += f" (used {entry.frequencyUsed}x)"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, entry.phrase)
            self.entry_list.addItem(item)
    
    def _add_entry(self):
        """Add a new dictionary entry."""
        dialog = AddEntryDialog(self)
        if dialog.exec():
            phrase, replacement = dialog.get_values()
            if phrase and replacement:
                self.repo.add_manual(phrase, replacement)
                self._load_entries()
    
    def _delete_selected(self):
        """Delete selected entry."""
        item = self.entry_list.currentItem()
        if item:
            phrase = item.data(Qt.ItemDataRole.UserRole)
            self.repo.delete(phrase)
            self._load_entries()
