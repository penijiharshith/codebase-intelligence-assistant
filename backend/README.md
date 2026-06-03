# Codebase Intelligence Assistant

FastAPI backend for the Codebase Intelligence Assistant project.

## Setup

1. Open the backend folder:

   ```bash
   cd codebase-intelligence-assistant/backend
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Confirm the `.env` settings:

   ```bash
   EMBEDDING_MODEL=all-MiniLM-L6-v2
   CHROMA_DB_PATH=backend/chroma_db
   CHUNK_SIZE=1000
   CHUNK_OVERLAP=100
   TOP_K_DEFAULT=5
   LLM_PROVIDER=ollama
   LLM_MODEL=qwen2.5-coder:3b
   OLLAMA_BASE_URL=http://localhost:11434/v1
   LLM_TEMPERATURE=0.3
   ```

   For local chat and AI analysis, install Ollama and pull the local model:

   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ollama serve
   ollama pull qwen2.5-coder:3b
   ```

   To use OpenAI chat instead, set `LLM_PROVIDER=openai`, set `LLM_MODEL=gpt-4o-mini`, and add `OPENAI_API_KEY`.
   To use Gemini chat instead, set `LLM_PROVIDER=gemini`, set `LLM_MODEL=gemini-2.0-flash`, and add `GEMINI_API_KEY`.

5. Run the backend:

   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://127.0.0.1:8000`.

## Health Check

Visit `http://127.0.0.1:8000/health` to confirm the API is running.

## Import a Repository

Send a `POST` request to `http://127.0.0.1:8000/api/import-repo` with a GitHub repository URL:

```json
{
  "repo_url": "https://github.com/user/repo.git"
}
```

Imported repositories are stored in the `repos` folder.

## Index a Repository

After importing a repository, index it into ChromaDB:

```bash
curl -X POST http://localhost:8000/api/index-repo \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo"}'
```

ChromaDB data is stored under `chroma_db` by default.

## List Repository Files

After importing a repository, list the valid files that can be analyzed:

```bash
curl http://localhost:8000/api/repos/example-repo/files
```

The response includes file paths, detected languages, total line counts, and the number of skipped unreadable files.

## Search Indexed Code

After importing and indexing a repository, search relevant code chunks:

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "query": "how does login work", "top_k": 5}'
```

Search results include file path, line range, language, code content, similarity score, and chunk id.

## Chat With a Repository

After importing and indexing a repository, ask a codebase question with cited sources:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "question": "how does login work", "top_k": 5}'
```

The answer includes file-level sources with exact line ranges.

## Export Citations

Export saved chunk citations from ChromaDB:

```bash
curl -X POST http://localhost:8000/api/citations-export \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "chunk_ids": ["example-repo__app.py__1_20"], "format": "json"}'
```

## Architecture Summary

Generate an AI-assisted architecture summary for an indexed repository:

```bash
curl -X POST http://localhost:8000/api/architecture-summary \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo"}'
```

## Generate a README

Generate a professional README from indexed chunks, architecture signals, dependencies, API routes, and setup hints:

```bash
curl -X POST http://localhost:8000/api/generate-readme \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "template": "comprehensive"}'
```

Supported templates are `comprehensive`, `quick_start`, and `api_documentation`.

Save the generated README into the cloned repository as `GENERATED_README.md`:

```bash
curl -X POST http://localhost:8000/api/export-readme \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "format": "md"}'
```

## Find Bugs

Analyze indexed chunks for likely bugs, reliability issues, and suggested fixes:

```bash
curl -X POST http://localhost:8000/api/find-bugs \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "focus_areas": ["authentication", "database"]}'
```

Supported focus areas are `all_areas`, `authentication`, `database`, `api_routes`, `file_io`, and `error_handling`.

## Security Scan

Scan indexed chunks and repository config files for common security issues:

```bash
curl -X POST http://localhost:8000/api/security-scan \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo", "scan_types": ["hardcoded_secrets", "sql_injection"]}'
```

Supported scan types are `all_scans`, `hardcoded_secrets`, `sql_injection`, `xss_vulnerabilities`, `authentication_issues`, `cors_issues`, `deserialization`, `path_traversal`, and `input_validation`.

## Setup Guide

Generate beginner-friendly setup instructions from detected dependencies, env vars, startup commands, Docker files, and architecture signals:

```bash
curl -X POST http://localhost:8000/api/setup-guide \
  -H "Content-Type: application/json" \
  -d '{"repo_name": "example-repo"}'
```

## Frontend

From the project root, run:

```bash
streamlit run frontend/app.py
```
