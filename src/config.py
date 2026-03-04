"""Configuration constants for My_Whisper application."""
from pathlib import Path
from datetime import timedelta
import os

# Application
APP_NAME = "My_Whisper"
APP_VERSION = "1.0.0"

# Paths
HOME = Path.home()
APP_DIR = HOME / ".mywhisper"
DB_PATH = APP_DIR / "mywhisper.db"
BACKUP_DIR = APP_DIR / "backups"
LOG_DIR = APP_DIR / "logs"

# Whisper
DEFAULT_MODEL = "base"
MODEL_DIR = Path("/opt/homebrew/Cellar/openai-whisper/20250625_3/libexec/lib64/python3.14/site-packages/whisper")

# Audio
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1024

# Hotkeys
HOTKEY_START_STOP = "<cmd>+<shift>+<space>"

# Database
DB_ECHO = False

# Scheduler
BACKUP_CRON = "0 12 * * *"  # Daily at noon
CLEANUP_CRON = "0 3 * * *"  # Daily at 3am
HISTORY_RETENTION_DAYS = 14

# Design Tokens (Mouth)
class DesignTokens:
    """Design tokens for consistent UI styling."""
    # Neutral palette
    NEUTRAL_100 = "#FAFAFA"
    NEUTRAL_200 = "#E5E5E5"
    NEUTRAL_300 = "#D4D4D4"
    NEUTRAL_400 = "#A3A3A3"
    NEUTRAL_500 = "#737373"
    NEUTRAL_600 = "#525252"
    NEUTRAL_700 = "#404040"
    NEUTRAL_800 = "#262626"
    NEUTRAL_900 = "#171717"
    
    # Accent colors
    ACCENT_PINK = "#FF6B9D"
    ACCENT_IRIS = "#8B5CF6"
    ACCENT_CHORD = "#10B981"
    ACCENT_FATHOM = "#3B82F6"
    
    # Typography
    FONT_FAMILY_SANS = "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    FONT_FAMILY_MONO = "JetBrains Mono, Menlo, monospace"
    FONT_SIZE_BODY = "14px"
    FONT_SIZE_BODY_LG = "18px"
    FONT_SIZE_HEADING = "24px"
    FONT_SIZE_HEADING_LG = "32px"
    
    # Spacing
    SPACING_XS = "4px"
    SPACING_SM = "8px"
    SPACING_MD = "16px"
    SPACING_LG = "24px"
    SPACING_XL = "32px"

def ensure_directories():
    """Create application directories if they don't exist."""
    for path in [APP_DIR, BACKUP_DIR, LOG_DIR]:
        path.mkdir(parents=True, exist_ok=True)
