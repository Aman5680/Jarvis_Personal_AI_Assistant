# JARVIS — Personal AI Assistant

A local-first, installable Windows desktop AI assistant built with Python 3.12 and PySide6.

## Stack

| Layer | Technology |
|-------|-----------|
| UI | PySide6 (Qt 6) |
| Local AI | Ollama |
| Cloud AI | OpenAI / Gemini (via API key) |
| Storage | SQLite |
| HTTP | httpx |
| Packaging | PyInstaller + Inno Setup |

## Project Structure

```
jarvis/
  main.py          ← Entry point
  config.py        ← Paths, constants, logging
  core/            ← Core orchestration (future)
  ai/              ← AI provider abstraction (future)
  tools/           ← Permission-gated tool registry (future)
  voice/           ← STT / TTS (future)
  ui/              ← PySide6 windows & widgets
    main_window.py ← Primary application window
  data/            ← SQLite DB (gitignored, auto-created)
  logs/            ← Log files (gitignored, auto-created)
```

## Quick Start

```powershell
# 1. Create virtual environment (Python 3.12 required)
py -3.12 -m venv .venv

# 2. Activate
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r jarvis/requirements.txt

# 4. (Step 1+) Start Ollama and pull the default model
ollama serve                    # in a separate terminal
ollama pull gemma3:4b

# 5. Run the app
python jarvis/main.py

# 6. Run the Ollama provider test (no pytest needed)
.venv\Scripts\python.exe jarvis\tests\test_ollama.py
```

## Development Roadmap

- [x] Step 0 — Project skeleton, dark-theme window
- [x] Step 1 — Ollama AI provider + streaming chat UI
- [ ] Step 2 — First-run setup wizard (hardware detection, model selection)
- [ ] Step 3 — Permission system & tool registry
- [ ] Step 4 — Voice I/O (Hinglish, wake word)
- [ ] Step 5 — System tray & background mode
- [ ] Step 6 — Memory (SQLite conversation history)
- [ ] Step 7 — Packaging (PyInstaller + Inno Setup installer)
