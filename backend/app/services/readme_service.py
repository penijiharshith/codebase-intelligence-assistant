import html
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.services.architecture_service import (
    ArchitectureNotIndexedError,
    ArchitectureServiceError,
    detect_api_style,
    detect_auth_method,
    detect_database,
    detect_framework,
    extract_key_files_from_chunks,
    generate_architecture_summary,
    identify_entry_points,
)
from app.services.chat_service import (
    LLMAPIError,
    LLMConfigurationError,
    generate_llm_text,
    get_llm_settings,
)


logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPOS_DIR = BACKEND_DIR / "repos"
GENERATED_README_FILENAME = "GENERATED_README.md"
MAX_CONTEXT_CHUNKS = 35
MAX_CHUNK_CHARS = 1400

README_SYSTEM_PROMPT = """
You generate professional README.md files from codebase analysis.
Write beginner-friendly documentation with correct Markdown heading hierarchy,
a table of contents, practical setup commands, and concise technical explanations.
If a detail is inferred rather than explicit in the code, say so plainly.
Do not invent credentials, private URLs, or exact behavior that is not supported by context.
""".strip()

README_USER_PROMPT = """
Generate a professional README.md for this codebase with sections:

# [Project Name]
Brief description of what the project does.

## Features
- Key features (inferred from codebase)

## Tech Stack
- List technologies detected

## Project Structure
- Explain folder organization

## Installation
- Setup steps (inferred from package.json, requirements.txt, etc.)

## Configuration
- Environment variables needed

## Running the Project
- How to start frontend, backend, etc.

## API Endpoints (if REST API)
- List major routes with descriptions

## Database
- Schema overview if database exists

## Architecture
- High-level architecture explanation

## Contributing
- Basic contribution guidelines

Keep it beginner-friendly and well-formatted.
""".strip()

SUPPORTED_TEMPLATES = {
    "comprehensive",
    "quick_start",
    "api_documentation",
}
SUPPORTED_EXPORT_FORMATS = {"md", "txt", "html"}
_README_CACHE: dict[tuple[str, str], dict[str, Any]] = {}


class ReadmeServiceError(Exception):
    """Raised when README generation or export cannot be completed."""


class ReadmeNotIndexedError(ReadmeServiceError):
    """Raised when a repository has no indexed chunks to document."""


def generate_readme(
    repo_name: str,
    template: str = "comprehensive",
    cache_readme: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    """Generate a professional README.md from indexed repository chunks."""
    cleaned_repo_name = _clean_repo_name(repo_name)
    cleaned_template = _clean_template(template)
    cache_key = (cleaned_repo_name, cleaned_template)

    if cache_readme and not refresh and cache_key in _README_CACHE:
        cached_result = dict(_README_CACHE[cache_key])
        cached_result["cache_status"] = "hit"
        return cached_result

    chunks = _load_indexed_chunks(cleaned_repo_name)

    if not chunks:
        raise ReadmeNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        )

    logger.info(
        "Generating %s README for repo '%s'.",
        cleaned_template,
        cleaned_repo_name,
    )

    architecture = _load_architecture_summary(cleaned_repo_name)
    dependencies = extract_dependencies(chunks)
    api_routes = extract_api_routes(chunks)
    env_vars = extract_env_vars(chunks)
    schema_patterns = extract_database_schema_patterns(chunks)
    setup_steps = infer_setup_steps(cleaned_repo_name)
    file_structure = build_file_structure_overview(chunks)
    entry_points = identify_entry_points(chunks)
    key_files = extract_key_files_from_chunks(chunks)
    database_type = detect_database(chunks)
    frontend_framework = detect_framework(chunks, "frontend")
    backend_framework = detect_framework(chunks, "backend")
    api_style = detect_api_style(chunks)
    auth_method = detect_auth_method(chunks)
    context = build_readme_context(
        repo_name=cleaned_repo_name,
        template=cleaned_template,
        chunks=chunks,
        architecture=architecture,
        dependencies=dependencies,
        api_routes=api_routes,
        env_vars=env_vars,
        schema_patterns=schema_patterns,
        setup_steps=setup_steps,
        file_structure=file_structure,
        entry_points=entry_points,
        key_files=key_files,
        frontend_framework=frontend_framework,
        backend_framework=backend_framework,
        database_type=database_type,
        api_style=api_style,
        auth_method=auth_method,
    )

    provider, model, temperature = get_llm_settings()
    readme_content = generate_readme_llm_response(
        provider=provider,
        model=model,
        temperature=temperature,
        context=context,
    )
    sections = detect_readme_sections(readme_content, cleaned_template)

    result = {
        "repo_name": cleaned_repo_name,
        "readme_content": readme_content,
        "sections": sections,
        "includes_setup": _includes_setup_content(readme_content, sections),
        "includes_api_docs": bool(api_routes) and _has_section(readme_content, "API"),
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
        "template": cleaned_template,
        "cache_status": "refreshed" if refresh else "generated",
    }

    if cache_readme:
        _README_CACHE[cache_key] = result

    return result


def export_readme(repo_name: str, export_format: str = "md") -> dict[str, Any]:
    """Write a generated README to the repository and return export content."""
    cleaned_repo_name = _clean_repo_name(repo_name)
    cleaned_format = export_format.strip().lower()

    if cleaned_format not in SUPPORTED_EXPORT_FORMATS:
        raise ReadmeServiceError("format must be one of: md, txt, html.")

    readme_result = _get_cached_readme(cleaned_repo_name)

    if readme_result is None:
        readme_result = generate_readme(cleaned_repo_name)

    readme_content = readme_result["readme_content"]
    repo_path = _get_repo_path(cleaned_repo_name)
    output_path = repo_path / GENERATED_README_FILENAME
    output_path.write_text(readme_content, encoding="utf-8")

    if cleaned_format == "html":
        content = markdown_to_basic_html(readme_content)
    else:
        content = readme_content

    return {
        "success": True,
        "repo_name": cleaned_repo_name,
        "format": cleaned_format,
        "file_path": str(output_path),
        "download_link": f"/api/repos/{cleaned_repo_name}/files",
        "message": f"README saved to repos/{cleaned_repo_name}/{GENERATED_README_FILENAME}.",
        "content": content,
    }


def extract_dependencies(chunks: list[dict]) -> dict[str, Any]:
    """Extract dependencies from common package and build files."""
    dependencies: dict[str, Any] = {
        "python": [],
        "node": {},
        "java": [],
        "other": [],
    }

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        filename = Path(file_path).name.lower()
        content = chunk.get("content", "")

        if filename == "requirements.txt":
            dependencies["python"].extend(_parse_requirements_txt(content))
        elif filename == "package.json":
            package_dependencies = _parse_package_json(content)
            dependencies["node"].update(package_dependencies)
        elif filename == "pyproject.toml":
            dependencies["python"].extend(_parse_pyproject_dependencies(content))
        elif filename == "pom.xml":
            dependencies["java"].extend(_parse_pom_dependencies(content))
        elif filename in {"build.gradle", "build.gradle.kts"}:
            dependencies["java"].extend(_parse_gradle_dependencies(content))

    dependencies["python"] = sorted(set(dependencies["python"]))
    dependencies["java"] = sorted(set(dependencies["java"]))
    dependencies["other"] = sorted(set(dependencies["other"]))

    return dependencies


def extract_api_routes(chunks: list[dict]) -> list[dict[str, str]]:
    """Find route definitions from FastAPI, Flask, Django, and Express-style code."""
    routes: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    patterns = [
        re.compile(r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)"),
        re.compile(r"\b(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)"),
        re.compile(r"path\(\s*['\"]([^'\"]+)"),
        re.compile(r"re_path\(\s*['\"]([^'\"]+)"),
    ]

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        content = chunk.get("content", "")
        lines = content.splitlines()

        for line_index, line in enumerate(lines, start=int(chunk.get("start_line", 1))):
            for pattern in patterns:
                for match in pattern.finditer(line):
                    if len(match.groups()) == 1:
                        method = "GET"
                        route_path = match.group(1)
                    else:
                        method = match.group(1).upper()
                        route_path = match.group(2)

                    route_key = (method, route_path, file_path)

                    if route_key in seen:
                        continue

                    seen.add(route_key)
                    routes.append(
                        {
                            "method": method,
                            "path": route_path,
                            "file_path": file_path,
                            "line": str(line_index),
                            "description": _route_description(method, route_path),
                        }
                    )

    return routes


def extract_env_vars(chunks: list[dict]) -> list[str]:
    """Find environment variables referenced by the codebase."""
    env_vars: set[str] = set()
    patterns = [
        re.compile(r"\bos\.getenv\(\s*['\"]([A-Z0-9_]+)['\"]"),
        re.compile(r"\bos\.environ\.get\(\s*['\"]([A-Z0-9_]+)['\"]"),
        re.compile(r"\bos\.environ\[\s*['\"]([A-Z0-9_]+)['\"]\s*\]"),
        re.compile(r"\bprocess\.env\.([A-Z0-9_]+)"),
        re.compile(r"\bimport\.meta\.env\.([A-Z0-9_]+)"),
        re.compile(r"\b([A-Z][A-Z0-9_]{2,})\s*="),
    ]

    for chunk in chunks:
        file_path = chunk.get("file_path", "").lower()
        content = chunk.get("content", "")

        for pattern in patterns:
            for match in pattern.finditer(content):
                candidate = match.group(1)

                if _looks_like_env_var(candidate, file_path):
                    env_vars.add(candidate)

    return sorted(env_vars)


def extract_database_schema_patterns(chunks: list[dict]) -> list[dict[str, str]]:
    """Detect likely models, migrations, and schema files for README context."""
    schema_files = []
    seen_files = set()
    path_tokens = [
        "model",
        "models",
        "schema",
        "schemas",
        "migration",
        "migrations",
        "prisma",
        "typeorm",
        "sequelize",
        "alembic",
    ]
    content_tokens = [
        "class ",
        "models.Model",
        "BaseModel",
        "CREATE TABLE",
        "schema.prisma",
        "mongoose.Schema",
        "Column(",
        "relationship(",
    ]

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        path_lower = file_path.lower()
        content = chunk.get("content", "")

        if file_path in seen_files:
            continue

        if any(token in path_lower for token in path_tokens) or any(
            token in content for token in content_tokens
        ):
            seen_files.add(file_path)
            schema_files.append(
                {
                    "file_path": file_path,
                    "language": chunk.get("language", "text"),
                    "description": "Likely data model, schema, or migration file.",
                }
            )

    return schema_files[:20]


def infer_setup_steps(repo_name: str) -> list[str]:
    """Infer practical setup steps by looking for package and runtime files."""
    repo_path = _get_repo_path(repo_name)
    steps = [
        f"Clone or open the repository folder: `{repo_path.name}`.",
    ]

    if (repo_path / "backend" / "requirements.txt").exists():
        steps.extend(
            [
                "Create a Python virtual environment.",
                "Install backend dependencies with `pip install -r backend/requirements.txt`.",
            ]
        )
    elif (repo_path / "requirements.txt").exists():
        steps.extend(
            [
                "Create a Python virtual environment.",
                "Install dependencies with `pip install -r requirements.txt`.",
            ]
        )

    if (repo_path / "frontend" / "package.json").exists():
        steps.append("Install frontend dependencies with `npm install` inside `frontend/`.")
    elif (repo_path / "package.json").exists():
        steps.append("Install Node dependencies with `npm install`.")

    if (repo_path / "pyproject.toml").exists():
        steps.append("Install Python project dependencies from `pyproject.toml`.")

    if (repo_path / "Dockerfile").exists() or any(repo_path.glob("docker-compose*.yml")):
        steps.append("Use the Docker files if you prefer containerized setup.")

    has_env_file = any(repo_path.glob(".env*"))

    for folder in ["backend", "frontend"]:
        folder_path = repo_path / folder

        if folder_path.is_dir() and any(folder_path.glob(".env*")):
            has_env_file = True

    if has_env_file:
        steps.append("Copy any `.env.example` files to `.env` and fill in required values.")

    return steps


def build_file_structure_overview(chunks: list[dict], max_files: int = 120) -> list[str]:
    """Return a sorted file structure overview from indexed chunks."""
    paths = sorted({chunk.get("file_path", "") for chunk in chunks if chunk.get("file_path")})
    return paths[:max_files]


def build_readme_context(
    repo_name: str,
    template: str,
    chunks: list[dict],
    architecture: dict[str, Any],
    dependencies: dict[str, Any],
    api_routes: list[dict[str, str]],
    env_vars: list[str],
    schema_patterns: list[dict[str, str]],
    setup_steps: list[str],
    file_structure: list[str],
    entry_points: list[str],
    key_files: list[str],
    frontend_framework: str,
    backend_framework: str,
    database_type: str,
    api_style: str,
    auth_method: str,
) -> str:
    """Build a structured prompt context for README generation."""
    selected_chunks = _select_context_chunks(chunks, key_files)
    chunk_context = []

    for chunk in selected_chunks:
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
            README_USER_PROMPT,
            f"Template style: {template}",
            _template_guidance(template),
            f"Repository name: {repo_name}",
            "Detected tech signals:",
            f"- Frontend framework: {frontend_framework}",
            f"- Backend framework: {backend_framework}",
            f"- API style: {api_style}",
            f"- Database/storage: {database_type}",
            f"- Authentication: {auth_method}",
            "Architecture summary:",
            architecture.get("architecture", ""),
            "File structure:",
            "\n".join(file_structure),
            "Key entry points:",
            "\n".join(entry_points or key_files),
            "Detected dependencies:",
            json.dumps(dependencies, indent=2),
            "Detected API routes:",
            json.dumps(api_routes, indent=2),
            "Detected environment variables:",
            "\n".join(env_vars) if env_vars else "None detected",
            "Detected database schema patterns:",
            json.dumps(schema_patterns, indent=2),
            "Inferred setup steps:",
            "\n".join(f"- {step}" for step in setup_steps),
            "Representative code chunks:",
            "\n\n---\n\n".join(chunk_context),
        ]
    )


def generate_readme_llm_response(
    provider: str,
    model: str,
    temperature: float,
    context: str,
) -> str:
    """Generate README Markdown with the configured LLM provider."""
    return _clean_readme_text(
        generate_llm_text(
            provider=provider,
            model=model,
            temperature=temperature,
            system_prompt=README_SYSTEM_PROMPT,
            user_prompt=context,
            request_label="README",
        )
    )


def detect_readme_sections(readme_content: str, template: str) -> list[str]:
    """Return normalized README sections present in the generated Markdown."""
    headings = [
        line.lstrip("#").strip().lower()
        for line in readme_content.splitlines()
        if line.startswith("## ")
    ]
    section_map = {
        "overview": ["overview", "about", "introduction"],
        "features": ["features"],
        "tech_stack": ["tech stack", "technology stack"],
        "project_structure": ["project structure", "structure"],
        "installation": ["installation", "install"],
        "configuration": ["configuration", "environment"],
        "usage": ["running the project", "usage", "quick start"],
        "api": ["api endpoints", "api documentation", "api"],
        "database": ["database", "data storage"],
        "architecture": ["architecture"],
        "contributing": ["contributing"],
    }
    sections = []

    for normalized_name, possible_headings in section_map.items():
        if any(any(possible in heading for possible in possible_headings) for heading in headings):
            sections.append(normalized_name)

    if not sections:
        if template == "quick_start":
            return ["overview", "installation", "configuration", "usage"]

        if template == "api_documentation":
            return ["overview", "api", "configuration", "architecture"]

        return [
            "overview",
            "features",
            "tech_stack",
            "installation",
            "usage",
            "api",
            "architecture",
        ]

    return sections


def _includes_setup_content(readme_content: str, sections: list[str]) -> bool:
    setup_headings = [
        "Installation",
        "Running the Project",
        "Setup",
        "Quick Start",
        "Deployment",
        "Usage",
    ]

    return any(section in sections for section in {"installation", "usage"}) or any(
        _has_section(readme_content, heading) for heading in setup_headings
    )


def markdown_to_basic_html(markdown_text: str) -> str:
    """Convert README Markdown into a small standalone HTML document."""
    body_lines = []
    in_code_block = False
    code_lines = []
    list_open = False

    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()

        if line.startswith("```"):
            if in_code_block:
                body_lines.append(
                    "<pre><code>"
                    + html.escape("\n".join(code_lines))
                    + "</code></pre>"
                )
                code_lines = []
                in_code_block = False
            else:
                if list_open:
                    body_lines.append("</ul>")
                    list_open = False
                in_code_block = True
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        if line.startswith("#"):
            if list_open:
                body_lines.append("</ul>")
                list_open = False
            level = min(len(line) - len(line.lstrip("#")), 6)
            text = html.escape(line.lstrip("#").strip())
            body_lines.append(f"<h{level}>{text}</h{level}>")
        elif line.startswith("- "):
            if not list_open:
                body_lines.append("<ul>")
                list_open = True
            body_lines.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            if list_open:
                body_lines.append("</ul>")
                list_open = False
            body_lines.append(f"<p>{html.escape(line)}</p>")
        elif list_open:
            body_lines.append("</ul>")
            list_open = False

    if in_code_block:
        body_lines.append(
            "<pre><code>"
            + html.escape("\n".join(code_lines))
            + "</code></pre>"
        )

    if list_open:
        body_lines.append("</ul>")

    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            "<title>Generated README</title>",
            "<style>body{font-family:Arial,sans-serif;line-height:1.6;max-width:920px;margin:40px auto;padding:0 20px;color:#172033}pre{background:#f6f8fa;padding:16px;overflow:auto;border-radius:6px}code{font-family:SFMono-Regular,Consolas,monospace}</style>",
            "</head>",
            "<body>",
            *body_lines,
            "</body>",
            "</html>",
        ]
    )


def _load_indexed_chunks(repo_name: str) -> list[dict[str, Any]]:
    try:
        from app.services.vector_store import VectorStoreError, get_all_chunks

        return get_all_chunks(repo_name)
    except VectorStoreError as error:
        raise ReadmeNotIndexedError(
            f"Repository '{repo_name}' has not been indexed yet."
        ) from error


def _load_architecture_summary(repo_name: str) -> dict[str, Any]:
    try:
        return generate_architecture_summary(repo_name=repo_name)
    except ArchitectureNotIndexedError as error:
        raise ReadmeNotIndexedError(str(error)) from error
    except ArchitectureServiceError:
        raise


def _generate_openai_readme(model: str, temperature: float, context: str) -> str:
    import os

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
                {"role": "system", "content": README_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
        )
        readme_content = response.choices[0].message.content
    except Exception as error:
        raise LLMAPIError(
            "OpenAI README request failed. Check API key, model, and network access."
        ) from error

    return _clean_readme_text(readme_content)


def _generate_gemini_readme(model: str, temperature: float, context: str) -> str:
    import os

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("GEMINI_API_KEY is required when using Gemini.")

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(model_name=model)
        response = gemini_model.generate_content(
            "\n\n".join([README_SYSTEM_PROMPT, context]),
            generation_config={"temperature": temperature},
        )
        readme_content = response.text
    except Exception as error:
        raise LLMAPIError(
            "Gemini README request failed. Check API key, model, and network access."
        ) from error

    return _clean_readme_text(readme_content)


def _get_cached_readme(repo_name: str) -> dict[str, Any] | None:
    for (cached_repo_name, _template), readme_result in _README_CACHE.items():
        if cached_repo_name == repo_name:
            return readme_result

    return None


def _get_repo_path(repo_name: str) -> Path:
    repo_path = (REPOS_DIR / _clean_repo_name(repo_name)).resolve()
    repos_dir = REPOS_DIR.resolve()

    try:
        repo_path.relative_to(repos_dir)
    except ValueError as error:
        raise ReadmeServiceError("Repository name is not safe to use.") from error

    if not repo_path.is_dir():
        raise ReadmeServiceError(f"Repository '{repo_name}' was not found.")

    return repo_path


def _clean_repo_name(repo_name: str) -> str:
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise ReadmeServiceError("Repository name is required.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise ReadmeServiceError("Repository name must not contain path separators.")

    return cleaned_repo_name


def _clean_template(template: str) -> str:
    cleaned_template = template.strip().lower().replace("-", "_").replace(" ", "_")

    if cleaned_template not in SUPPORTED_TEMPLATES:
        raise ReadmeServiceError(
            "template must be one of: comprehensive, quick_start, api_documentation."
        )

    return cleaned_template


def _template_guidance(template: str) -> str:
    if template == "quick_start":
        return (
            "Template guidance: keep the README short and focused on installation, "
            "configuration, and running the project. Include only essential architecture notes."
        )

    if template == "api_documentation":
        return (
            "Template guidance: focus on REST/API endpoints, request/response behavior, "
            "authentication, configuration, and backend architecture."
        )

    return (
        "Template guidance: include all requested sections with enough detail for a new "
        "developer to set up and understand the project."
    )


def _select_context_chunks(chunks: list[dict], key_files: list[str]) -> list[dict]:
    key_file_set = set(key_files)
    prioritized = [chunk for chunk in chunks if chunk.get("file_path") in key_file_set]
    package_files = [
        chunk
        for chunk in chunks
        if Path(chunk.get("file_path", "")).name.lower()
        in {
            "package.json",
            "requirements.txt",
            "pyproject.toml",
            "pom.xml",
            "dockerfile",
            "docker-compose.yml",
            ".env.example",
        }
    ]
    remaining = [
        chunk
        for chunk in chunks
        if chunk not in prioritized and chunk not in package_files
    ]

    return (prioritized + package_files + remaining)[:MAX_CONTEXT_CHUNKS]


def _parse_requirements_txt(content: str) -> list[str]:
    dependencies = []

    for line in content.splitlines():
        cleaned_line = line.strip()

        if not cleaned_line or cleaned_line.startswith("#") or cleaned_line.startswith("-"):
            continue

        dependency = re.split(r"[<>=~!;\[]", cleaned_line, maxsplit=1)[0].strip()

        if dependency:
            dependencies.append(dependency)

    return dependencies


def _parse_package_json(content: str) -> dict[str, list[str]]:
    try:
        package_data = json.loads(content)
    except json.JSONDecodeError:
        return {}

    dependency_groups = {}

    for group_name in ["dependencies", "devDependencies", "peerDependencies"]:
        group = package_data.get(group_name, {})

        if isinstance(group, dict):
            dependency_groups[group_name] = sorted(group)

    scripts = package_data.get("scripts", {})

    if isinstance(scripts, dict):
        dependency_groups["scripts"] = sorted(scripts)

    return dependency_groups


def _parse_pyproject_dependencies(content: str) -> list[str]:
    dependencies = []
    in_dependencies = False

    for line in content.splitlines():
        stripped = line.strip()

        if stripped.startswith("dependencies"):
            in_dependencies = True
            continue

        if in_dependencies and stripped.startswith("["):
            in_dependencies = False

        match = re.search(r"['\"]([A-Za-z0-9_.-]+)", stripped)

        if in_dependencies and match:
            dependencies.append(match.group(1))

    return dependencies


def _parse_pom_dependencies(content: str) -> list[str]:
    artifact_ids = re.findall(r"<artifactId>([^<]+)</artifactId>", content)
    return [artifact_id for artifact_id in artifact_ids if artifact_id]


def _parse_gradle_dependencies(content: str) -> list[str]:
    dependencies = []

    for match in re.finditer(r"['\"]([A-Za-z0-9_.-]+):([A-Za-z0-9_.-]+):", content):
        dependencies.append(match.group(2))

    return dependencies


def _route_description(method: str, route_path: str) -> str:
    path_words = route_path.strip("/").replace("-", " ").replace("_", " ")

    if not path_words:
        path_words = "root endpoint"

    return f"{method} endpoint for {path_words}."


def _looks_like_env_var(candidate: str, file_path: str) -> bool:
    if len(candidate) < 3:
        return False

    if candidate in {"GET", "POST", "PUT", "PATCH", "DELETE", "TRUE", "FALSE", "NONE", "NULL"}:
        return False

    if file_path.endswith(".md") and "=" not in candidate:
        return False

    return candidate.upper() == candidate


def _has_section(readme_content: str, heading_text: str) -> bool:
    heading_text = heading_text.lower()

    return any(
        line.startswith("#") and heading_text in line.lower()
        for line in readme_content.splitlines()
    )


def _clean_readme_text(readme_content: str | None) -> str:
    if not readme_content or not readme_content.strip():
        raise LLMAPIError("The LLM returned an empty README.")

    cleaned_readme = readme_content.strip()

    if not cleaned_readme.startswith("# "):
        cleaned_readme = "# Generated README\n\n" + cleaned_readme

    return cleaned_readme
