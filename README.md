<p align="center">
  <img src="floyd_mouth.png" alt="Mouth - Your Voice, Your Rules" width="400">
</p>

<h1 align="center">Mouth</h1>

<p align="center">
  <strong>Speech-to-text that doesn't phone home.</strong><br>
  <em>Your voice. Your machine. Your business.</em>
</p>

<p align="center">
  <a href="#what-even-is-this">What is this?</a> •
  <a href="#features">Features</a> •
  <a href="#install">Install</a> •
  <a href="#philosophy">Philosophy</a>
</p>

---

## What Even IS This?

We tried the STT apps out there. All of them. They were fine, we guess, if you like:

- Cloud processing that sends your voice to who-knows-where
- Subscription fees that cost more than your coffee habit
- "Features" locked behind paywalls
- Companies that definitely aren't reading your transcripts

So we built Mouth.

**Mouth** lives entirely on your Mac. No cloud. No API calls. No monthly fee that slowly drains your bank account while you sleep. We use OpenAI's Whisper model running locally on your machine. Your voice stays on your computer. Your transcriptions stay on your computer. Your weird muttering at 3 AM? Also stays on your computer.

We'd like you to try our Mouth. We've been told we give the best Mouth.

Built in a garage in Brown County, Indiana. Powered by spite and caffeine.

## Features

| Thing | What It Does |
|-------|--------------|
| **Local STT** | Whisper runs on YOUR machine. No cloud, no API, no monthly fee. |
| **Push-to-Talk** | Hold Ctrl+Option to dictate. Release. Done. |
| **Global Hotkey** | Cmd+Shift+Space from anywhere. Speak. Text appears. |
| **Dictionary** | Teach it your weird project names. It remembers. |
| **History** | 14 days of transcripts, stored locally, because privacy. |
| **Notes** | Built-in workspace for when you need to actually think. |
| **Overlay** | Always-on-top window showing recent transcripts. |
| **Vibe Coding** | Developer-aware formatting. Knows "get commit" means "git commit". |

## Install

```bash
# Clone it
git clone https://github.com/floydslabs/mouth.git
cd mouth

# Set it up
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Initialize database
python src/db/migrate.py

# Pre-download Whisper model (optional but recommended)
python -c "import whisper; whisper.load_model('base')"

# Run it
python src/main.py
```

**Requirements:** macOS (we built this on a Mac, sue us), Python 3.10+, microphone, and the ability to speak words.

### First Run

1. macOS will ask for microphone permission. Say yes or enjoy silence.
2. macOS will ask for Accessibility permission (for the hotkey). Say yes or use the mouse like a peasant.
3. Press `Ctrl+Option` to start recording.
4. Say something brilliant.
5. Release.
6. Watch your words appear like magic, except it's not magic, it's math.

## Usage

### Dictation Service (push-to-talk + overlay)
```bash
./run.sh --service
```
- Hold **Ctrl+Option** to dictate
- Release to transcribe and inject
- Overlay window shows recent transcripts

### Browser UI Only
```bash
./run.sh --ui
```
Opens Streamlit UI at http://localhost:8501

### Full Experience (service + UI)
```bash
./run.sh
```

## Hotkeys

| Hotkey | Action |
|--------|--------|
| Hold Ctrl+Option | Dictate (release to transcribe) |
| Cmd+1..5 | Quick-paste favorite transcripts |
| Esc | Hide overlay window |

## Philosophy

### BALLS

- **B**orderless — Works anywhere your Mac goes
- **A**utonomous — No internet required after install
- **L**oud — Has opinions about your formatting
- **L**iving — Learns from your corrections
- **S**ubversive — Built to kill the subscription model

### The Subscription Hater's Manifesto

Mouth costs $0. Not $0 for the first month, then $20 after. Not $0 with "premium features" locked behind a paywall. Just $0.

Why? Because speech-to-text isn't rocket science anymore. Whisper is open source. Your Mac has a neural engine. The math is done. The only reason to charge a subscription is greed.

We're not greedy. We're spiteful. There's a difference.

## Tech Stack

| Component | Technology |
|-----------|------------|
| STT Engine | OpenAI Whisper (local) |
| UI | Streamlit + PyQt6 |
| Database | SQLite (local) |
| Audio | PyAudio |
| Hotkey | pynput |

## Roadmap

- [ ] Custom wake word (so you can feel like Captain Picard)
- [ ] Voice commands for common actions
- [ ] Export to more formats
- [ ] Windows support (if enough people yell at us)
- [ ] Linux support (same deal)

## Contributing

Found a bug? Have an idea? Want to help kill subscriptions?

Open an issue. Submit a PR. Join the spite.

## License

MIT License. Do whatever you want with it. We're not your mom.

---

<p align="center">
  <img src="https://img.shields.io/badge/price-$0-success" alt="Price: $0">
  <img src="https://img.shields.io/badge/subscriptions-never-red" alt="No Subscriptions">
  <img src="https://img.shields.io/badge/built_with-spite-purple" alt="Built with Spite">
</p>

<p align="center">
  <em>Bella and Bowser have approved this message.</em>
</p>

<p align="center">
  <a href="https://floydslabs.com">Floyd Labs</a> • Brown County, Indiana<br>
  Garage-born. Spite-driven. Caffeine-powered.
</p>
