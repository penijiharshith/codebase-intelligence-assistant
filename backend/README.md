# Codebase Intelligence Assistant Backend

FastAPI backend for importing GitHub repositories, indexing source chunks in ChromaDB, and serving Groq-powered code analysis features.

## Setup

```bash
cd codebase-intelligence-assistant/backend
python -m venv venv
source venv/bin/activate
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Get a free Groq API key at https://console.groq.com, then add it to `.env`:

```env
GROQ_API_KEY=your_key_here
```

The API runs at `http://127.0.0.1:8000`.

## Environment

Required values:

```env
GROQ_API_KEY=your_key_here
```

Optional values:

```env
GROQ_MODEL=llama-3.3-70b-versatile
```

Optional indexing and generation settings are documented in `.env.example`.

## Common Requests

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Import and index a GitHub repository:

```bash
curl -X POST http://127.0.0.1:8000/api/import \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/user/repo"}'
```

Re-index an imported repository:

```bash
curl -X POST http://127.0.0.1:8000/api/index-repo \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "repo"}'
```

Search indexed chunks:

```bash
curl -X POST http://127.0.0.1:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "repo", "query": "authentication flow", "top_k": 5}'
```

Ask a cited code question:

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "repo", "question": "How does login work?", "top_k": 5}'
```
