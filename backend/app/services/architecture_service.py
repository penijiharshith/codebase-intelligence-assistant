import logging
import os
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from app.services.chat_service import (
    LLMAPIError,
    LLMConfigurationError,
    generate_llm_text,
    get_llm_settings,
)


logger = logging.getLogger(__name__)

ARCHITECTURE_SYSTEM_PROMPT = """
Analyze this codebase structure and provide:
1. Frontend Architecture (if exists)
2. Backend Architecture (if exists)
3. API Design (routes, endpoints, patterns)
4. Data Storage (database type, schema patterns)
5. Authentication/Authorization
6. Main Data Flow (how data moves through system)
7. Key Dependencies
8. Architecture Pattern (MVC, microservices, monolith, etc.)

Be concise and technical but beginner-friendly.
Include short "Why does it work this way?" notes for important design choices.
""".strip()

MAX_CONTEXT_CHUNKS = 35
MAX_CHUNK_CHARS = 1600
_SUMMARY_CACHE: dict[str, dict[str, Any]] = {}


class ArchitectureServiceError(Exception):
    """Raised when architecture analysis cannot be completed."""


class ArchitectureNotIndexedError(ArchitectureServiceError):
    """Raised when a repository has no chunks available for analysis."""


def generate_architecture_summary(
    repo_name: str,
    cache_architecture_summary: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    """Generate an AI-assisted architecture summary for an indexed repository."""
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise ArchitectureServiceError("Repository name is required.")

    if cache_architecture_summary and not refresh and cleaned_repo_name in _SUMMARY_CACHE:
        return _SUMMARY_CACHE[cleaned_repo_name]

    chunks = _load_indexed_chunks(cleaned_repo_name)

    if not chunks:
        raise ArchitectureNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        )

    logger.info("Generating architecture summary for repo '%s'.", cleaned_repo_name)

    frontend_framework = detect_framework(chunks, "frontend")
    backend_framework = detect_framework(chunks, "backend")
    api_style = detect_api_style(chunks)
    database_type = detect_database(chunks)
    auth_method = detect_auth_method(chunks)
    key_files = extract_key_files_from_chunks(chunks)
    patterns = detect_architecture_patterns(chunks, frontend_framework, backend_framework)
    main_flow = build_main_flow(frontend_framework, backend_framework, database_type, api_style)
    llm_context = build_architecture_context(
        repo_name=cleaned_repo_name,
        chunks=chunks,
        frontend_framework=frontend_framework,
        backend_framework=backend_framework,
        api_style=api_style,
        database_type=database_type,
        auth_method=auth_method,
        patterns=patterns,
        key_files=key_files,
    )

    provider, model, temperature = get_llm_settings()
    architecture_text = generate_architecture_llm_response(
        provider=provider,
        model=model,
        temperature=temperature,
        context=llm_context,
    )

    summary = {
        "repo_name": cleaned_repo_name,
        "architecture": architecture_text,
        "frontend": {
            "framework": frontend_framework,
            "description": describe_frontend(frontend_framework),
        },
        "backend": {
            "framework": backend_framework,
            "description": describe_backend(backend_framework),
        },
        "database": {
            "type": database_type,
            "description": describe_database(database_type),
        },
        "auth": {
            "method": auth_method,
            "description": describe_auth(auth_method),
        },
        "api_style": {
            "type": api_style,
            "description": describe_api_style(api_style),
        },
        "main_flow": main_flow,
        "patterns": patterns,
        "key_files": key_files,
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
    }

    if cache_architecture_summary:
        _SUMMARY_CACHE[cleaned_repo_name] = summary

    return summary


def detect_framework(chunks: list[dict], language: str) -> str:
    """Detect frontend or backend frameworks from indexed code chunks."""
    searchable_text = _joined_text(chunks)
    file_paths = " ".join(chunk.get("file_path", "").lower() for chunk in chunks)
    normalized_language = language.lower()
    frontend_patterns = {
        "Next.js": ["next.config", '"next"', "from 'next", 'from "next'],
        "React": ["react", "jsx", "tsx", "useeffect", "usestate"],
        "Vue": ["vue", "definecomponent", ".vue"],
        "Angular": ["@angular", "angular.json"],
        "Svelte": ["svelte", ".svelte"],
        "Streamlit": ["streamlit", "st.title", "st.button"],
    }
    backend_patterns = {
        "FastAPI": ["fastapi", "apirouter", "@router.", "uvicorn"],
        "Django": ["django", "urlpatterns", "models.model"],
        "Flask": ["flask", "@app.route"],
        "Express": ["express", "app.get(", "router.post("],
        "NestJS": ["@nestjs", "controller(", "injectable("],
        "Spring Boot": ["springbootapplication", "restcontroller", "springframework"],
    }

    if normalized_language == "frontend":
        patterns = frontend_patterns
    elif normalized_language in {"backend", "python", "java"}:
        patterns = backend_patterns
    elif normalized_language in {"javascript", "typescript", "jsx", "tsx"}:
        patterns = {**frontend_patterns, **backend_patterns}
    else:
        patterns = {}

    framework_match = _best_pattern_match(searchable_text, file_paths, patterns)

    if framework_match != "Unknown":
        return framework_match

    if normalized_language == "frontend" and _has_vanilla_frontend_signal(chunks):
        return "HTML, CSS, JavaScript"

    if normalized_language == "backend" and _has_php_signal(chunks):
        return "PHP"

    return "Unknown"


def identify_entry_points(chunks: list) -> list[str]:
    """Find likely main files, routes, models, and app entry points."""
    entry_tokens = [
        "main.py",
        "app.py",
        "server.js",
        "index.js",
        "index.ts",
        "package.json",
        "routes",
        "router",
        "models",
        "schema",
        "config",
    ]
    paths = sorted({chunk.get("file_path", "") for chunk in chunks})

    return [
        path
        for path in paths
        if any(token in path.lower() for token in entry_tokens)
    ]


def extract_key_files(repo_name: str, top_n: int = 5) -> list[str]:
    """Return important indexed files for a repository."""
    chunks = _load_indexed_chunks(repo_name)
    return extract_key_files_from_chunks(chunks, top_n=top_n)


def extract_key_files_from_chunks(chunks: list[dict], top_n: int = 5) -> list[str]:
    """Rank files by likely architectural importance."""
    scores: Counter[str] = Counter()

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        path_lower = file_path.lower()
        content_lower = chunk.get("content", "").lower()

        scores[file_path] += 1

        for token in ["main", "app", "server", "route", "router", "model", "schema", "config"]:
            if token in path_lower:
                scores[file_path] += 3

        for token in ["fastapi", "express", "react", "django", "database", "auth", "login"]:
            if token in content_lower:
                scores[file_path] += 2

    return [file_path for file_path, _ in scores.most_common(top_n)]


def detect_api_style(chunks: list[dict]) -> str:
    text = _joined_text(chunks)

    if "graphql" in text or "gql" in text:
        return "GraphQL"

    if any(token in text for token in ["@router.", "app.get(", "app.post(", "fetch(", "requests."]):
        return "REST"

    if "grpc" in text or "protobuf" in text:
        return "gRPC"

    return "Unknown"


def detect_database(chunks: list[dict]) -> str:
    text = _joined_text(chunks)
    patterns = {
        "PostgreSQL": ["postgres", "psycopg", "asyncpg", "pgvector"],
        "MongoDB": ["mongodb", "mongoose", "pymongo"],
        "SQLite": ["sqlite", "sqlite3"],
        "Firebase": ["firebase", "firestore"],
        "MySQL": ["mysql", "mysqli_connect", "mysqli_query", "new mysqli", "pymysql"],
        "Redis": ["redis"],
        "ChromaDB": ["chromadb", "chroma"],
    }

    return _first_pattern_match(text, patterns)


def detect_auth_method(chunks: list[dict]) -> str:
    text = _joined_text(chunks)

    if _has_php_session_auth_signal(chunks, text):
        return "Custom PHP session-based authentication"

    patterns = {
        "JWT": ["jwt", "bearer", "jsonwebtoken"],
        "OAuth": ["oauth", "openid", "google login", "github login"],
        "Session cookies": ["session", "cookie", "set-cookie"],
        "API key": ["api_key", "x-api-key", "authorization"],
    }

    return _first_pattern_match(text, patterns)


def detect_architecture_patterns(
    chunks: list[dict],
    frontend_framework: str,
    backend_framework: str,
) -> list[str]:
    paths = [chunk.get("file_path", "").lower() for chunk in chunks]
    text = _joined_text(chunks)
    patterns = []

    if backend_framework != "Unknown" and frontend_framework != "Unknown":
        patterns.append("client-server")

    if any("/routes/" in path or "/controllers/" in path for path in paths):
        patterns.append("route-controller organization")

    if any("/models/" in path or "models.py" in path for path in paths):
        patterns.append("model-based data layer")

    if "async def" in text or "await " in text:
        patterns.append("async processing")

    if len({path.split("/")[0] for path in paths if "/" in path}) <= 3:
        patterns.append("monolith")

    return patterns or ["layered application"]


def build_architecture_context(
    repo_name: str,
    chunks: list[dict],
    frontend_framework: str,
    backend_framework: str,
    api_style: str,
    database_type: str,
    auth_method: str,
    patterns: list[str],
    key_files: list[str],
) -> str:
    file_structure = "\n".join(sorted({chunk.get("file_path", "") for chunk in chunks})[:120])
    chunk_context = []

    for chunk in _select_context_chunks(chunks, key_files):
        chunk_context.append(
            "\n".join(
                [
                    f"File: {chunk.get('file_path')}",
                    f"Lines: {chunk.get('start_line')}-{chunk.get('end_line')}",
                    f"Language: {chunk.get('language')}",
                    "Content:",
                    chunk.get("content", "")[:MAX_CHUNK_CHARS],
                ]
            )
        )

    return "\n\n".join(
        [
            f"Repository: {repo_name}",
            "Detected signals:",
            f"- Frontend framework: {frontend_framework}",
            f"- Backend framework: {backend_framework}",
            f"- API style: {api_style}",
            f"- Database/storage: {database_type}",
            f"- Authentication: {auth_method}",
            f"- Architecture patterns: {', '.join(patterns)}",
            "File structure:",
            file_structure,
            "Representative code chunks:",
            "\n\n---\n\n".join(chunk_context),
        ]
    )


def generate_architecture_llm_response(
    provider: str,
    model: str,
    temperature: float,
    context: str,
) -> str:
    """Generate an architecture explanation with the configured LLM."""
    return _clean_llm_text(
        generate_llm_text(
            provider=provider,
            model=model,
            temperature=temperature,
            system_prompt=ARCHITECTURE_SYSTEM_PROMPT,
            user_prompt=context,
            request_label="architecture",
        )
    )


def describe_frontend(framework: str) -> str:
    if framework == "Unknown":
        return "No clear frontend framework was detected in the indexed chunks."

    if framework == "HTML, CSS, JavaScript":
        return "Plain HTML, CSS, and JavaScript provide the browser UI without a larger frontend framework."

    return f"{framework} appears to provide the user interface layer."


def describe_backend(framework: str) -> str:
    if framework == "Unknown":
        return "No clear backend framework was detected in the indexed chunks."

    if framework == "PHP":
        return "PHP appears to handle server-side routing and application logic."

    return f"{framework} appears to handle server-side routing and application logic."


def describe_database(database_type: str) -> str:
    if database_type == "Unknown":
        return "No clear database or storage layer was detected."

    return f"{database_type} appears in the indexed code as the storage layer."


def describe_auth(auth_method: str) -> str:
    if auth_method == "Unknown":
        return "No clear authentication pattern was detected."

    if auth_method == "Custom PHP session-based authentication":
        return "The PHP code appears to manage login state with built-in session handling."

    return f"{auth_method} appears to be used for authentication or authorization."


def describe_api_style(api_style: str) -> str:
    if api_style == "Unknown":
        return "No clear API style was detected."

    return f"{api_style} appears to be the primary API communication style."


def build_main_flow(
    frontend_framework: str,
    backend_framework: str,
    database_type: str,
    api_style: str,
) -> str:
    parts = []

    if frontend_framework != "Unknown":
        parts.append(f"The {frontend_framework} frontend collects user actions.")

    if backend_framework != "Unknown":
        parts.append(f"Requests are handled by the {backend_framework} backend.")

    if api_style != "Unknown":
        parts.append(f"Components communicate through {api_style} APIs.")

    if database_type != "Unknown":
        parts.append(f"Persistent data is stored or queried through {database_type}.")

    if not parts:
        return "The main data flow is not clear from the indexed chunks."

    return " ".join(parts)


def _load_indexed_chunks(repo_name: str) -> list[dict[str, Any]]:
    try:
        from app.services.vector_store import VectorStoreError, get_all_chunks

        return get_all_chunks(repo_name)
    except VectorStoreError as error:
        raise ArchitectureNotIndexedError(
            f"Repository '{repo_name}' has not been indexed yet."
        ) from error


def _generate_openai_architecture(model: str, temperature: float, context: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("OPENAI_API_KEY is required when using OpenAI.")

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": ARCHITECTURE_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
        )
        answer = response.choices[0].message.content
    except Exception as error:
        raise LLMAPIError(
            "OpenAI architecture request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(answer)


def _generate_gemini_architecture(model: str, temperature: float, context: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("GEMINI_API_KEY is required when using Gemini.")

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(model_name=model)
        response = gemini_model.generate_content(
            "\n\n".join([ARCHITECTURE_SYSTEM_PROMPT, context]),
            generation_config={"temperature": temperature},
        )
        answer = response.text
    except Exception as error:
        raise LLMAPIError(
            "Gemini architecture request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(answer)


def _select_context_chunks(chunks: list[dict], key_files: list[str]) -> list[dict]:
    key_file_set = set(key_files)
    prioritized = [
        chunk
        for chunk in chunks
        if chunk.get("file_path") in key_file_set
    ]
    remaining = [
        chunk
        for chunk in chunks
        if chunk.get("file_path") not in key_file_set
    ]

    return (prioritized + remaining)[:MAX_CONTEXT_CHUNKS]


def _joined_text(chunks: list[dict]) -> str:
    return "\n".join(
        (
            f"{chunk.get('file_path', '')}\n"
            f"{chunk.get('language', '')}\n"
            f"{chunk.get('content', '')}"
        ).lower()
        for chunk in chunks
    )


def _best_pattern_match(
    searchable_text: str,
    file_paths: str,
    patterns: dict[str, list[str]],
) -> str:
    best_match = "Unknown"
    best_score = 0

    for framework, tokens in patterns.items():
        score = sum(1 for token in tokens if token in searchable_text or token in file_paths)

        if score > best_score:
            best_match = framework
            best_score = score

    return best_match


def _has_php_signal(chunks: list[dict]) -> bool:
    return any(
        chunk.get("language", "").lower() == "php"
        or chunk.get("file_path", "").lower().endswith(".php")
        or "<?php" in chunk.get("content", "").lower()
        for chunk in chunks
    )


def _has_vanilla_frontend_signal(chunks: list[dict]) -> bool:
    paths = [chunk.get("file_path", "").lower() for chunk in chunks]
    text = _joined_text(chunks)

    if any(path.endswith((".html", ".css")) for path in paths):
        return True

    browser_js_tokens = [
        "document.",
        "window.",
        "addeventlistener",
        "queryselector",
        "getelementbyid",
        "fetch(",
    ]

    return any(path.endswith(".js") for path in paths) and any(
        token in text for token in browser_js_tokens
    )


def _has_php_session_auth_signal(chunks: list[dict], text: str) -> bool:
    if not _has_php_signal(chunks):
        return False

    php_session_tokens = [
        "session_start(",
        "$_session",
        "phpsessid",
        "sessionstorage",
        "session_id(",
        "session_name(",
    ]

    if any(token in text for token in php_session_tokens):
        return True

    return "setcookie(" in text and "session" in text


def _first_pattern_match(text: str, patterns: dict[str, list[str]]) -> str:
    for name, tokens in patterns.items():
        if any(token in text for token in tokens):
            return name

    return "Unknown"


def _clean_llm_text(answer: str | None) -> str:
    if not answer or not answer.strip():
        raise LLMAPIError("The LLM returned an empty architecture summary.")

    return answer.strip()
