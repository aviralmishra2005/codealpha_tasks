# CodeAlpha Tasks

This repository contains two Python-based projects developed as part of the CodeAlpha tasks.

## Projects

1. **Language Translation Tool** – A local, privacy-friendly translation application built with Python, Streamlit, and LibreTranslate.
2. **College FAQ Chatbot** – A semantic, retrieval-based chatbot that answers college-related questions using Sentence Transformers.

---

# Task 1: Language Translation Tool

A local, privacy-friendly language translation web application built with **Python 3.10.11**, **Streamlit**, and a self-hosted **LibreTranslate** translation server. No paid API keys, credit cards, external cloud translation services, or mock translations are required.

## Architecture

The project keeps the translation backend and web UI as two separate components:

1. **Local LibreTranslate Server (`run_translation_server.py`)**

   Serves the LibreTranslate REST API (`/health`, `/languages`, `/detect`, `/translate`, `/frontend/settings`) at `http://localhost:5000`. All downloaded language models and caches are stored inside the project workspace under `data/`.

2. **Streamlit Web Application (`app.py`)**

   Provides an interactive UI that communicates with the LibreTranslate server over HTTP via `src/client.py`. If the translation server is offline, the app detects the connection failure and clearly reports how to start the server.

## Features

- Enter source text with live character count.
- Select **Source Language** (including **Auto Detect** when supported) and **Target Language**.
- Initial preloaded language models: **English (`en`)** and **Hindi (`hi`)**.
- **Translate** using the local LibreTranslate API (`POST /translate`).
- **Detect Language** standalone action (`POST /detect`) plus automatic detected-language display during **Auto Detect** translations.
- **Swap Languages (`⇄ Swap`)** to reverse source/target languages and move the translated output into the input box.
- **Copy Translated Text** one-click clipboard button.
- Clear offline banner and retry action when the local translation server is not running.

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
│   ├── test_app_ui.py           # Streamlit UI tests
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

## Environment Setup (From Scratch)

All dependencies live inside the project's `.venv` virtual environment without modifying your global Python installation.

### 1. Create the isolated virtual environment

Use Python 3.10.11:

```powershell
python -m venv .venv
```

### 2. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Download the initial English and Hindi models

```powershell
.\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi --install-only
```

### 4. Optional: Configure environment variables

Create a `.env` file from `.env.example` if you want to customize the host, port, timeout, or loaded languages:

```powershell
Copy-Item .env.example .env
```

## Running the Application

**Recommended: Run the following command from the project folder in PowerShell:**

```powershell
powershell.exe -NoExit -ExecutionPolicy Bypass -File ".\scripts\start_all.ps1"
```

This opens two separate PowerShell windows:

- LibreTranslate server: `http://localhost:5000`
- Streamlit UI: `http://localhost:8501`

Keep both windows open while using the application.

Open `http://localhost:8501` in your browser.

> **Note:** If you start the Streamlit app while the LibreTranslate server is stopped, the UI will display a clear error banner explaining that `http://localhost:5000` is unreachable and providing the startup command and a **Retry Connection** button.

## How to Add More Language Models Later

The workspace initially downloads only **English (`en`)** and **Hindi (`hi`)** models to keep disk usage small. You can add additional LibreTranslate/Argos Translate languages (for example Spanish `es`, French `fr`, German `de`, etc.) at any time.

### 1. Download additional language models

Include `en` alongside your existing and new ISO language codes (Argos Translate often uses English as a pivot language between language pairs):

```powershell
.\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi,es,fr --install-only
```

### 2. Persist the language list in `.env`

Copy `.env.example` to `.env` if you haven't already, then update `LIBRETRANSLATE_LOAD_ONLY`:

```dotenv
LIBRETRANSLATE_LOAD_ONLY=en,hi,es,fr
```

Alternatively, pass `--load-only en,hi,es,fr` directly when starting the server:

```powershell
.\scripts\start_server.ps1 --load-only en,hi,es,fr
```

### 3. Restart the LibreTranslate server

Restart the server and refresh the Streamlit application or click **Retry Connection**. The new languages will automatically appear in the **Source Language** and **Target Language** dropdowns.

To check for model updates later, run:

```powershell
.\.venv\Scripts\python.exe run_translation_server.py --load-only en,hi --update-models --install-only
```

## Configuration Reference (`.env`)

| Variable | Default | Description |
|---|---|---|
| `LIBRETRANSLATE_URL` | `http://localhost:5000` | Base URL used by the Streamlit app to reach the server |
| `LIBRETRANSLATE_HOST` | `127.0.0.1` | Host interface bound by `run_translation_server.py` |
| `LIBRETRANSLATE_PORT` | `5000` | Port used by the local LibreTranslate server |
| `LIBRETRANSLATE_LOAD_ONLY` | `en,hi` | Comma-separated ISO language codes loaded at server startup |
| `LIBRETRANSLATE_API_KEY` | *(empty)* | Optional API key if pointing the UI to a key-protected server |
| `REQUEST_TIMEOUT_SECONDS` | `30` | HTTP timeout for API requests from the Streamlit client |
| `STREAMLIT_PORT` | `8501` | Port used by `scripts\start_app.ps1` |

## Running Tests

### Unit and UI tests

No running translation server is required:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Full suite including live English ↔ Hindi integration tests

Start the server at `http://localhost:5000`, then run:

```powershell
$env:RUN_LIVE_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest -v
```

---

# Task 2: College FAQ Chatbot

A semantic, retrieval-based FAQ chatbot built using Python and Streamlit to answer common college-related queries. It helps students quickly find information about admissions, courses, fees, examinations, campus facilities, student services, and other college-related topics through a simple conversational interface.

Instead of relying on exact keyword matching, the chatbot uses **Sentence Transformers** to understand the semantic meaning of questions and retrieve the most relevant answer from a predefined FAQ dataset.

## Features

- **Semantic Question Matching:** Understands the meaning of user queries rather than relying on exact word matches.
- **Multiple Question Variations:** Supports different ways of asking the same question through variations stored in the FAQ dataset.
- **Retrieval-Based Responses:** Returns answers directly from the predefined FAQ database.
- **Similarity Threshold:** Filters out queries that do not have a sufficiently relevant match.
- **Interactive Chat Interface:** Provides a conversational interface with chat history using Streamlit.
- **Match Transparency:** Displays the closest stored question and its cosine similarity score.
- **Efficient Caching:** Uses Streamlit caching to avoid repeatedly loading the dataset, model, and embeddings.
- **Error Handling:** Handles missing datasets, invalid CSV structures, empty data, and model initialization errors.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web interface and conversational chat functionality |
| Pandas | Loading, cleaning, and processing FAQ data |
| Scikit-learn | Calculating cosine similarity between embeddings |
| Sentence Transformers | Generating semantic sentence embeddings |

## How It Works

The chatbot follows a semantic search approach to identify the FAQ that most closely matches a user's question.

### 1. FAQ Dataset

The chatbot uses `faq_data.csv` as its knowledge base. The dataset contains two columns:

- `question`: A predefined question or variation of a question.
- `answer`: The corresponding answer.

The dataset contains **324 question entries covering 57 distinct answers**. Multiple variations of a question are mapped to the same answer, allowing the chatbot to recognize different ways of asking about the same topic.

For example:

| Question | Answer |
|---|---|
| What are the college opening hours? | The college is open from 9:00 AM to 5:00 PM, Monday to Friday. |
| When does the college open? | The college is open from 9:00 AM to 5:00 PM, Monday to Friday. |
| Can you tell me the college opening hours? | The college is open from 9:00 AM to 5:00 PM, Monday to Friday. |

Before processing, the dataset is cleaned by removing rows with missing or empty questions and answers.

### 2. Loading the Sentence Transformer Model

The chatbot uses the pretrained `all-MiniLM-L6-v2` model from the Sentence Transformers library.

This model converts sentences into numerical vector representations called **embeddings**. These embeddings capture semantic information, allowing sentences with different wording but similar meanings to have similar vector representations.

The model is pretrained and is not fine-tuned or trained on the college FAQ dataset.

### 3. Generating FAQ Embeddings

Once the dataset and model are loaded, the chatbot converts every stored FAQ question into an embedding.

These embeddings are generated once during initialization and reused whenever a user submits a query.

The embeddings are normalized to make cosine similarity calculations straightforward.

### 4. Processing User Queries

When a user enters a question:

1. The input is stripped of leading and trailing whitespace.
2. The Sentence Transformer model converts the question into an embedding.
3. The query embedding is compared against all stored FAQ embeddings.

This allows the chatbot to identify questions based on semantic similarity rather than requiring an exact textual match.

### 5. Finding the Best Match Using Cosine Similarity

The chatbot uses cosine similarity from `sklearn.metrics.pairwise` to compare the user's query embedding with the stored FAQ embeddings.

Cosine similarity measures how similar two vectors are based on the angle between them.

The chatbot calculates similarity scores for all stored questions and selects the question with the highest score.

The best-matching question is then checked against a predefined similarity threshold.

### 6. Similarity Threshold and Response Generation

The chatbot uses a similarity threshold of **0.40**.

- If the highest similarity score is greater than or equal to 0.40, the chatbot retrieves and displays the corresponding answer from the FAQ dataset.
- If the score is below 0.40, the chatbot informs the user that it could not find a sufficiently relevant answer and suggests rephrasing the question or contacting the college office.

This prevents the chatbot from automatically returning an unrelated answer when a query does not match the available FAQs sufficiently well.

The threshold is a configurable starting value and can be adjusted based on testing.

### 7. Streamlit Chat Interface

The application uses Streamlit's chat components to provide an interactive conversational experience.

- `st.chat_input()` accepts user questions.
- `st.chat_message()` displays user and chatbot messages.
- `st.session_state` maintains conversation history across Streamlit reruns.
- An expandable section displays the closest stored question and its cosine similarity score.

The sidebar provides information about the chatbot, displays the number of question entries in the dataset, and includes a button to clear the conversation.

### 8. Caching and Performance

Streamlit caching is used to improve efficiency:

- `@st.cache_data` caches the loaded and processed FAQ dataset.
- `@st.cache_resource` caches the pretrained Sentence Transformer model and generated FAQ embeddings.

This avoids repeatedly loading the dataset, initializing the model, and generating embeddings during normal interactions.

## Project Structure

```text
college-faq-chatbot/
│
├── app.py              # Main Streamlit application
├── faq_data.csv        # FAQ dataset
├── requirements.txt    # Project dependencies
└── README.md           # Project documentation
```

## Installation and Setup

### 1. Navigate to the project folder

From the repository root:

```powershell
cd "Task 2. faq-chatbot"
```

### 2. Create a virtual environment (Optional)

```powershell
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

On Linux/macOS:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Alternatively:

```bash
pip install streamlit pandas scikit-learn sentence-transformers
```

### 4. Run the application

Make sure `app.py` and `faq_data.csv` are in the same directory.

```bash
streamlit run app.py
```

The application will launch in your default web browser.

> **Note:** An internet connection is required during the first run to download the pretrained Sentence Transformer model. Subsequent runs can reuse the locally cached model.

## Future Improvements

- Expand the FAQ dataset with additional college-related questions and answers.
- Improve matching accuracy by evaluating and tuning the similarity threshold.
- Add support for handling more complex or multi-part queries.
- Introduce an interface for updating and managing FAQs.
- Explore multilingual question support.
- Add more detailed query evaluation and fallback mechanisms.

## License

This project is intended for educational purposes and can be modified or extended as needed.
