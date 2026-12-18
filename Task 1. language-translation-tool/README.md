# Language Translation Tool (Python + Streamlit + Local LibreTranslate)

A local, privacy-friendly language translation web application built with **Python 3.10.11**, **Streamlit**, and a self-hosted **LibreTranslate** translation server. No paid API keys, credit cards, external cloud translation services, or mock translations are required.

---

## Architecture

The project keeps the translation backend and web UI as two separate components:

1. **Local LibreTranslate Server (`run_translation_server.py`)**  
   Serves the LibreTranslate REST API (`/health`, `/languages`, `/detect`, `/translate`, `/frontend/settings`) at `http://localhost:5000`. All downloaded language models and caches are stored inside the project workspace under `data/`.
2. **Streamlit Web Application (`app.py`)**  
   Provides an interactive UI that communicates with the LibreTranslate server over HTTP via `src/client.py`. If the translation server is offline, the app detects the connection failure and clearly reports how to start the server.

---

## Features

- Enter source text with live character count.
- Select **Source Language** (including **Auto Detect** when supported) and **Target Language**.
- Initial preloaded language models: **English (`en`)** and **Hindi (`hi`)**.
- **Translate** using the local LibreTranslate API (`POST /translate`).
- **Detect Language** standalone action (`POST /detect`) plus automatic detected-language display during `Auto Detect` translations.
- **Swap Languages (`⇄ Swap`)** to reverse source/target languages (and move the translated output into the input box).
- **Copy Translated Text** one-click clipboard button.
- Clear offline banner and retry action when the local translation server is not running.

---

## Project Structure

```text
language-translation-tool/
├── .venv/                       # Isolated Python 3.10.11 virtual environment
├── data/                        # Workspace-local models & caches (Argos Translate & MiniSBD)
├── scripts/
│   ├── start_server.ps1         # Start the local LibreTranslate server
│   ├── start_app.ps1            # Start the Streamlit frontend
│   └── start_all.ps1            # Launch both components in separate PowerShell windows
├── src/
│   ├── __init__.py
│   ├── client.py                # LibreTranslate HTTP client & error classes
│   ├── config.py                # Workspace-local data paths & .env configuration
│   └── state.py                 # Language selection, filtering, and swap helpers
├── tests/
│   ├── test_app_ui.py           # Streamlit UI tests (offline banner + translate/swap flow)
│   ├── test_client.py           # Unit tests for LibreTranslateClient
│   ├── test_integration.py      # Live integration tests against http://localhost:5000
│   └── test_state.py            # Unit tests for language state & swap helpers
├── app.py                       # Streamlit UI entrypoint
├── run_translation_server.py    # Standalone LibreTranslate server launcher
├── requirements.txt             # Pinned Python dependencies
├── .env.example                 # Example environment configuration
├── .gitignore
└── README.md
```

---

## Environment Setup (From Scratch)

All dependencies live inside the project's `.venv` virtual environment without modifying your global Python installation.

1. **Create and activate the isolated virtual environment (Python 3.10.11):**
   ```powershell
   python -m venv .venv
   ```

2. **Install dependencies inside `.venv`:**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. **Download the initial English and Hindi models into `data/`:**
   ```powershell
   .\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi --install-only
   ```

4. *(Optional)* Create a `.env` file from `.env.example` if you want to customize host, port, timeout, or loaded languages:
   ```powershell
   Copy-Item .env.example .env
   ```

---

## Running the Application

Because the translation server and Streamlit UI are separate components, start the server first (or launch both together).

### Option A: Launch Both Components with One Command

```powershell
.\scripts\start_all.ps1
```

This opens two separate PowerShell windows—one for the LibreTranslate server (`http://localhost:5000`) and one for the Streamlit UI (`http://localhost:8501`).

### Option B: Start Each Component Manually in Separate Terminals

**Terminal 1 — Start the LibreTranslate server:**
```powershell
.\scripts\start_server.ps1
```
Or directly:
```powershell
.\.venv\Scripts\python.exe run_translation_server.py
```

**Terminal 2 — Start the Streamlit application:**
```powershell
.\scripts\start_app.ps1
```
Or directly:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```

Open `http://localhost:8501` in your browser once both are running.

> **Note:** If you start the Streamlit app while the LibreTranslate server is stopped, the UI will display a clear error banner explaining that `http://localhost:5000` is unreachable and providing the startup command and a **Retry Connection** button.

---

## How to Add More Language Models Later

The workspace initially downloads only **English (`en`)** and **Hindi (`hi`)** models to keep disk usage small. You can add additional LibreTranslate/Argos Translate languages (for example Spanish `es`, French `fr`, German `de`, etc.) at any time:

1. **Download the new language models into `data/`:**
   Include `en` alongside your existing and new ISO language codes (Argos Translate often uses English as a pivot language between language pairs):
   ```powershell
   .\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi,es,fr --install-only
   ```

2. **Persist the language list in `.env` (recommended):**
   Copy `.env.example` to `.env` if you haven't already, then update `LIBRETRANSLATE_LOAD_ONLY`:
   ```dotenv
   LIBRETRANSLATE_LOAD_ONLY=en,hi,es,fr
   ```
   Alternatively, pass `--load-only en,hi,es,fr` directly when starting the server:
   ```powershell
   .\scripts\start_server.ps1 --load-only en,hi,es,fr
   ```

3. **Restart the LibreTranslate server** (and refresh/click **Retry Connection** in Streamlit). The new languages will automatically appear in the **Source Language** and **Target Language** dropdowns.

To check for model updates later, run:
```powershell
.\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi --update-models --install-only
```

---

## Configuration Reference (`.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `LIBRETRANSLATE_URL` | `http://localhost:5000` | Base URL used by the Streamlit app to reach the server |
| `LIBRETRANSLATE_HOST` | `127.0.0.1` | Host interface bound by `run_translation_server.py` |
| `LIBRETRANSLATE_PORT` | `5000` | Port used by the local LibreTranslate server |
| `LIBRETRANSLATE_LOAD_ONLY` | `en,hi` | Comma-separated ISO language codes loaded at server startup |
| `LIBRETRANSLATE_API_KEY` | *(empty)* | Optional API key if pointing the UI to a key-protected server |
| `REQUEST_TIMEOUT_SECONDS` | `30` | HTTP timeout for API requests from the Streamlit client |
| `STREAMLIT_PORT` | `8501` | Port used by `scripts\start_app.ps1` |

---

## Running Tests

**Unit and UI tests (no running server required):**
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

**Full suite including live English ↔ Hindi integration tests (with the server running at `http://localhost:5000`):**
```powershell
$env:RUN_LIVE_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest -v
```
