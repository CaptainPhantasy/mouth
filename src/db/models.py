"""SQLAlchemy database models (mirroring Wispr Flow schema)."""
from datetime import datetime, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, Boolean, Enum, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import enum

from src.config import DB_PATH, DB_ECHO, HISTORY_RETENTION_DAYS

Base = declarative_base()

class ShareType(enum.Enum):
    """History share type enumeration."""
    YES = "yes"
    FEEDBACK = "feedback"
    NO = "no"

class History(Base):
    """Transcription history record (mirrors Wispr History table)."""
    __tablename__ = "History"
    
    id = Column(Integer, primary_key=True)
    transcriptEntityId = Column(String(36), unique=True, nullable=False, index=True)
    asrText = Column(Text, nullable=False)  # Raw ASR output
    formattedText = Column(Text)  # After dictionary/formatting
    pastedText = Column(Text)  # Final injected text
    language = Column(String(10))
    durationSeconds = Column(Float)
    numWords = Column(Integer)
    avgLogprob = Column(Float)
    modelUsed = Column(String(50))
    timestamp = Column(DateTime, default=datetime.utcnow)
    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    needsUploading = Column(Boolean, default=False)  # For future sync
    shareType = Column(Enum(ShareType), default=ShareType.NO)
    isFavorite = Column(Boolean, default=False)
    hotkey = Column(String(50), nullable=True)  # Custom hotkey for quick paste (e.g., "<cmd>+1")
    hotkeyLabel = Column(String(20), nullable=True)  # Display label (e.g., "Cmd+1")
    # Audio stored as path, not blob (cleanup managed by scheduler)
    audioPath = Column(String(512))
    
    __table_args__ = (
        Index('ix_history_timestamp', 'timestamp'),
        Index('ix_history_numwords', 'numWords'),
        Index('ix_history_hotkey', 'hotkey'),
    )

class DictionarySource(enum.Enum):
    """Dictionary entry source enumeration."""
    DEFAULT = "DEFAULT"
    MANUAL = "MANUAL"
    APP_CONTEXT = "APP_CONTEXT"
    USER_EDITS = "USER_EDITS"

class Dictionary(Base):
    """Custom dictionary entries for text replacement (mirrors Wispr Dictionary)."""
    __tablename__ = "Dictionary"
    
    id = Column(Integer, primary_key=True)
    phrase = Column(String(255), nullable=False, unique=True)
    replacement = Column(String(255), nullable=False)
    source = Column(Enum(DictionarySource), default=DictionarySource.MANUAL)
    manualEntry = Column(Boolean, default=True)
    frequencyUsed = Column(Integer, default=0)
    isSnippet = Column(Boolean, default=False)
    isEnabled = Column(Boolean, default=True)
    isDeleted = Column(Boolean, default=False)
    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Notes(Base):
    """Personal notes workspace (mirrors Wispr Notes)."""
    __tablename__ = "Notes"
    
    id = Column(Integer, primary_key=True)
    title = Column(String(255))
    content = Column(Text)
    contentPreview = Column(String(255))  # First 255 chars
    createdAt = Column(DateTime, default=datetime.utcnow)
    modifiedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    synced = Column(Boolean, default=True)  # Always true for local-only
    isDeleted = Column(Boolean, default=False)

class AdaptiveCorrection(Base):
    """Adaptive corrections learned from user edits."""
    __tablename__ = "AdaptiveCorrections"

    id = Column(Integer, primary_key=True)
    original_text = Column(Text, nullable=False)
    corrected_text = Column(Text, nullable=False)
    pattern = Column(String(255))
    replacement = Column(String(255))
    frequency = Column(Integer, default=1)
    confidence = Column(Float, default=0.5)
    source = Column(String(50), default="user_correction")
    createdAt = Column(DateTime, default=datetime.utcnow)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index('ix_adaptive_pattern', 'pattern'),
    )


class Setting(Base):
    """Application settings key-value store."""
    __tablename__ = "Settings"
    
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Database engine and session
engine = None
SessionLocal = None

def init_db():
    """Initialize database engine and create tables."""
    global engine, SessionLocal
    from src.config import ensure_directories
    ensure_directories()
    
    engine = create_engine(f"sqlite:///{DB_PATH}", echo=DB_ECHO)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine

def get_session():
    """Get a database session."""
    if SessionLocal is None:
        init_db()
    return SessionLocal()

def cleanup_old_history(session) -> int:
    """Delete history records older than retention period.
    
    Returns count of deleted records.
    """
    cutoff = datetime.utcnow() - timedelta(days=HISTORY_RETENTION_DAYS)
    deleted = session.query(History).filter(
        History.timestamp < cutoff,
        History.isFavorite == False
    ).delete()
    session.commit()
    return deleted
