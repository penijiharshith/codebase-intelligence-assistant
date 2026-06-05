# Codebase Intelligence Assistant Backend

FastAPI backend for importing GitHub repositories, indexing source chunks in ChromaDB, and serving local Ollama-powered code analysis features.

## Setup

```bash
cd codebase-intelligence-assistant/backend
python -m venv venv
source venv/bin/activate
cp .env.example .env
pip install -r requirements.txt
ollama serve
ollama pull qwen2.5-coder:7b
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`.

## Environment

Required values:

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:7b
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
