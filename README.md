# FinRAG — Financial Document Assistant

FinRAG is a full-stack web application that lets you upload financial documents (PDFs, Word files, plain text) and have an AI answer questions about them. It uses **Retrieval-Augmented Generation (RAG)** — meaning the AI looks up the actual content of your documents before answering, so every answer comes with source citations pointing to the exact file and page it came from.

Users must create an account or sign in before accessing the app. Past conversations are saved and can be resumed at any time.

---

## Table of Contents

1. [How It Works (Plain English)](#1-how-it-works-plain-english)
2. [Tech Stack](#2-tech-stack)
3. [Project Structure](#3-project-structure)
4. [Prerequisites](#4-prerequisites)
5. [First-Time Setup](#5-first-time-setup)
6. [Starting the App](#6-starting-the-app)
7. [Using the App](#7-using-the-app)
8. [API Reference](#8-api-reference)
9. [Configuration Reference](#9-configuration-reference)
10. [Architecture Deep Dive](#10-architecture-deep-dive)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. How It Works (Plain English)

Imagine you have 50-page annual reports and want to ask "What was the revenue growth in Q3?" Instead of reading every page yourself, you upload the documents to FinRAG and ask the question in plain English. Here is what happens behind the scenes:

1. **Upload** — FinRAG reads your file and splits it into small overlapping chunks of text (like breaking a book into paragraphs).
2. **Embed** — Each chunk is converted into a list of numbers (called an *embedding* or *vector*) by Azure OpenAI. Similar pieces of text end up with similar numbers.
3. **Store** — These vectors are stored in ChromaDB, a vector database that can find the most-similar chunks to any question in milliseconds.
4. **Ask** — When you type a question, that question is also turned into a vector and the top matching chunks are retrieved from ChromaDB.
5. **Answer** — The matching chunks are sent to GPT as context, and GPT writes an answer grounded in those chunks. The source filename and page number are returned alongside the answer.

---

## 2. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 19 + Vite 5 | User interface |
| Backend | Python 3.12 + FastAPI | REST API server |
| Auth | Keycloak 24 (Docker) | User login, registration, JWT tokens |
| Database | SQLite 3 (built-in) | Persistent sessions, chat history, summaries |
| Vector Store | ChromaDB | Fast similarity search over document chunks |
| Embeddings | Azure OpenAI `text-embedding-3-small` | Converts text → vectors |
| LLM | Azure OpenAI (chat deployment) | Generates answers from retrieved context |
| Document Parsing | PyMuPDF + python-docx | Reads PDF and Word files |
| Styling | Vanilla CSS | No CSS framework dependency |

---

## 3. Project Structure

```
FinRAG/
│
├── docker-compose.yml          # Starts Keycloak in Docker
├── start_backend.ps1           # One-click backend start (Windows PowerShell)
├── start_frontend.ps1          # One-click frontend start (Windows PowerShell)
├── finrag.db                   # SQLite database (auto-created on first run)
│
├── keycloak/
│   └── finrag-realm.json       # Keycloak realm config — auto-imported on startup
│                               # Defines the app client, demo user, and roles
│
├── backend/
│   ├── main.py                 # FastAPI app entry point — registers all routers
│   ├── state.py                # Shared constants (deployment names, limits, etc.)
│   ├── database.py             # SQLite schema + all database helper functions
│   ├── auth.py                 # Keycloak JWT validation (FastAPI dependency)
│   ├── requirements.txt        # Python package list
│   ├── .env                    # Your real secrets (never commit this)
│   ├── .env.example            # Template — copy to .env and fill in
│   │
│   ├── routers/
│   │   ├── session.py          # POST /session/create, DELETE /session/{id}
│   │   ├── sessions_list.py    # GET /sessions, GET /sessions/{id}/history,
│   │   │                       # PATCH /sessions/{id}/title
│   │   ├── upload.py           # POST /upload — parse, chunk, embed, store
│   │   ├── summary.py          # GET /summary/{session_id}
│   │   ├── chat.py             # POST /chat — RAG query + answer
│   │   └── auth_register.py    # POST /auth/register — create Keycloak user
│   │
│   └── services/
│       ├── parser_service.py   # Reads PDF/DOCX/TXT → list of {text, page} dicts
│       ├── chunker_service.py  # Splits text into overlapping token-aware chunks
│       ├── embedding_service.py# Calls Azure OpenAI to embed a list of strings
│       ├── chroma_service.py   # Wraps ChromaDB — add chunks, query by vector
│       └── rag_service.py      # Orchestrates: parse → chunk → embed → store
│                               # and: embed query → retrieve → format context
│
└── frontend/
    ├── index.html
    ├── vite.config.js          # Dev server config + proxy rules to backend
    ├── package.json
    └── src/
        ├── main.jsx            # App entry — initialises Keycloak before rendering
        ├── App.jsx             # Root component — session state + layout
        ├── index.css           # Global CSS variables and resets
        ├── App.css             # App layout (sidebar + body)
        │
        ├── auth/
        │   └── keycloak.js     # Singleton Keycloak JS client instance
        │
        ├── api/
        │   └── client.js       # All HTTP calls to the backend
        │                       # Auto-injects Bearer token on every request
        │
        ├── hooks/              # (legacy — not currently used)
        │
        └── components/
            ├── LandingPage.jsx / .css    # Public home page with Sign In / Create Account
            ├── RegisterModal.jsx / .css  # In-app registration form (calls /auth/register)
            ├── SessionSidebar.jsx / .css # Left sidebar — session list, rename, delete
            ├── Header.jsx / .css         # Top nav bar
            ├── UploadZone.jsx / .css     # Drag-and-drop file upload area
            ├── SummaryPanel.jsx / .css   # AI summary + starter questions
            ├── ChatWindow.jsx / .css     # Chat input + message thread
            └── ChatMessage.jsx / .css   # Individual chat bubble with citations
```

---

## 4. Prerequisites

Before you can run FinRAG you need the following installed on your machine. Each item links to its official download page.

### 4.1 Python 3.10 or newer
FinRAG's backend is written in Python. Version 3.10+ is required.

- Download: https://www.python.org/downloads/
- During installation on Windows, **tick "Add Python to PATH"**.
- Verify: open a terminal and run `python --version` — you should see `Python 3.10.x` or higher.

### 4.2 Node.js 18 or newer (but below 20.19)
The React frontend uses Node.js. The project uses Vite 5, which requires Node 18–20.18.

> **Important:** Node 20.19+ requires Vite 6+. This project uses Vite 5. Stick to Node 18 or Node 20.x where x < 19.

- Download: https://nodejs.org/en/download (LTS recommended)
- Verify: `node --version`

### 4.3 Docker Desktop
Keycloak (the authentication server) runs in a Docker container. Docker Desktop provides a GUI and the `docker` command-line tool.

- Download: https://www.docker.com/products/docker-desktop/
- After installation, launch Docker Desktop and wait until the whale icon in the system tray shows "Docker Desktop is running".
- Verify: `docker --version`

### 4.4 Azure OpenAI Access
FinRAG uses Azure OpenAI for both embeddings and chat completions. You need:

- An Azure subscription with OpenAI service enabled.
- A deployed **embedding model**: `text-embedding-3-small`
- A deployed **chat model**: `gpt-5-chat`
- Your **API key**, **endpoint URL**, and the **deployment names** you chose above.

If you do not have Azure OpenAI access, you can request it at: https://aka.ms/oai/access

---

## 5. First-Time Setup

Do this once. After setup you only need the steps in section 6 to start the app.

### Step 1 — Clone or download the project

If you received this as a ZIP file, extract it to a folder like `C:\Rohan\FinRAG`.

If you are using Git:
```powershell
git clone <repo-url> C:\Rohan\FinRAG
cd C:\Rohan\FinRAG
```

### Step 2 — Configure the backend environment file

The backend reads its secrets from a file called `.env` inside the `backend/` folder.

```powershell
Copy-Item backend\.env.example backend\.env
```

Now open `backend\.env` in any text editor and fill in your Azure OpenAI values:

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=paste_your_api_key_here
AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE-NAME.openai.azure.com/
AZURE_OPENAI_API_VERSION=2025-01-01-preview
AZURE_OPENAI_CHAT_DEPLOYMENT=your_chat_deployment_name
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small

# Keycloak — leave these as-is unless you changed the docker-compose.yml
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=finrag
KEYCLOAK_ADMIN_USER=admin
KEYCLOAK_ADMIN_PASSWORD=admin123

# App limits — feel free to adjust
MAX_FILES_PER_SESSION=5
MAX_TOTAL_SIZE_MB=20
CHUNK_SIZE=512
CHUNK_OVERLAP=50
```

> Where to find each value in the Azure Portal:
> - **API Key**: Azure Portal → your OpenAI resource → "Keys and Endpoint"
> - **Endpoint**: Same page, looks like `https://xxx.openai.azure.com/`
> - **Deployment names**: Azure OpenAI Studio → Deployments tab

### Step 3 — Install Python dependencies

Open a PowerShell terminal in the project root and run:

```powershell
pip install -r backend\requirements.txt --user --only-binary :all:
```

The `--only-binary :all:` flag tells pip to use pre-built packages so you do not need C++ build tools installed (required by ChromaDB otherwise).

> **If you see "pip is not recognised"**: your Python installation did not add pip to PATH. Try `python -m pip install ...` instead.

### Step 4 — Install frontend dependencies

```powershell
cd frontend
npm install
cd ..
```

This downloads all the React and Vite packages into `frontend\node_modules`. It only needs to run once (or when `package.json` changes).

### Step 5 — Pull the Keycloak Docker image

This downloads the Keycloak container image (~300 MB). Only needed once:

```powershell
docker pull quay.io/keycloak/keycloak:24.0.3
```

---

## 6. Starting the App

Every time you want to run FinRAG you need to start **three things** in this order:

### 6.1 Start Docker Desktop

Open Docker Desktop from the Start menu and wait for it to fully start (whale icon goes steady in the system tray).

### 6.2 Start Keycloak (authentication server)

Open a PowerShell terminal in the project root and run:

```powershell
docker compose up -d
```

Keycloak takes about 30–60 seconds to start on first run (it is importing the realm config). You can check if it is ready by visiting http://localhost:8080 — you should see the Keycloak welcome page.

> The `-d` flag means "detached" — it runs in the background and gives your terminal back immediately.

To stop Keycloak later:
```powershell
docker compose down
```

### 6.3 Start the Backend

Open a **new** PowerShell terminal in the project root:

```powershell
powershell -File start_backend.ps1
```

Or manually:

```powershell
cd backend
python main.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

Leave this terminal open. The backend reloads automatically when you edit Python files.

### 6.4 Start the Frontend

Open a **third** PowerShell terminal in the project root:

```powershell
powershell -File start_frontend.ps1
```

Or manually:

```powershell
cd frontend
npm run dev
```

You should see:
```
VITE v5.x.x  ready in xxx ms
➜  Local:   http://localhost:3000/
```

### 6.5 Open the App

Navigate to **http://localhost:3000** in your browser.

You will see the FinRAG landing page. From here you can:
- Click **Sign In** to log in with an existing account.
- Click **Create Account** to register a new user directly in the app.
- Use the pre-created demo account: username `demo`, password `demo123`.

---

## 7. Using the App

### 7.1 Signing In

Click **Sign In** on the landing page. You will be redirected to the Keycloak login page. Enter your credentials and click "Sign In". You will be redirected back to the app automatically.

### 7.2 Creating an Account

Click **Create Account** on the landing page. A modal form will appear — fill in your first name, last name, username, email, and a password (minimum 8 characters). Click **Create Account**. On success a confirmation screen appears with a "Sign In Now" button.

### 7.3 Starting a New Chat

Once signed in, you will see the session sidebar on the left and a welcome screen in the centre. Click **New Chat** (the pencil icon at the top of the sidebar, or the "Start New Chat" button on the welcome screen).

A new chat session is created. You are now on an empty chat screen.

### 7.4 Uploading Documents

Click the upload zone (the dashed box that says "Drop financial documents here") or drag-and-drop files onto it. Supported formats:

| Format | Extension |
|---|---|
| PDF | `.pdf` |
| Word Document | `.docx` |
| Plain Text | `.txt` |

You can upload up to **5 files** per session, with a combined size limit of **20 MB**.

After uploading, FinRAG will:
1. Parse the text out of your files.
2. Split the text into chunks.
3. Generate embeddings for each chunk using Azure OpenAI.
4. Store the embeddings in ChromaDB.
5. Generate an AI summary of all the documents and display it above the chat.

This process typically takes 5–30 seconds depending on document size.

### 7.5 Chatting

Once documents are processed, a chat input appears at the bottom. Type any question about your documents and press Enter or click Send.

The AI will:
1. Convert your question into a vector.
2. Find the most relevant chunks from your documents.
3. Send those chunks to GPT as context.
4. Return an answer with source citations.

Each assistant reply shows **Sources** underneath — the filename and page number that the answer was drawn from.

### 7.6 Session Sidebar

The sidebar on the left shows all your past sessions, grouped by:
- **Today** — sessions you created or used today.
- **Yesterday**
- **Previous 7 days**
- **Older**

**To resume a session:** Click on its name. The summary and full chat history will load.

**To rename a session:** Hover over it and click the pencil icon. Type a new name and press Enter.

**To delete a session:** Hover over it and click the trash icon.

**To collapse the sidebar:** Click the chevron (← arrow) at the top of the sidebar.

### 7.7 Signing Out

At the bottom of the sidebar, your username is shown with a sign-out button (→ icon). Click it to log out. You will be returned to the landing page.

---

## 8. API Reference

All endpoints are served at `http://localhost:8000`. Authenticated endpoints require an `Authorization: Bearer <token>` header.

### Public Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Returns `{"status": "ok"}` — use to check if backend is running |
| `POST` | `/auth/register` | Create a new user account |

**`POST /auth/register`** body:
```json
{
  "username": "janesmith",
  "email": "jane@example.com",
  "first_name": "Jane",
  "last_name": "Smith",
  "password": "mypassword123"
}
```

### Authenticated Endpoints (require Bearer token)

| Method | Path | Description |
|---|---|---|
| `POST` | `/session/create` | Create a new empty session |
| `DELETE` | `/session/{id}` | Delete a session and all its data |
| `GET` | `/sessions` | List all sessions for the current user |
| `GET` | `/sessions/{id}/history` | Get full history (files + summary + messages) |
| `PATCH` | `/sessions/{id}/title` | Rename a session |
| `POST` | `/upload` | Upload files to a session |
| `GET` | `/summary/{session_id}` | Get (or generate) the AI summary |
| `POST` | `/chat` | Send a chat message and receive an AI answer |

---

## 9. Configuration Reference

All backend configuration lives in `backend/.env`.

| Variable | Default | Description |
|---|---|---|
| `AZURE_OPENAI_API_KEY` | *(required)* | Your Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | *(required)* | Your Azure OpenAI resource URL |
| `AZURE_OPENAI_API_VERSION` | `2025-01-01-preview` | API version string |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | *(required)* | Name of your chat model deployment |
| `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | *(required)* | Name of your embedding model deployment |
| `KEYCLOAK_URL` | `http://localhost:8080` | Keycloak server address |
| `KEYCLOAK_REALM` | `finrag` | Keycloak realm name |
| `KEYCLOAK_ADMIN_USER` | `admin` | Keycloak admin username (for user registration) |
| `KEYCLOAK_ADMIN_PASSWORD` | `admin123` | Keycloak admin password |
| `MAX_FILES_PER_SESSION` | `5` | Maximum files per chat session |
| `MAX_TOTAL_SIZE_MB` | `20` | Maximum combined upload size in MB |
| `CHUNK_SIZE` | `512` | Target token count per text chunk |
| `CHUNK_OVERLAP` | `50` | Token overlap between adjacent chunks |
| `DB_PATH` | `./finrag.db` | Path to the SQLite database file |

---

## 10. Architecture Deep Dive

### Authentication Flow

```
Browser                    Keycloak                   Backend
  │                            │                          │
  │── GET localhost:3000 ─────►│                          │
  │                            │                          │
  │  (Keycloak JS checks for   │                          │
  │   existing SSO session)    │                          │
  │                            │                          │
  │  [Not logged in]           │                          │
  │── Landing page shown ──────┘                          │
  │                                                       │
  │  [User clicks Sign In]                                │
  │── Redirect to Keycloak login page ──────────────────►│
  │                            │                          │
  │── Enter credentials ──────►│                          │
  │                            │── Issue JWT token ──────►│
  │◄── Redirect back to app + token ────────────────────  │
  │                                                       │
  │  [Token stored in Keycloak JS client]                 │
  │                                                       │
  │── API call with Bearer token ────────────────────────►│
  │                            │                          │── Validate token
  │                            │◄─── GET /realms/finrag/  │   against JWKS
  │                            │     .../certs ───────────│
  │                            │                          │
  │◄──────────────────────────────────── Response ───────│
```

JWT tokens are RS256-signed. The backend fetches Keycloak's public keys (JWKS) at startup and caches them for 5 minutes. If a key is not found in cache, the cache is refreshed. If Keycloak is down, the stale cache is used if available.

### Document Processing Pipeline

```
Upload Request
     │
     ▼
parser_service.py
  ├── PDF  → PyMuPDF extracts text page by page
  ├── DOCX → python-docx reads paragraphs + tables
  └── TXT  → read as UTF-8 text
     │
     ▼ list of {text, page_number, filename}
     │
chunker_service.py
  └── tiktoken counts tokens
      splits into CHUNK_SIZE-token chunks
      with CHUNK_OVERLAP-token overlap between chunks
     │
     ▼ list of {chunk_text, page_number, filename}
     │
embedding_service.py
  └── Azure OpenAI text-embedding-3-small
      batch-embeds all chunks
     │
     ▼ list of 1536-dimension float vectors
     │
chroma_service.py
  └── ChromaDB collection per session
      stores vectors + metadata {filename, page_number, chunk_index}
     │
     ▼ persisted to ./chroma_store/
```

### RAG Query Pipeline

```
User Question
     │
     ▼
embedding_service.py
  └── embed the question into a 1536-dim vector
     │
     ▼
chroma_service.py
  └── cosine-similarity search → top-K chunks
     │
     ▼
rag_service.py
  └── format chunks into context string:
      "[Source: report.pdf, page 4]
       Revenue for Q3 was $4.2 billion..."
     │
     ▼
Azure OpenAI Chat Completion
  └── system prompt: "You are a financial analyst..."
      context: top-K chunks
      history: last 20 messages from DB
      user: current question
     │
     ▼
Response {answer, citations[]}
  └── persisted to SQLite (chat_messages table)
      returned to frontend
```

### Data Storage

SQLite (`finrag.db`) has four tables:

```
sessions
  session_id  TEXT  PRIMARY KEY
  user_id     TEXT  (Keycloak subject ID)
  title       TEXT  (auto-named from first filename, user-renameable)
  created_at  TEXT
  updated_at  TEXT

session_files
  id          INTEGER  PRIMARY KEY
  session_id  TEXT     FK → sessions
  filename    TEXT
  file_size   INTEGER
  chunks      INTEGER  (number of chunks stored in ChromaDB)

session_summaries
  session_id  TEXT  PRIMARY KEY
  summary     TEXT  (JSON)
  doc_types   TEXT  (JSON array)
  updated_at  TEXT

chat_messages
  id          INTEGER  PRIMARY KEY
  session_id  TEXT     FK → sessions
  role        TEXT     ('user' or 'assistant')
  content     TEXT
  citations   TEXT     (JSON array of {filename, page_number})
  is_error    INTEGER  (1 if this was an error response)
  created_at  TEXT
```

### Keycloak Realm Config

The `keycloak/finrag-realm.json` file is automatically imported when the Docker container starts for the first time. It configures:

- **Realm**: `finrag` — an isolated namespace for FinRAG users.
- **Client**: `finrag-app` — the frontend application. Configured as a public client with PKCE (no secret needed in the browser).
- **Redirect URIs**: `http://localhost:3000/*` and `http://localhost:5173/*`
- **Post-logout redirect URIs**: `+` (inherits from redirect URIs — allows returning to the app after logout)
- **Demo user**: `demo` / `demo123`
- **User self-registration**: enabled in Keycloak (plus the in-app registration form via `/auth/register`)

---

## 11. Troubleshooting

### "Authentication service unavailable" on the landing page

Keycloak is not running. Make sure Docker Desktop is open and running, then:
```powershell
docker compose up -d
```
Wait 30–60 seconds, then refresh the page.

### Backend fails to start with "ModuleNotFoundError"

A Python package is missing. Re-run:
```powershell
pip install -r backend\requirements.txt --user --only-binary :all:
```
If ChromaDB specifically fails, your Python version may be unsupported. ChromaDB requires Python 3.8–3.12.

### "Invalid redirect URI" after signing in or out

The Keycloak client's allowed redirect URIs do not include your current URL. This can happen if the frontend runs on a port other than 3000 or 5173.
Fix: log into the Keycloak admin console at http://localhost:8080/admin (admin / admin123), go to **finrag** realm → **Clients** → **finrag-app** → **Settings**, and add your URL to "Valid redirect URIs".

### Port 3000 is already in use

Another process is using port 3000. Find and stop it:
```powershell
# Find the process ID
netstat -ano | findstr ":3000"
# Kill it (replace 1234 with the actual PID)
Stop-Process -Id 1234 -Force
```

### Frontend build errors after pulling new code

Delete the node_modules folder and reinstall:
```powershell
cd frontend
Remove-Item -Recurse -Force node_modules
npm install
```

### ChromaDB "duplicate collection" errors on upload

This can happen if the SQLite session record exists but the ChromaDB collection was deleted. Delete the session from the sidebar (which clears both), then create a new session and re-upload your files.

### All my chat history disappeared

The `finrag.db` SQLite file stores all history. If it was deleted (or you ran the backend from a different directory), history will be gone. The default path is `./finrag.db` relative to the directory you run `python main.py` from — always run the backend from the `backend/` folder.

### How to reset everything and start fresh

```powershell
# Stop all services
docker compose down

# Delete the database
Remove-Item backend\finrag.db -ErrorAction SilentlyContinue

# Delete the vector store
Remove-Item -Recurse -Force backend\chroma_store -ErrorAction SilentlyContinue

# Restart
docker compose up -d
# (wait 30s)
python backend\main.py
```

> **Note:** This deletes all users, sessions, and chat history. You will need to re-register accounts.

            ├── ChatWindow.jsx
            └── ChatMessage.jsx
```

---

## Setup & Running

### Prerequisites
- Python 3.11+
- Node.js 18+
- Azure OpenAI resource with:
  - A chat deployment (e.g., `gpt-4o`)
  - An embedding deployment (`text-embedding-3-small`)

### Backend

```bash
cd backend

# Copy and fill in your Azure OpenAI credentials
cp .env.example .env

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Start the server
python main.py
# → http://localhost:8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

Open http://localhost:3000 in your browser.

---

## Environment Variables (`backend/.env`)

| Variable | Description |
|---|---|
| `AZURE_OPENAI_API_KEY` | Your Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | e.g. `https://myresource.openai.azure.com/` |
| `AZURE_OPENAI_API_VERSION` | e.g. `2024-02-01` |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | Name of your chat model deployment |
| `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | Name of your embedding deployment |
| `MAX_FILES_PER_SESSION` | Max files per session (default: 5) |
| `MAX_TOTAL_SIZE_MB` | Max total upload size in MB (default: 20) |
| `CHUNK_SIZE` | Token chunk size (default: 512) |
| `CHUNK_OVERLAP` | Token overlap between chunks (default: 50) |
| `TOP_K_RESULTS` | Number of chunks retrieved per query (default: 6) |
| `CHROMA_PERSIST_DIR` | Directory for ChromaDB persistence (default: `./chroma_store`) |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/session/create` | Create a new session, returns `session_id` |
| `DELETE` | `/session/{id}` | Delete session and wipe vector store |
| `POST` | `/upload` | Upload files (multipart form), parse, embed, store |
| `GET` | `/summary/{session_id}` | Get AI summary, doc types, starter questions |
| `POST` | `/chat` | RAG Q&A — returns answer + citations |

---

## Features

- **Multi-format upload**: PDF (with page numbers), DOCX, TXT
- **Session isolation**: Each user gets a UUID session with a dedicated ChromaDB collection
- **Document summary**: 3–5 sentence AI summary + detected document types
- **Suggested questions**: 4 AI-generated starter questions
- **Grounded answers**: Top-6 chunk retrieval with cosine similarity; all answers cite source + page
- **Conversation history**: Full turn history sent to the LLM for contextual follow-up
- **Error resilience**: Per-file error handling; session expiry auto-recovery
