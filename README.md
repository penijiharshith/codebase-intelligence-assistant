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

## Deploy on Render

The repository includes a two-service Render Blueprint in `render.yaml`:

- `codebase-intelligence-api` is a private FastAPI service with a 5 GB persistent
  disk mounted at `/data`. Imported repositories and ChromaDB collections survive
  redeployments.
- `codebase-intelligence-ui` is the public Streamlit service. It reaches the API
  through Render's private network; the API has no public URL.

### Deploy steps

1. Push this repository to GitHub and sign in to [Render](https://render.com).
2. Select **New +** → **Blueprint**, then select this repository and its
   `render.yaml` file.
3. Provide `GROQ_API_KEY` when Render prompts for it.
4. Enter the **same** long random `CODEBASE_API_KEY` for both services when
   prompted. It secures frontend-to-backend requests over the private network.
5. Open the public `codebase-intelligence-ui` URL and confirm the sidebar shows
   **Backend Online**.

The default plan is Render Starter because the private API and persistent disk
are not available on the free tier. Do not expose the API publicly or commit
either API key. The backend has one persistent disk and must run as a single
instance; it is not safe to scale horizontally without moving repository and
vector storage to shared services. The Streamlit service itself is public: for
anything beyond a private demo, add end-user authentication and request limits
before launch. The current import flow supports public GitHub HTTPS URLs; SSH
repository URLs require a separately configured deploy key and are not part of
this Render setup.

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
