"""PyQt6 stylesheets using design tokens."""
from src.config import DesignTokens

# Main application stylesheet
MAIN_STYLESHEET = f"""
QWidget {{
    font-family: {DesignTokens.FONT_FAMILY_SANS};
    font-size: {DesignTokens.FONT_SIZE_BODY};
    color: {DesignTokens.NEUTRAL_800};
}}

QMainWindow {{
    background-color: {DesignTokens.NEUTRAL_100};
}}

QTabWidget::pane {{
    border: 1px solid {DesignTokens.NEUTRAL_300};
    background-color: white;
}}

QTabBar::tab {{
    background-color: {DesignTokens.NEUTRAL_200};
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}}

QTabBar::tab:selected {{
    background-color: white;
    border-bottom: 2px solid {DesignTokens.ACCENT_IRIS};
}}

QPushButton {{
    background-color: {DesignTokens.ACCENT_IRIS};
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 6px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: #7C3AED;
}}

QPushButton:pressed {{
    background-color: #6D28D9;
}}

QTextEdit, QLineEdit {{
    border: 1px solid {DesignTokens.NEUTRAL_300};
    border-radius: 6px;
    padding: 8px;
    background-color: white;
}}

QTextEdit:focus, QLineEdit:focus {{
    border-color: {DesignTokens.ACCENT_IRIS};
}}

QListWidget {{
    border: 1px solid {DesignTokens.NEUTRAL_300};
    border-radius: 6px;
    background-color: white;
}}

QListWidget::item:selected {{
    background-color: {DesignTokens.ACCENT_IRIS};
    color: white;
}}

QLabel {{
    color: {DesignTokens.NEUTRAL_700};
}}

QLabel#heading {{
    font-size: {DesignTokens.FONT_SIZE_HEADING};
    font-weight: 600;
}}
"""

def get_stylesheet() -> str:
    """Return the main application stylesheet."""
    return MAIN_STYLESHEET
