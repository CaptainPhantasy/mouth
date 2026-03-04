"""Audio waveform visualizer widget."""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen

from src.config import DesignTokens

class WaveformWidget(QWidget):
    """Real-time audio level visualization."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._level = 0.0
        self._peaks = [0.0] * 50
        self.setMinimumHeight(60)
        self.setMaximumHeight(80)
        
        # Animation timer
        self._timer = QTimer()
        self._timer.timeout.connect(self._decay)
    
    def set_level(self, level: float):
        """Set current audio level (0.0 - 1.0)."""
        self._level = max(0.0, min(1.0, level))
        self._peaks.append(self._level)
        self._peaks.pop(0)
        self.update()
    
    def start(self):
        """Start visualization."""
        self._timer.start(50)
    
    def stop(self):
        """Stop visualization."""
        self._timer.stop()
        self._level = 0.0
        self._peaks = [0.0] * 50
        self.update()
    
    def _decay(self):
        """Apply decay to level."""
        if self._level > 0:
            self._level *= 0.95
            if self._level < 0.01:
                self._level = 0
            self.update()
    
    def paintEvent(self, event):
        """Draw the waveform."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Background
        painter.fillRect(self.rect(), QColor(DesignTokens.NEUTRAL_100))
        
        # Draw bars
        bar_width = self.width() / len(self._peaks) - 2
        center_y = self.height() / 2
        
        for i, peak in enumerate(self._peaks):
            x = i * (bar_width + 2)
            height = peak * (self.height() - 10)
            
            # Color based on level
            if peak > 0.8:
                color = QColor(DesignTokens.ACCENT_PINK)
            elif peak > 0.5:
                color = QColor(DesignTokens.ACCENT_IRIS)
            else:
                color = QColor(DesignTokens.ACCENT_CHORD)
            
            painter.fillRect(
                int(x),
                int(center_y - height / 2),
                int(bar_width),
                int(height),
                color
            )
