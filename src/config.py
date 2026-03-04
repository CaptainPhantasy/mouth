"""Configuration constants for My_Whisper application."""
from pathlib import Path
from datetime import timedelta
import os
import logging
from logging.handlers import RotatingFileHandler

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
DEFAULT_MODEL = "small"  # Upgraded from "base" (74M) to "small" (244M) for 3x accuracy on technical speech
WHISPER_BACKEND = "faster-whisper"  # "faster-whisper" (recommended: 4x faster) or "openai-whisper" (fallback)
WHISPER_LANGUAGE = "en"  # Explicit language skips detection, saves time + improves accuracy
WHISPER_BEAM_SIZE = 5  # Beam search for better decoding of ambiguous technical terms
WHISPER_BEST_OF = 5  # Number of candidates to consider
WHISPER_VAD_FILTER = True  # Voice Activity Detection — filters silence, reduces hallucinations
WHISPER_VAD_MIN_SILENCE_MS = 500  # Minimum silence duration to split on
MODEL_DIR = Path("/opt/homebrew/Cellar/openai-whisper/20250625_3/libexec/lib64/python3.14/site-packages/whisper")

# Audio
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1024

# Hotkeys
HOTKEY_START_STOP = "<cmd>+<shift>+<space>"

# Database
DB_ECHO = False

# Streamlit
STREAMLIT_PORT = 8662

# Scheduler
BACKUP_CRON = "0 12 * * *"  # Daily at noon
CLEANUP_CRON = "0 3 * * *"  # Daily at 3am
CONSOLIDATION_CRON = "0 * * * *"  # Hourly — promote adaptive corrections to dictionary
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


# Logging configuration
LOG_FILE = LOG_DIR / "mouth.log"
LOG_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
LOG_BACKUP_COUNT = 3
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_logger_initialized = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure application-wide logging.
    
    Creates a rotating file logger that writes to ~/.mywhisper/logs/mouth.log
    with console output for errors.
    
    Args:
        level: Logging level (default: logging.INFO)
    
    Returns:
        Configured logger instance
    """
    global _logger_initialized
    
    if _logger_initialized:
        return logging.getLogger(APP_NAME)
    
    # Ensure log directory exists
    ensure_directories()
    
    # Create root logger for the app
    logger = logging.getLogger(APP_NAME)
    logger.setLevel(level)
    
    # Avoid duplicate handlers if called multiple times
    if logger.handlers:
        _logger_initialized = True
        return logger
    
    # File handler with rotation
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    # Console handler for errors only
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_formatter = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    _logger_initialized = True
    logger.debug(f"Logging initialized - writing to {LOG_FILE}")
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """Get a logger instance.
    
    Args:
        name: Module name (e.g., 'transcriber'). If None, returns app root logger.
    
    Returns:
        Logger instance
    """
    if name:
        return logging.getLogger(f"{APP_NAME}.{name}")
    return logging.getLogger(APP_NAME)
