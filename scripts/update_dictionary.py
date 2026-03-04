#!/usr/bin/env python3
"""
Dictionary Update Script for My_Whisper
Run this to add developer-focused dictionary entries.

Usage:
    cd /Volumes/Storage/My_Whisper
    source .venv/bin/activate
    python scripts/update_dictionary.py
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db.models import get_session, Dictionary, DictionarySource

DICTIONARY_ENTRIES = [
    # === SYMBOLS (High Priority) ===
    ("forward slash", "/"),
    ("backslash", "\\"),
    (" slash ", "/"),
    ("underscore", "_"),
    (" under score ", "_"),
    ("colon", ":"),
    (" semicolon ", ";"),
    ("period", "."),
    (" dot ", "."),
    ("dash", "-"),
    (" hyphen ", "-"),
    ("at sign", "@"),
    (" at ", "@"),
    ("hash", "#"),
    (" pound ", "#"),
    ("dollar sign", "$"),
    ("percent", "%"),
    ("asterisk", "*"),
    (" star ", "*"),
    ("pipe", "|"),
    ("equals", "="),
    ("plus", "+"),
    ("minus", "-"),
    ("tilde", "~"),
    ("backtick", "`"),
    ("double quote", '"'),
    
    # === PROJECT NAMES ===
    ("my underscore whisper", "My_Whisper"),
    ("my whisper", "My_Whisper"),
    ("super fluid", "SuperFluid"),
    ("superfoil", "SuperFluid"),
    ("super foil", "SuperFluid"),
    ("floyd python", "Floyd_Python"),
    ("axiom", "AXIOM"),
    ("ax iom", "AXIOM"),
    ("stream lit", "streamlit"),
    
    # === PHONETIC CORRECTIONS ===
    ("foil", "Floyd"),  # Common misrecognition
    ("hython", "Python"),  # Common misrecognition
    
    # === GIT COMMANDS ===
    ("get ignore", ".gitignore"),
    ("git ignore", ".gitignore"),
    ("dot git ignore", ".gitignore"),
    ("get reflog", "git reflog"),
    ("get stash", "git stash"),
    ("get commit", "git commit"),
    ("get push", "git push"),
    ("get pull", "git pull"),
    ("get status", "git status"),
    ("get add", "git add"),
    ("get branch", "git branch"),
    ("get checkout", "git checkout"),
    ("get diff", "git diff"),
    ("get log", "git log"),
    ("get merge", "git merge"),
    ("get rebase", "git rebase"),
    
    # === FILE PATHS ===
    ("volumes slash storage", "/Volumes/Storage"),
    ("volumes forward slash storage", "/Volumes/Storage"),
    ("volumes storage", "/Volumes/Storage"),
    ("home folder", "~"),
    ("tilde slash", "~/"),
    
    # === TECHNICAL TERMS ===
    ("llm", "LLM"),
    ("s s o t", "SSOT"),
    ("ssot", "SSOT"),
    ("wcag", "WCAG"),
    ("stt", "STT"),
    ("api", "API"),
    ("u r l", "URL"),
    ("json", "JSON"),
    ("sql", "SQL"),
    ("html", "HTML"),
    ("css", "CSS"),
    ("javascript", "JavaScript"),
    ("typescript", "TypeScript"),
    ("python", "Python"),
    ("node js", "Node.js"),
    ("react", "React"),
    ("vue", "Vue"),
    
    # === COMMON DEVELOPER PHRASES ===
    ("camel case", "camelCase"),
    ("snake case", "snake_case"),
    ("kebab case", "kebab-case"),
    ("pascal case", "PascalCase"),
]

def update_dictionary():
    """Add or update dictionary entries."""
    session = get_session()
    added = 0
    updated = 0
    skipped = 0
    
    for phrase, replacement in DICTIONARY_ENTRIES:
        existing = session.query(Dictionary).filter_by(phrase=phrase).first()
        
        if existing:
            if existing.replacement != replacement:
                existing.replacement = replacement
                existing.source = DictionarySource.MANUAL
                existing.isEnabled = True
                existing.isDeleted = False
                updated += 1
                print(f"✓ Updated: '{phrase}' → '{replacement}'")
            else:
                skipped += 1
        else:
            entry = Dictionary(
                phrase=phrase,
                replacement=replacement,
                source=DictionarySource.MANUAL,
                manualEntry=True,
                isEnabled=True,
                isSnippet=False
            )
            session.add(entry)
            added += 1
            print(f"+ Added: '{phrase}' → '{replacement}'")
    
    session.commit()
    
    print(f"\n{'='*50}")
    print(f"Dictionary Update Complete")
    print(f"{'='*50}")
    print(f"  Added:   {added}")
    print(f"  Updated: {updated}")
    print(f"  Skipped: {skipped}")
    print(f"  Total:   {len(DICTIONARY_ENTRIES)}")
    
    return added, updated, skipped

if __name__ == "__main__":
    print("My_Whisper Dictionary Updater")
    print("="*50)
    print(f"Adding {len(DICTIONARY_ENTRIES)} developer-focused entries...\n")
    
    try:
        added, updated, skipped = update_dictionary()
        print("\n✅ Success! Restart My_Whisper to apply changes.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
