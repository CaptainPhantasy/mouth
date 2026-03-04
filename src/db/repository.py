"""Data access layer for all models."""
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_

from src.db.models import History, Dictionary, Notes, Setting, AdaptiveCorrection, ShareType, DictionarySource, get_session

class HistoryRepository:
    """Repository for History operations."""
    
    def __init__(self, session: Session = None):
        self.session = session or get_session()
    
    def create(self, uuid: str, asr_text: str, **kwargs) -> History:
        """Create a new history record."""
        record = History(
            transcriptEntityId=uuid,
            asrText=asr_text,
            **kwargs
        )
        self.session.add(record)
        self.session.commit()
        return record
    
    def get_by_uuid(self, uuid: str) -> Optional[History]:
        """Get history by UUID."""
        return self.session.query(History).filter_by(transcriptEntityId=uuid).first()
    
    def get_recent(self, limit: int = 50) -> List[History]:
        """Get recent history records."""
        return self.session.query(History).order_by(
            History.timestamp.desc()
        ).limit(limit).all()
    
    def search(self, query: str, limit: int = 50) -> List[History]:
        """Search history by text content."""
        return self.session.query(History).filter(
            or_(
                History.asrText.contains(query),
                History.formattedText.contains(query)
            )
        ).order_by(History.timestamp.desc()).limit(limit).all()
    
    def update(self, uuid: str, **kwargs) -> Optional[History]:
        """Update history record."""
        record = self.get_by_uuid(uuid)
        if record:
            for key, value in kwargs.items():
                setattr(record, key, value)
            self.session.commit()
        return record

class DictionaryRepository:
    """Repository for Dictionary operations."""
    
    def __init__(self, session: Session = None):
        self.session = session or get_session()
    
    def get_all_enabled(self) -> List[Dictionary]:
        """Get all enabled dictionary entries."""
        return self.session.query(Dictionary).filter(
            Dictionary.isEnabled == True,
            Dictionary.isDeleted == False
        ).all()
    
    def add_manual(self, phrase: str, replacement: str, is_snippet: bool = False) -> Dictionary:
        """Add a manual dictionary entry."""
        entry = Dictionary(
            phrase=phrase,
            replacement=replacement,
            source=DictionarySource.MANUAL,
            manualEntry=True,
            isSnippet=is_snippet
        )
        self.session.add(entry)
        self.session.commit()
        return entry
    
    def increment_frequency(self, phrase: str) -> None:
        """Increment usage frequency for a phrase."""
        entry = self.session.query(Dictionary).filter_by(phrase=phrase).first()
        if entry:
            entry.frequencyUsed = (entry.frequencyUsed or 0) + 1
            self.session.commit()
    
    def delete(self, phrase: str) -> bool:
        """Soft-delete a dictionary entry."""
        entry = self.session.query(Dictionary).filter_by(phrase=phrase).first()
        if entry:
            entry.isDeleted = True
            entry.isEnabled = False
            self.session.commit()
            return True
        return False

class AdaptiveCorrectionRepository:
    """Repository for adaptive correction operations."""

    def __init__(self, session: Session = None):
        self.session = session or get_session()

    def record_correction(self, original: str, corrected: str,
                          pattern: str = None, replacement: str = None,
                          source: str = "user_correction") -> AdaptiveCorrection:
        """Upsert a correction — increment frequency if pattern exists."""
        if pattern and replacement:
            existing = self.session.query(AdaptiveCorrection).filter_by(
                pattern=pattern, replacement=replacement
            ).first()
            if existing:
                existing.frequency = (existing.frequency or 1) + 1
                existing.confidence = min(1.0, existing.confidence + 0.1)
                existing.updatedAt = datetime.utcnow()
                self.session.commit()
                return existing

        entry = AdaptiveCorrection(
            original_text=original,
            corrected_text=corrected,
            pattern=pattern,
            replacement=replacement,
            source=source,
        )
        self.session.add(entry)
        self.session.commit()
        return entry

    def get_active_corrections(self, min_frequency: int = 2) -> List[AdaptiveCorrection]:
        """Get corrections that have been seen enough times to apply."""
        return self.session.query(AdaptiveCorrection).filter(
            AdaptiveCorrection.frequency >= min_frequency,
            AdaptiveCorrection.pattern.isnot(None),
            AdaptiveCorrection.replacement.isnot(None),
        ).all()

    def get_promotable(self, min_frequency: int = 10,
                       min_confidence: float = 0.8) -> List[AdaptiveCorrection]:
        """Get corrections ready for permanent dictionary promotion."""
        return self.session.query(AdaptiveCorrection).filter(
            AdaptiveCorrection.frequency >= min_frequency,
            AdaptiveCorrection.confidence >= min_confidence,
            AdaptiveCorrection.pattern.isnot(None),
            AdaptiveCorrection.replacement.isnot(None),
        ).all()

    def delete(self, correction_id: int) -> bool:
        """Delete a correction by ID."""
        entry = self.session.query(AdaptiveCorrection).filter_by(id=correction_id).first()
        if entry:
            self.session.delete(entry)
            self.session.commit()
            return True
        return False


class NotesRepository:
    """Repository for Notes operations."""
    
    def __init__(self, session: Session = None):
        self.session = session or get_session()
    
    def get_all(self) -> List[Notes]:
        """Get all non-deleted notes."""
        return self.session.query(Notes).filter(
            Notes.isDeleted == False
        ).order_by(Notes.modifiedAt.desc()).all()
    
    def create(self, title: str, content: str) -> Notes:
        """Create a new note."""
        preview = content[:255] if content else ""
        note = Notes(title=title, content=content, contentPreview=preview)
        self.session.add(note)
        self.session.commit()
        return note
    
    def update(self, note_id: int, **kwargs) -> Optional[Notes]:
        """Update a note."""
        note = self.session.query(Notes).filter_by(id=note_id).first()
        if note:
            if 'content' in kwargs:
                kwargs['contentPreview'] = kwargs['content'][:255]
            for key, value in kwargs.items():
                setattr(note, key, value)
            self.session.commit()
        return note
