"""UI entry point for testing."""
import sys
import logging
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.main import main

logger = logging.getLogger('My_Whisper.ui_main')

if __name__ == "__main__":
    if "--test-ui" in sys.argv:
        logger.info("UI test mode - launching application...")
    main()
