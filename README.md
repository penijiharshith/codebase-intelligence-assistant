# Codebase Intelligence Assistant

AI codebase understanding assistant that imports GitHub repositories, indexes source files into ChromaDB, and lets users search, chat, inspect architecture, generate README/setup guidance, and review bugs or security concerns with citations.

## Problem

Large codebases are hard to understand quickly. Developers often need to answer questions like where a feature lives, how modules connect, what setup steps are required, and which files are relevant before they can safely make changes.

## Solution

Codebase Intelligence Assistant provides a FastAPI backend and Streamlit UI for repository import, chunking, vector indexing, semantic search, and Groq-backed code intelligence workflows. Answers are grounded in indexed chunks and include citation metadata so users can trace results back to files and line ranges.

## Key Features

- Import a GitHub repository URL and clone or reuse a local copy.
- Index readable source files into configurable chunks.
- Store embeddings in ChromaDB using a configurable local path.
- Semantic code search over indexed repositories.
- Chat with repository context and source citations.
- Architecture summary generation.
- README generation and export.
- Setup guide generation.
- Bug-finder and security-scan helper routes.
- Citation listing, deletion, and export as JSON, CSV, or TXT.
- Streamlit frontend pages for home, repositories, files, chat, search, citations, architecture, README, bug finder, security, and setup guide.
- API-key protection for `/api/*` routes with public `/health`.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic
- **Frontend:** Streamlit
- **Vector database:** ChromaDB
- **Repository import:** GitPython
- **AI:** Groq API with `llama-3.3-70b-versatile`
- **Embeddings:** `sentence-transformers` default model from `.env.example`
- **Testing:** Backend pytest tests for API-key auth and architecture detection

## Architecture and Workflow

1. The user imports a GitHub repository through the Streamlit UI or `POST /api/import`.
2. The backend validates the URL, clones or reuses the repository under `backend/repos/`, and reads supported files.
3. Files are chunked using `CHUNK_SIZE` and `CHUNK_OVERLAP`.
4. Embeddings are stored in ChromaDB at `CHROMA_DB_PATH`.
5. Search, chat, architecture, README, setup, bug, security, and citation routes retrieve indexed chunks.
6. The Streamlit frontend calls the FastAPI backend with `CODEBASE_API_KEY`.

## Setup

```bash
git clone <repo-url>
cd codebase-intelligence-assistant
cp .env.example .env
```

Backend:

```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
```

Frontend:

```bash
cd ../frontend
cp .env.example .env
pip install -r requirements.txt
```

## Environment Variables

Backend variables from `backend/.env.example`:

| Variable | Required | Purpose |
| --- | --- | --- |
| `CODEBASE_API_KEY` | Yes | Local API key required in the `X-API-Key` header for `/api/*` routes. |
| `GROQ_API_KEY` | Yes | Groq API key for chat, summaries, README, setup, bug, and security helpers. |
| `GROQ_MODEL` | Optional | Groq model name. |
| `EMBEDDING_MODEL` | Optional | Sentence-transformers embedding model. |
| `CHROMA_DB_PATH` | Optional | Local ChromaDB storage path. |
| `CHUNK_SIZE` | Optional | Source chunk size. |
| `CHUNK_OVERLAP` | Optional | Overlap between chunks. |
| `TOP_K_DEFAULT` | Optional | Default retrieval count. |
| `LLM_TEMPERATURE` | Optional | Model temperature for generated responses. |
| `LLM_TIMEOUT_SECONDS` | Optional | Timeout for LLM calls. |

The Streamlit frontend has its own `.env.example`; set the same `CODEBASE_API_KEY` there so local UI requests can call protected `/api/*` routes.

## Run Locally

Start the backend:

```bash
cd backend
uvicorn app.main:app --reload
```

Start the frontend in a second terminal:

```bash
cd frontend
streamlit run app.py
```

Open the Streamlit URL shown in the terminal.

## Deploy on Railway

Railway deploys this repository as two services. The root
`docker-compose.yml` is the Railway-supported multi-service import format for
this Python/Streamlit monorepo: it creates the API, UI, and API volume from one
import. The FastAPI backend remains private and owns the persistent volume; the
Streamlit frontend is the only public service.

### 1. Create and configure the services

1. Push this repository to GitHub and create an empty Railway project.
2. Import the root `docker-compose.yml` into the Railway project canvas. The
   import creates `codebase-intelligence-api`, `codebase-intelligence-ui`, and
   the `codebase-intelligence-data` volume as staged changes.
3. Connect the same GitHub repository to each imported service.
4. Confirm **Root Directory** is `/backend` for `codebase-intelligence-api` and
   `/frontend` for `codebase-intelligence-ui`.

The Compose build contexts explicitly select `backend/Dockerfile` and
`frontend/Dockerfile`; Railway therefore builds both services with Docker, not
Railpack. No root `railway.json` is used because Railway configuration files
configure a single service and cannot declare a multi-service Python monorepo.

### 2. Configure the API service

Set these Railway service variables. Mark both keys as sealed:

```env
GROQ_API_KEY=<your-groq-api-key>
CODEBASE_API_KEY=<a-long-random-secret>
REPOS_DIR=/data/repos
CHROMA_DB_PATH=/data/chroma_db
GROQ_MODEL=llama-3.3-70b-versatile
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHUNK_SIZE=1000
CHUNK_OVERLAP=100
TOP_K_DEFAULT=5
LLM_TEMPERATURE=0.3
LLM_TIMEOUT_SECONDS=180
```

The Compose import attaches the `codebase-intelligence-data` Railway Volume to
`codebase-intelligence-api` at `/data`. Confirm that mount path after import.
The backend creates `/data/repos` and `/data/chroma_db` at startup, so imported
repositories and ChromaDB data persist across deployments. Do not attach this
volume to the UI service or run more than one API replica.

### 3. Configure the UI service

Set these Railway service variables:

```env
BACKEND_URL=http://${{codebase-intelligence-api.RAILWAY_PRIVATE_DOMAIN}}:${{codebase-intelligence-api.PORT}}
CODEBASE_API_KEY=${{codebase-intelligence-api.CODEBASE_API_KEY}}
```

`BACKEND_URL` resolves to the API's Railway private DNS name and port at deploy
time. The API therefore has no public domain and all UI-to-API traffic stays on
Railway's private network.

### 4. Deploy and verify

1. Deploy the API service, then deploy the UI service.
2. Generate a public domain only for `codebase-intelligence-ui`.
3. Open the UI URL and confirm its sidebar reports **Backend Online**.
4. Import a small public GitHub HTTPS repository and verify that search works.

Do not commit secrets. The Streamlit UI is public after assigning its domain;
add end-user authentication and request limits before sharing it broadly. The
current import flow supports public GitHub HTTPS URLs; SSH repository URLs need
a separately configured deploy key.

## Verification

```bash
python -m compileall .
pytest backend/tests
```

Run `pytest` only when it is already available in your Python environment.

## Project Structure

```text
backend/app/main.py              FastAPI app setup
backend/app/routes/              Health and repository intelligence routes
backend/app/services/            Import, indexing, search, chat, README, setup, bug, and security services
backend/app/security.py          API-key dependency
backend/tests/                   Backend tests
frontend/app.py                  Streamlit navigation shell
frontend/pages/                  Streamlit feature pages
frontend/components/             Display components for results
frontend/api_client.py           Backend API client
```

## API Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Public backend health check. |
| `POST` | `/api/import` | Import and index a GitHub repository. |
| `POST` | `/api/index-repo` | Re-index an imported repository. |
| `GET` | `/api/repos` | List imported repositories and index status. |
| `POST` | `/api/repos/{repo_name}/delete` | Delete an imported repository by name. |
| `DELETE` | `/api/repos/{id}` | Delete a repository through the React-compatible route shape. |
| `GET` | `/api/repos/{id}/files` | List files for a repository. |
| `POST` | `/api/search` | Search indexed chunks. |
| `POST` | `/api/chat` | Ask questions about indexed code. |
| `POST` | `/api/architecture-summary` | Generate an architecture summary. |
| `POST` | `/api/architecture` | React-compatible architecture summary endpoint. |
| `POST` | `/api/generate-readme` | Generate README content. |
| `POST` | `/api/readme` | React-compatible README endpoint. |
| `POST` | `/api/export-readme` | Export generated README content. |
| `POST` | `/api/setup-guide` | Generate setup instructions. |
| `POST` | `/api/setup` | React-compatible setup endpoint. |
| `POST` | `/api/find-bugs` | Analyze indexed chunks for likely bugs. |
| `POST` | `/api/bugs` | React-compatible bug endpoint. |
| `POST` | `/api/security-scan` | Run a security scan over indexed code. |
| `POST` | `/api/security` | React-compatible security endpoint. |
| `GET` | `/api/citations` | List chunk citations. |
| `DELETE` | `/api/citations/{id}` | Delete one citation. |
| `GET` | `/api/citations/export` | Export citations for React-compatible clients. |
| `POST` | `/api/citations-export` | Export selected citations. |

## Screenshots and Demo

Screenshots are not committed yet. Recommended additions:

- Repository import page after indexing a repo.
- Search results with file and line citations.
- Chat answer showing cited source chunks.
- Architecture summary page.

## Challenges Solved

- Turning arbitrary repositories into searchable source chunks.
- Keeping LLM answers grounded with citation metadata.
- Separating import, file reading, chunking, vector storage, and generation services.
- Protecting API routes with a local API key while keeping `/health` public.
- Supporting multiple code-intelligence workflows from one indexed repository.

## What I Learned

- How to build a practical RAG workflow around source code.
- How to combine FastAPI, Streamlit, ChromaDB, and Groq in one developer tool.
- How to structure backend services so indexing, search, chat, and analysis remain maintainable.
- How to expose AI features with traceable citations instead of ungrounded answers.

## Future Improvements

- Add committed screenshots and a short demo GIF.
- Add more tests around repository import, chunking, and search behavior.
- Add progress reporting for long indexing jobs.
- Add optional local LLM support if the app is extended beyond the current Groq integration.
- Add deployment notes for a hosted backend/frontend setup.

## Interview Explanation

**Problem:** Developers need to understand unfamiliar codebases quickly, but manual searching and reading takes time.

**Solution:** I built a RAG-style assistant that imports repositories, indexes source chunks in ChromaDB, and provides semantic search, chat, architecture, README, setup, bug, and security workflows.

**My role:** I implemented the FastAPI backend, Streamlit frontend, repository indexing flow, vector search integration, AI service routes, and tests.

**Tech stack:** Python, FastAPI, Streamlit, ChromaDB, GitPython, sentence-transformers, Groq, pytest.

**Main features:** Repo import, source chunking, semantic search, chat with citations, architecture summary, README/setup generation, bug and security helpers.

**Challenges:** Reliable file reading, chunking source code, grounding AI outputs with citations, securing local routes, and organizing multiple AI workflows.

**Output/demo:** A local developer tool for exploring and understanding repositories through searchable indexed code.

## License

MIT
