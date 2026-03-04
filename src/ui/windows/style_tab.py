"""Writing style settings tab."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QCheckBox, QGroupBox, QFormLayout
)
from PyQt6.QtCore import Qt

from src.config import DesignTokens

class StyleTab(QWidget):
    """Writing style settings tab."""
    
    def __init__(self):
        super().__init__()
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Title
        label = QLabel("Writing Style Preferences")
        label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        layout.addWidget(label)
        
        # Punctuation group
        punct_group = QGroupBox("Punctuation")
        punct_layout = QFormLayout(punct_group)
        
        self.auto_punct = QCheckBox("Enable automatic punctuation")
        self.auto_punct.setChecked(True)
        punct_layout.addRow(self.auto_punct)
        
        self.smart_quotes = QCheckBox("Use smart quotes")
        self.smart_quotes.setChecked(True)
        punct_layout.addRow(self.smart_quotes)
        
        layout.addWidget(punct_group)
        
        # Formatting group
        format_group = QGroupBox("Formatting")
        format_layout = QFormLayout(format_group)
        
        self.capitalization = QComboBox()
        self.capitalization.addItems([
            "Preserve original",
            "Sentence case",
            "Title Case",
            "lowercase"
        ])
        format_layout.addRow("Capitalization:", self.capitalization)
        
        self.number_format = QComboBox()
        self.number_format.addItems([
            "Automatic",
            "Words to digits",
            "Digits to words"
        ])
        format_layout.addRow("Number format:", self.number_format)
        
        layout.addWidget(format_group)
        
        # Output group
        output_group = QGroupBox("Output")
        output_layout = QFormLayout(output_group)
        
        self.auto_inject = QCheckBox("Automatically inject text after transcription")
        self.auto_inject.setChecked(True)
        output_layout.addRow(self.auto_inject)
        
        self.copy_to_clipboard = QCheckBox("Also copy to clipboard")
        self.copy_to_clipboard.setChecked(True)
        output_layout.addRow(self.copy_to_clipboard)
        
        layout.addWidget(output_group)
        
        layout.addStretch()
        
        # Save button
        save_btn = QPushButton("Save Preferences")
        layout.addWidget(save_btn)
