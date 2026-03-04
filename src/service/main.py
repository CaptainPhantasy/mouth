"""Background service entry point."""
import sys
import logging
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import setup_logging, get_logger
from src.service.scheduler import scheduler

logger = get_logger('service_main')

def main():
    """Start the background service."""
    setup_logging()
    logger.info("Starting background service...")
    scheduler.start()
    
    try:
        # Keep running
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()

if __name__ == "__main__":
    if "--test" in sys.argv:
        setup_logging()
        logger.debug("Testing scheduler...")
        scheduler.start()
        logger.info("Scheduler started successfully")
        scheduler.stop()
        logger.info("Scheduler stopped successfully")
    else:
        main()
