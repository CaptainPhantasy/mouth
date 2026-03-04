"""Background job scheduler for backup and cleanup."""
import shutil
from datetime import datetime
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.config import BACKUP_DIR, DB_PATH, BACKUP_CRON, CLEANUP_CRON, CONSOLIDATION_CRON, ensure_directories, get_logger
from src.db.models import get_session, cleanup_old_history, Dictionary, DictionarySource
from src.db.repository import AdaptiveCorrectionRepository

logger = get_logger('scheduler')

class Scheduler:
    """Background job scheduler."""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self._started = False
    
    def start(self) -> None:
        """Start the scheduler."""
        if self._started:
            return
        
        # Daily backup at noon
        self.scheduler.add_job(
            self._backup_database,
            CronTrigger.from_crontab(BACKUP_CRON),
            id="db_backup",
            name="Database Backup"
        )
        
        # Daily cleanup at 3am
        self.scheduler.add_job(
            self._cleanup_history,
            CronTrigger.from_crontab(CLEANUP_CRON),
            id="history_cleanup",
            name="History Cleanup"
        )

        # Hourly adaptive correction consolidation
        self.scheduler.add_job(
            self._consolidate_adaptive_corrections,
            CronTrigger.from_crontab(CONSOLIDATION_CRON),
            id="adaptive_consolidation",
            name="Adaptive Correction Consolidation"
        )

        self.scheduler.start()
        self._started = True
        logger.info("Scheduler started: backup at 12:00, cleanup at 03:00, consolidation hourly")
    
    def stop(self) -> None:
        """Stop the scheduler."""
        if self._started:
            self.scheduler.shutdown()
            self._started = False
    
    def _backup_database(self) -> None:
        """Create database backup."""
        try:
            ensure_directories()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = BACKUP_DIR / f"mywhisper_{timestamp}.db"
            
            if DB_PATH.exists():
                shutil.copy2(DB_PATH, backup_path)
                logger.info(f"Database backed up to {backup_path}")
                
                # Prune old backups (keep last 30)
                self._prune_backups(keep=30)
        except Exception as e:
            logger.error(f"Backup failed: {e}")
    
    def _prune_backups(self, keep: int = 30) -> None:
        """Remove old backups, keeping most recent N."""
        backups = sorted(BACKUP_DIR.glob("mywhisper_*.db"), reverse=True)
        for old_backup in backups[keep:]:
            old_backup.unlink()
            logger.debug(f"Removed old backup: {old_backup}")
    
    def _cleanup_history(self) -> None:
        """Clean up old history records."""
        try:
            session = get_session()
            deleted = cleanup_old_history(session)
            logger.info(f"Cleaned up {deleted} old history records")
            
            # Vacuum database to reclaim space
            session.execute("VACUUM")
            session.commit()
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
    
    def _consolidate_adaptive_corrections(self) -> None:
        """Promote high-confidence adaptive corrections to permanent dictionary."""
        try:
            session = get_session()
            repo = AdaptiveCorrectionRepository(session)
            promotable = repo.get_promotable(min_frequency=10, min_confidence=0.8)

            promoted = 0
            for correction in promotable:
                # Check if already in dictionary
                existing = session.query(Dictionary).filter_by(
                    phrase=correction.pattern
                ).first()
                if existing:
                    repo.delete(correction.id)
                    continue

                # Create permanent dictionary entry
                entry = Dictionary(
                    phrase=correction.pattern,
                    replacement=correction.replacement,
                    source=DictionarySource.USER_EDITS,
                    manualEntry=False,
                )
                session.add(entry)
                repo.delete(correction.id)
                promoted += 1

            session.commit()
            if promoted:
                logger.info(f"Promoted {promoted} adaptive corrections to dictionary")
        except Exception as e:
            logger.error(f"Adaptive consolidation failed: {e}")

    def run_now(self, job_id: str) -> None:
        """Run a job immediately."""
        job = self.scheduler.get_job(job_id)
        if job:
            job.func()
        else:
            logger.warning(f"Job not found: {job_id}")

# Global scheduler instance
scheduler = Scheduler()
