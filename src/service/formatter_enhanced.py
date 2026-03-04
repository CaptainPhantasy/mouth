"""Enhanced text formatting with multi-pass processing for developer workflows."""
import re
from typing import Dict, Optional
from src.db.repository import DictionaryRepository

class EnhancedFormatter:
    """
    Multi-pass formatter with context awareness for developer workflows.
    
    Passes:
    1. Phonetic corrections (foil → Floyd)
    2. Symbol expansion (forward slash → /)
    3. Path reconstruction (/Volumes/Storage/...)
    4. Dictionary replacements (custom entries)
    5. Post-processing cleanup
    """
    
    # Phonetic aliases - common Whisper misrecognitions
    PHONETIC_ALIASES = {
        'foil': 'Floyd',
        'superfoil': 'SuperFluid',
        'super foil': 'SuperFluid',
        'hython': 'Python',
        'get ': 'git ',  # Common: "get commit" → "git commit"
    }
    
    # Symbol mappings for expansion
    SYMBOL_MAP = {
        'forward slash': '/',
        'backslash': '\\',
        'forward-slash': '/',
        'underscore': '_',
        'colon': ':',
        'period': '.',
        'dot': '.',
        'dash': '-',
        'hyphen': '-',
        'at sign': '@',
        'hash': '#',
        'dollar sign': '$',
        'percent': '%',
        'asterisk': '*',
        'pipe': '|',
        'equals': '=',
        'plus': '+',
        'minus': '-',
        'tilde': '~',
        'backtick': '`',
        'single quote': "'",
        'double quote': '"',
    }
    
    def __init__(self):
        self._regex_cache: Optional[re.Pattern] = None
        self._replacement_map: Dict[str, str] = {}
        self._cache_valid = False
    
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
        """Apply multi-pass formatting to text."""
        # Pass 1: Phonetic corrections
        text = self._apply_phonetic_corrections(text)
        
        # Pass 2: Symbol expansion
        text = self._expand_symbols(text)
        
        # Pass 3: Path reconstruction
        text = self._reconstruct_paths(text)
        
        # Pass 4: Dictionary replacements
        text = self._apply_dictionary(text)
        
        # Pass 5: Cleanup
        text = self._cleanup(text)
        
        return text
    
    def _apply_phonetic_corrections(self, text: str) -> str:
        """Apply phonetic alias corrections."""
        lower_text = text.lower()
        for wrong, correct in self.PHONETIC_ALIASES.items():
            # Case-insensitive replacement with case preservation
            pattern = re.compile(re.escape(wrong), re.IGNORECASE)
            text = pattern.sub(correct, text)
        return text
    
    def _expand_symbols(self, text: str) -> str:
        """Convert spoken symbols to actual symbols."""
        for spoken, symbol in self.SYMBOL_MAP.items():
            # Match as whole word/phrase to avoid partial replacements
            pattern = r'\b' + re.escape(spoken) + r'\b'
            text = re.sub(pattern, symbol, text, flags=re.IGNORECASE)
        return text
    
    def _reconstruct_paths(self, text: str) -> str:
        """Attempt to reconstruct file paths from spoken segments."""
        # Pattern: "Volumes / Storage / Folder" → "/Volumes/Storage/Folder"
        # This handles cases where symbols have been expanded but spacing remains
        
        # Normalize path-like patterns
        # Match: word / word / word patterns
        path_pattern = r'\b([A-Za-z]+)\s*/\s*([A-Za-z]+)(?:\s*/\s*([A-Za-z]+))*\b'
        
        def path_replacer(match):
            # Reconstruct without spaces around slashes
            return match.group(0).replace(' / ', '/').replace('/ ', '/').replace(' /', '/')
        
        text = re.sub(path_pattern, path_replacer, text)
        return text
    
    def _apply_dictionary(self, text: str) -> str:
        """Apply standard dictionary replacements."""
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
    
    def _cleanup(self, text: str) -> str:
        """Final cleanup pass."""
        # Remove double spaces
        text = re.sub(r'\s+', ' ', text)
        
        # Fix spacing around punctuation
        text = re.sub(r'\s+([.,!?;:])', r'\1', text)
        text = re.sub(r'([.,!?;:])\s*', r'\1 ', text)
        
        # Fix common artifacts
        text = text.replace('  ', ' ')
        
        return text.strip()
    
    def invalidate_cache(self) -> None:
        """Mark cache as invalid (call after dictionary changes)."""
        self._cache_valid = False


# Drop-in replacement for the original Formatter
class Formatter(EnhancedFormatter):
    """Alias for backward compatibility."""
    pass
