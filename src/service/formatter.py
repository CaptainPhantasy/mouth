"""Text formatting with dictionary replacements.

This module provides text formatting for STT transcripts with:
- Basic single-pass dictionary replacement (legacy)
- Enhanced multi-pass formatting with phonetic aliases
- 10x Robust Vibe Coding formatter with context detection
- Persistent adaptive learning from user corrections

To use the 10x robust formatter (recommended):
    from src.service.formatter import Formatter
    formatter = Formatter(use_vibe=True)

To use basic formatting only:
    formatter = Formatter(use_vibe=False)
"""
import re
import logging
from typing import Dict, Optional
from sqlalchemy.orm import Session
from src.db.repository import DictionaryRepository, AdaptiveCorrectionRepository

logger = logging.getLogger('My_Whisper.formatter')

# Feature flags
USE_ENHANCED_FORMATTER = True
USE_VIBE_FORMATTER = True  # Enable 10x robust Vibe Coding


class Formatter:
    """Apply dictionary replacements to transcripts.
    
    Supports three formatting modes:
    1. Vibe (default): 10x robust formatter with context detection
    2. Enhanced: Multi-pass with phonetic corrections
    3. Basic: Single-pass dictionary replacement
    
    Usage:
        formatter = Formatter()  # Uses vibe formatter by default
        formatter = Formatter(use_vibe=False)  # Uses enhanced/basic
        result = formatter.format("super fluid python")
    """
    
    def __init__(self, use_vibe: Optional[bool] = None, session: Optional[Session] = None):
        """Initialize formatter.

        Args:
            use_vibe: If True, use 10x robust vibe formatter.
                     If None, uses USE_VIBE_FORMATTER setting.
            session: SQLAlchemy session for adaptive learning persistence.
        """
        self._use_vibe = use_vibe if use_vibe is not None else USE_VIBE_FORMATTER
        self._session = session
        self._regex_cache: Optional[re.Pattern] = None
        self._replacement_map: Dict[str, str] = {}
        self._cache_valid = False
        self._vibe_formatter = None
        self._adaptive_repo = None

        if self._session:
            self._adaptive_repo = AdaptiveCorrectionRepository(self._session)

        if self._use_vibe:
            self._init_vibe_formatter()
    
    def _init_vibe_formatter(self):
        """Initialize the 10x robust vibe formatter with persistent adaptive corrections."""
        try:
            from src.service.vibe_formatter import EnhancedVibeFormatter

            # Load user dictionary from database
            user_dict = self._load_user_dictionary()
            self._vibe_formatter = EnhancedVibeFormatter(user_dictionary=user_dict)

            # Boot-time load: populate adaptive dictionary from DB
            if self._adaptive_repo:
                try:
                    active = self._adaptive_repo.get_active_corrections(min_frequency=2)
                    for correction in active:
                        self._vibe_formatter._adaptive_dictionary[correction.pattern] = correction.replacement
                    if active:
                        logger.info(f"Loaded {len(active)} adaptive corrections from DB")
                except Exception as e:
                    logger.warning(f"Failed to load adaptive corrections: {e}")
        except ImportError:
            # Fallback if vibe_formatter not available
            self._use_vibe = False
    
    def _load_user_dictionary(self) -> Dict[str, str]:
        """Load user dictionary entries from database."""
        try:
            repo = DictionaryRepository()
            entries = repo.get_all_enabled()
            return {entry.phrase: entry.replacement for entry in entries}
        except Exception:
            return {}
    
    def _build_regex(self) -> tuple:
        """Build regex pattern from dictionary entries."""
        repo = DictionaryRepository()
        entries = repo.get_all_enabled()
        
        patterns = []
        self._replacement_map = {}
        
        for entry in entries:
            escaped = re.escape(entry.phrase)
            patterns.append(escaped)
            self._replacement_map[entry.phrase.lower()] = entry.replacement
        
        # Sort by length (longest first) to match longer phrases first
        patterns.sort(key=len, reverse=True)
        
        if patterns:
            combined = "|".join(f"({p})" for p in patterns)
            return re.compile(combined, re.IGNORECASE), self._replacement_map
        return None, {}
    
    def format(self, text: str) -> str:
        """Apply formatting to text.
        
        Args:
            text: Raw transcript text
            
        Returns:
            Formatted text with corrections applied
        """
        if self._use_vibe and self._vibe_formatter:
            return self._vibe_formatter.format(text)
        
        if USE_ENHANCED_FORMATTER:
            return self._format_enhanced(text)
        return self._format_basic(text)
    
    def _format_basic(self, text: str) -> str:
        """Original single-pass dictionary replacement."""
        if not self._cache_valid:
            self._regex_cache, self._replacement_map = self._build_regex()
            self._cache_valid = True
        
        if self._regex_cache is None:
            return text
        
        repo = DictionaryRepository()
        
        def replacer(match):
            matched = match.group(0)
            key = matched.lower()
            if key in self._replacement_map:
                repo.increment_frequency(matched)
                return self._replacement_map[key]
            return matched
        
        return self._regex_cache.sub(replacer, text)
    
    def _format_enhanced(self, text: str) -> str:
        """Multi-pass formatting for developer workflows."""
        # Phonetic aliases (common Whisper misrecognitions)
        phonetic_aliases = [
            (r'\bfoil\b', 'Floyd'),
            (r'\bsuperfoil\b', 'SuperFloyd'), 
            (r'\bsuper\s+foil\b', 'SuperFloyd'),
            (r'\bsuper\s+fluid\b', 'SuperFloyd'),
            (r'\bhython\b', 'Python'),
        ]
        
        # Symbol mappings
        symbol_replacements = {
            'forward slash': '/',
            'backslash': '\\',
            'underscore': '_',
            'colon': ':',
            'period': '.',
            'dash': '-',
            'hash': '#',
            'asterisk': '*',
            'tilde': '~',
        }
        
        # Pass 1: Phonetic corrections
        for pattern, replacement in phonetic_aliases:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        # Pass 2: Symbol expansion
        lower_text = text.lower()
        for spoken, symbol in symbol_replacements.items():
            if spoken in lower_text:
                pattern = re.compile(rf'\b{re.escape(spoken)}\b', re.IGNORECASE)
                text = pattern.sub(symbol, text)
                lower_text = text.lower()
        
        # Pass 3: Dictionary replacements
        text = self._format_basic(text)
        
        # Pass 4: Cleanup
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\s+([.,!?;:])', r'\1', text)
        
        return text.strip()
    
    def learn_from_correction(self, original: str, corrected: str) -> bool:
        """Learn from user correction for adaptive improvement (in-memory only).

        Only available when using vibe formatter.

        Args:
            original: Original formatted text
            corrected: User-corrected text

        Returns:
            True if a pattern was learned, False otherwise
        """
        if self._use_vibe and self._vibe_formatter:
            result = self._vibe_formatter.learn_from_correction(original, corrected)
            return result is not None
        return False

    def persist_correction(self, original: str, corrected: str) -> bool:
        """Learn from correction AND persist to database.

        This is the primary entry point for the adaptive learning pipeline.
        It updates both the in-memory dictionary and the persistent DB store.

        Args:
            original: Original formatted text
            corrected: User-corrected text

        Returns:
            True if correction was recorded
        """
        if original == corrected:
            return False

        # In-memory learning
        self.learn_from_correction(original, corrected)

        # Persist to DB
        if self._adaptive_repo:
            try:
                # Extract simple word-level pattern
                orig_words = set(original.lower().split())
                corr_words = set(corrected.lower().split())
                removed = orig_words - corr_words
                added = corr_words - orig_words

                pattern = None
                replacement = None
                if len(removed) == 1 and len(added) == 1:
                    pattern = removed.pop()
                    replacement = added.pop()

                self._adaptive_repo.record_correction(
                    original=original,
                    corrected=corrected,
                    pattern=pattern,
                    replacement=replacement,
                )
                logger.info(f"Persisted correction: '{pattern}' -> '{replacement}'")
                return True
            except Exception as e:
                logger.error(f"Failed to persist correction: {e}")
                return False
        return False
    
    def get_stats(self) -> Dict:
        """Get formatter statistics.
        
        Returns:
            Dictionary with formatter stats including entry counts
        """
        if self._use_vibe and self._vibe_formatter:
            return self._vibe_formatter.get_stats()
        
        return {
            'mode': 'enhanced' if USE_ENHANCED_FORMATTER else 'basic',
            'cache_valid': self._cache_valid,
        }
    
    def invalidate_cache(self) -> None:
        """Mark cache as invalid (call after dictionary changes)."""
        self._cache_valid = False
        if self._vibe_formatter:
            self._init_vibe_formatter()  # Reload user dictionary


# Convenience function for direct formatting
def format_text(text: str, use_vibe: bool = True) -> str:
    """Format text using the configured formatter.
    
    Args:
        text: Raw transcript text
        use_vibe: Use 10x robust vibe formatter
        
    Returns:
        Formatted text
    """
    formatter = Formatter(use_vibe=use_vibe)
    return formatter.format(text)
