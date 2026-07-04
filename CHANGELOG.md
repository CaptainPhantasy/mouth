# Changelog

All notable changes to Mouth (My_Whisper) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-03-04

### Added

- **Local Speech-to-Text**: OpenAI Whisper runs entirely on your machine - no cloud, no API calls, no subscriptions
- **Push-to-Talk Dictation**: Hold Ctrl+Option to record, release to transcribe and inject
- **Global Hotkey**: Cmd+Shift+Space works from anywhere in macOS
- **Dictionary System**: Teach Mouth your project names and technical terms
- **Vibe Coding Formatter**: Developer-aware formatting that knows "get commit" means "git commit"
- **History**: 14 days of transcripts stored locally with favorites and hotkey assignment
- **Notes Workspace**: Built-in personal notes with full CRUD operations
- **Overlay Window**: Always-on-top window showing recent transcripts
- **Batch Transcription**: Upload and transcribe multiple audio files at once
- **Streamlit Web UI**: Full-featured web interface at http://localhost:8662
- **5-Tab Interface**: Home, History, Dictionary, Notes, Settings
- **Scheduled Backups**: Daily database backup at noon
- **Automatic Cleanup**: History older than 14 days cleaned up daily at 3am
- **Accessibility Permission Check**: Warns if Accessibility not granted for text injection
- **Structured Logging**: All output goes to ~/.mywhisper/logs/mouth.log with rotation
- **CLI Version Flag**: Run with `--version` to check version
- **MOUTH.app Launcher**: App-bundle startup wrapper with service/UI modes, auto-start support, and watchdog-oriented service recovery
- **Release Packaging Metadata**: Python wheel/sdist metadata now declares runtime dependencies and a development extra for tests/builds

### Security

- All data stays local in `~/.mywhisper/`
- No telemetry, no analytics, no phone-home
- Clipboard-based text injection as fallback for restricted fields

### Platform

- macOS only (requires Accessibility permission for hotkey and injection)
- Python 3.10+ required
- Release package is a Python wheel/sdist built from `pyproject.toml`; macOS users still need PortAudio available for `pyaudio`

### Dependencies

- openai-whisper - Speech recognition
- PyQt6 - Native UI framework
- PyObjC - Native macOS menu bar integration
- pandas - Streamlit data display support
- Streamlit - Web UI
- SQLAlchemy - Database ORM
- APScheduler - Background job scheduling
- pynput - Global hotkey listener
- pyaudio - Microphone capture
- pyperclip - Clipboard access

---

## Release Notes

### v1.0.0 - Initial Release

This is the first public release of Mouth, a privacy-first speech-to-text application for macOS.

**Why Mouth?**

We built Mouth because we were tired of:
- Cloud-based STT services sending our voice to who-knows-where
- Subscription fees for something that runs perfectly fine locally
- "Premium features" locked behind paywalls

Mouth uses OpenAI's Whisper model running entirely on your Mac. Your voice stays on your computer. Your transcriptions stay on your computer. No monthly fee.

**Known Limitations**

- macOS only (Windows/Linux support planned)
- Text injection requires Accessibility permission
- First model load may take a moment depending on your internet connection

**What's Next**

See our [roadmap](README.md#roadmap) for planned features.

---

Built with spite in Brown County, Indiana. 🎤
