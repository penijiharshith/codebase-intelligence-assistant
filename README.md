# Codebase Intelligence Assistant
Codebase Intelligence Assistant imports GitHub repositories, indexes source chunks in ChromaDB, and provides Groq-powered code search, chat, architecture, README, bug, security, setup, and citation workflows.

## Features
- Import a GitHub repository URL and reuse existing local clones.
- Index repository files into chunks with configurable chunk size and overlap.
- Semantic code search over indexed chunks.
- Chat answers grounded in retrieved code chunks and citations.
- Architecture summaries, generated README content, setup guides, bug reports, and security scans.
- Citation listing, deletion, and export in JSON, CSV, or TXT formats.
- Streamlit frontend with pages for repositories, files, chat, search, citations, architecture, README, bug finder, security, and setup guide.

## Indexing a Repo
1. Call `POST /api/import` with a GitHub repository URL, or use the Repositories page in the Streamlit UI.
2. The backend validates the GitHub URL, clones or reuses the repository under `backend/repos/`, counts readable files, and immediately indexes it.
3. Indexing reads valid source files, chunks them with `CHUNK_SIZE` and `CHUNK_OVERLAP`, and stores embeddings in ChromaDB at `CHROMA_DB_PATH`.
4. Later search, chat, architecture, README, bug, security, setup, and citation endpoints read from the indexed ChromaDB collection by repository name.

## Tech Stack
- Language: Python 3.11+
- Framework: FastAPI backend, Streamlit frontend
- Database: ChromaDB vector store
- AI: Groq API (`llama-3.3-70b-versatile`)

## Prerequisites
- Python 3.11 or newer
- Git
- Free Groq API key - get one at https://console.groq.com (no credit card needed)

## Setup
1. `git clone <repo> && cd codebase-intelligence-assistant`
2. `cp .env.example .env` - fill in your values
3. `cd backend && cp .env.example .env && pip install -r requirements.txt`
4. Get free Groq API key at https://console.groq.com
5. Add to `backend/.env`: `GROQ_API_KEY=your_key_here`
6. Add a local API key to `backend/.env`: `CODEBASE_API_KEY=replace-with-your-local-key`
7. Start the backend: `uvicorn app.main:app --reload`
8. In another terminal: `cd codebase-intelligence-assistant/frontend && cp .env.example .env && pip install -r requirements.txt && streamlit run app.py`

## Environment Variables
| Variable | Required | Description |
|---|---|---|
| `CODEBASE_API_KEY` | Required | Local API key required in the `X-API-Key` header for `/api/*` routes. |
| `GROQ_API_KEY` | Required | Free API key from console.groq.com |
| `GROQ_MODEL` | Optional | Default: llama-3.3-70b-versatile |

Backend also supports optional tuning values in `backend/.env.example`: `EMBEDDING_MODEL`, `CHROMA_DB_PATH`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K_DEFAULT`, `LLM_TEMPERATURE`, and `LLM_TIMEOUT_SECONDS`.

The Streamlit app loads `backend/.env` on startup, so local UI requests automatically send `CODEBASE_API_KEY` as `X-API-Key`. Direct API calls to `/api/*` must include the same header; `GET /health` remains public.

## Project Structure
- `codebase-intelligence-assistant/pyrightconfig.json` - Python type-checking configuration.
- `codebase-intelligence-assistant/frontend/` - Streamlit application.
- `codebase-intelligence-assistant/frontend/app.py` - Streamlit navigation shell.
- `codebase-intelligence-assistant/frontend/api_client.py` - Frontend HTTP client for backend routes.
- `codebase-intelligence-assistant/frontend/pages/` - Streamlit feature pages.
- `codebase-intelligence-assistant/backend/` - FastAPI backend.
- `codebase-intelligence-assistant/backend/app/` - Backend routes and services.
- `codebase-intelligence-assistant/backend/requirements.txt` - Backend Python dependencies.
- `codebase-intelligence-assistant/backend/tests/` - Backend tests.
- `codebase-intelligence-assistant/scripts/` - Helper scripts.
- `codebase-intelligence-assistant/.env.example` - Project-level environment template.
- `codebase-intelligence-assistant/.gitignore` - Git ignore rules.
- `codebase-intelligence-assistant/LICENSE` - MIT license.

## API Endpoints
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Backend health check. |
| POST | `/api/import` | Clone or reuse a GitHub repo and index it. |
| POST | `/api/index-repo` | Re-index an already imported repository. |
| GET | `/api/repos` | List imported repositories and index status. |
| POST | `/api/repos/{repo_name}/delete` | Delete an imported repository by name. |
| DELETE | `/api/repos/{id}` | Delete a repository for the React-compatible route shape. |
| GET | `/api/repos/{id}/files` | List files for a repository. |
| POST | `/api/search` | Search indexed chunks. |
| POST | `/api/chat` | Ask questions about indexed code. |
| POST | `/api/architecture-summary` | Generate an architecture summary. |
| POST | `/api/architecture` | React-compatible architecture summary endpoint. |
| POST | `/api/generate-readme` | Generate README content for an indexed repo. |
| POST | `/api/readme` | React-compatible README generation endpoint. |
| POST | `/api/export-readme` | Export generated README content. |
| POST | `/api/setup-guide` | Generate setup instructions. |
| POST | `/api/setup` | React-compatible setup guide endpoint. |
| POST | `/api/find-bugs` | Analyze indexed chunks for likely bugs. |
| POST | `/api/bugs` | React-compatible bug analysis endpoint. |
| POST | `/api/security-scan` | Run a security scan over indexed code. |
| POST | `/api/security` | React-compatible security scan endpoint. |
| GET | `/api/citations` | List stored chunk citations. |
| DELETE | `/api/citations/{id}` | Delete one citation. |
| GET | `/api/citations/export` | Export citations for React-compatible clients. |
| POST | `/api/citations-export` | Export selected citations. |

## License
MIT
