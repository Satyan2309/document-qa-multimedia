# DocQA — AI-Powered Document & Multimedia Q&A

> Upload PDFs, audio, and video files. Ask questions, get instant AI answers with real-time streaming, automatic summaries, and timestamp navigation for media files.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Quick Start (Docker)](#quick-start-docker)
- [Local Development](#local-development)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [CI/CD](#cicd)
- [Environment Variables](#environment-variables)

---

## Features

- **File Support** — PDF, MP3, WAV, M4A, MP4, MOV, WebM (up to 100 MB)
- **AI Q&A** — LlamaIndex + GPT-4o-mini answers questions from document content
- **Streaming Responses** — Real-time token-by-token SSE chat streaming
- **Automatic Summaries** — Each upload generates a concise summary
- **Transcription** — Audio/video files transcribed via OpenAI Whisper
- **Timestamps** — Relevant timestamps highlighted for audio/video answers
- **Play Button** — Jump to relevant media position in-browser
- **JWT Auth** — Register/login with bcrypt + JWT tokens
- **Rate Limiting** — 30 requests/minute per IP via SlowAPI
- **Redis Caching** — Answers and summaries cached for 5 minutes
- **Multi-container** — Docker Compose with MongoDB, Redis, FastAPI, React+Nginx

---

## Tech Stack

| Layer         | Technology                                     |
| ------------- | ---------------------------------------------- |
| Backend       | FastAPI (Python 3.11)                          |
| AI/LLM        | LlamaIndex + Hugging Face (Llama-2-7b-chat-hf) |
| ASR           | Hugging Face (Whisper Large v3)                |
| Embeddings    | Hugging Face (sentence-transformers)           |
| Database      | MongoDB (motor async driver)                   |
| Cache         | Redis                                          |
| Auth          | JWT (python-jose) + bcrypt                     |
| Rate Limiting | SlowAPI                                        |
| Frontend      | React 18 + Vite + Tailwind CSS                 |
| Serving       | Nginx (prod) / Vite dev server                 |
| Containers    | Docker + Docker Compose                        |
| CI/CD         | GitHub Actions                                 |

---

## Architecture

```
Browser
  │
  ▼
Nginx (port 80)
  ├── /api/*  ──proxy──▶  FastAPI (port 8000)
  │                              │
  │                    ┌─────────┴──────────┐
  │                  MongoDB             Redis
  │                (documents)         (cache)
  │
  └── /*  ──▶  React SPA (static)
```

---

## Quick Start (Docker)

### Prerequisites

- Docker & Docker Compose installed
- Hugging Face API key (free at https://huggingface.co/settings/tokens)

### Steps

```bash
# 1. Clone the repo
git clone https://github.com/your-username/docqa.git
cd docqa

# 2. Set up backend environment
cp backend/.env.example backend/.env
# Edit backend/.env and add your HF_API_KEY

# 3. Start all services
docker compose up --build

# 4. Open the app
open http://localhost
```

That's it! The app will be running at **http://localhost**.

---

## Local Development

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and edit env
cp .env.example .env
# Set HF_API_KEY, MONGODB_URL=mongodb://localhost:27017, REDIS_URL=redis://localhost:6379

# Start MongoDB and Redis (or use Docker)
docker run -d -p 27017:27017 mongo:7
docker run -d -p 6379:6379 redis:7-alpine

# Run the server
uvicorn app.main:app --reload --port 8000
```

API available at: **http://localhost:8000**  
Interactive docs: **http://localhost:8000/docs**

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev
```

Frontend available at: **http://localhost:3000**

---

## API Documentation

Interactive Swagger UI is available at `/docs` when the backend is running.

### Authentication

#### `POST /api/auth/register`

Register a new user.

**Request body:**

```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "mypassword"
}
```

**Response:**

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "username": "alice"
}
```

#### `POST /api/auth/login`

Login with email and password.

**Request body:**

```json
{
  "email": "alice@example.com",
  "password": "mypassword"
}
```

---

### Documents

All document endpoints require `Authorization: Bearer <token>` header.

#### `POST /api/documents/upload`

Upload a PDF, audio, or video file.

**Form data:** `file` (multipart)

**Response:** `DocumentMeta` object with `id`, `filename`, `file_type`, `summary`, `transcript`, `duration_seconds`

#### `GET /api/documents/`

List all documents belonging to the current user.

#### `DELETE /api/documents/{doc_id}`

Delete a document and its stored file.

---

### Chat

#### `POST /api/chat/`

Ask a question (non-streaming, cached).

**Request body:**

```json
{
  "document_id": "uuid",
  "question": "What are the main findings?",
  "history": []
}
```

**Response:**

```json
{
  "answer": "The main findings include...",
  "timestamps": [
    {
      "start_seconds": 42.0,
      "end_seconds": 58.0,
      "text": "The findings show..."
    }
  ],
  "sources": ["report.pdf"]
}
```

#### `POST /api/chat/stream`

Ask a question with real-time SSE streaming.

**Same request body as above.**

**Response:** `text/event-stream`

```
data: {"token": "The "}
data: {"token": "main "}
data: {"token": "findings..."}
data: {"done": true, "timestamps": [...]}
```

---

### Health

#### `GET /health`

Returns `{"status": "ok", "service": "DocQA"}` — used by Docker health checks.

---

## Testing

```bash
cd backend

# Run all tests with coverage report
pytest --cov=app --cov-report=term-missing -v

# Run a specific test file
pytest app/tests/test_auth.py -v

# Generate HTML coverage report
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

The test suite uses:

- **fakeredis** — in-memory Redis replacement
- **mongomock-motor** — in-memory MongoDB replacement
- **httpx AsyncClient** — async HTTP test client
- **unittest.mock** — patching OpenAI/LlamaIndex calls

Coverage target: **95%+** (enforced in `pytest.ini`)

---

## CI/CD

GitHub Actions runs on every push and PR:

1. **`test-backend`** — Install deps → run pytest with 95% coverage gate
2. **`build-frontend`** — `npm ci` → `npm run build`
3. **`docker`** _(main branch only)_ — Build and push images to GitHub Container Registry (GHCR)

See `.github/workflows/ci.yml` for full pipeline definition.

---

## Environment Variables

| Variable                      | Default                                  | Description                          |
| ----------------------------- | ---------------------------------------- | ------------------------------------ |
| `HF_API_KEY`                  | _(required)_                             | Your Hugging Face API key            |
| `HF_LLM_MODEL`                | `meta-llama/Llama-2-7b-chat-hf`          | Hugging Face LLM model ID            |
| `HF_EMBEDDING_MODEL`          | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model ID                   |
| `SECRET_KEY`                  | _(required)_                             | JWT signing secret (change in prod!) |
| `MONGODB_URL`                 | `mongodb://mongo:27017`                  | MongoDB connection string            |
| `MONGODB_DB`                  | `docqa`                                  | Database name                        |
| `REDIS_URL`                   | `redis://redis:6379`                     | Redis connection string              |
| `RATE_LIMIT_PER_MINUTE`       | `30`                                     | API rate limit per IP                |
| `MAX_FILE_SIZE_MB`            | `100`                                    | Max upload file size                 |
| `UPLOAD_DIR`                  | `/tmp/uploads`                           | Where uploaded files are stored      |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440`                                   | JWT expiry (24h)                     |

---

## Project Structure

```
docqa/
├── backend/
│   ├── app/
│   │   ├── api/           # Route handlers
│   │   │   ├── auth.py
│   │   │   ├── chat.py
│   │   │   └── documents.py
│   │   ├── core/          # Config, DB, security
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── models/        # Pydantic schemas
│   │   │   └── schemas.py
│   │   ├── services/      # Business logic
│   │   │   ├── auth_service.py
│   │   │   ├── chat_service.py
│   │   │   └── document_service.py
│   │   ├── tests/         # Pytest test suite
│   │   └── main.py
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # Uploader, ChatPanel, DocList, etc.
│   │   ├── context/       # AuthContext
│   │   ├── pages/         # AuthPage, Dashboard
│   │   └── services/      # Axios API client
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.js
├── .github/workflows/ci.yml
├── docker-compose.yml
└── README.md
```
