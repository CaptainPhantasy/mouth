"""Snippets manager tab."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QDialog, QFormLayout, QTextEdit
)
from PyQt6.QtCore import Qt

from src.config import DesignTokens
from src.db.repository import DictionaryRepository

class AddSnippetDialog(QDialog):
    """Dialog for adding a new snippet."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Snippet")
        self.setMinimumWidth(500)
        
        layout = QFormLayout(self)
        
        self.trigger_input = QLineEdit()
        self.trigger_input.setPlaceholderText("Trigger phrase (e.g., 'addr')")
        layout.addRow("Trigger:", self.trigger_input)
        
        self.content_input = QTextEdit()
        self.content_input.setPlaceholderText("Snippet content")
        self.content_input.setMaximumHeight(150)
        layout.addRow("Content:", self.content_input)
        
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
        return self.trigger_input.text(), self.content_input.toPlainText()

class SnippetsTab(QWidget):
    """Snippets management tab."""
    
    def __init__(self):
        super().__init__()
        self.repo = DictionaryRepository()
        self._setup_ui()
        self._load_snippets()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Header
        header = QHBoxLayout()
        label = QLabel("Text Snippets")
        label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        header.addWidget(label)
        
        header.addStretch()
        
        add_btn = QPushButton("Add Snippet")
        add_btn.clicked.connect(self._add_snippet)
        header.addWidget(add_btn)
        
        layout.addLayout(header)
        
        # Snippet list
        self.snippet_list = QListWidget()
        layout.addWidget(self.snippet_list)
        
        # Actions
        action_layout = QHBoxLayout()
        
        delete_btn = QPushButton("Delete Selected")
        delete_btn.clicked.connect(self._delete_selected)
        action_layout.addWidget(delete_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
    
    def _load_snippets(self):
        """Load snippets from database."""
        self.snippet_list.clear()
        entries = self.repo.get_all_enabled()
        
        # Filter to snippets only
        for entry in entries:
            if entry.isSnippet:
                text = f"{entry.phrase} → {entry.replacement[:50]}..."
                if entry.frequencyUsed:
                    text += f" (used {entry.frequencyUsed}x)"
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, entry.phrase)
                self.snippet_list.addItem(item)
    
    def _add_snippet(self):
        """Add a new snippet."""
        dialog = AddSnippetDialog(self)
        if dialog.exec():
            trigger, content = dialog.get_values()
            if trigger and content:
                self.repo.add_manual(trigger, content, is_snippet=True)
                self._load_snippets()
    
    def _delete_selected(self):
        """Delete selected snippet."""
        item = self.snippet_list.currentItem()
        if item:
            phrase = item.data(Qt.ItemDataRole.UserRole)
            self.repo.delete(phrase)
            self._load_snippets()
