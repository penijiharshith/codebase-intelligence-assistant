import json
import logging
import os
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
    generate_architecture_summary,
)
from app.services.chat_service import (
    LLMAPIError,
    LLMConfigurationError,
    get_llm_settings,
)


logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPOS_DIR = BACKEND_DIR / "repos"
MAX_CONTEXT_CHUNKS = 35
MAX_CHUNK_CHARS = 1500
_SETUP_GUIDE_CACHE: dict[str, dict[str, Any]] = {}

SETUP_GUIDE_SYSTEM_PROMPT = """
You create beginner-friendly setup guides from codebase analysis.
Return only valid JSON. Do not include Markdown fences or prose outside JSON.
Use clear commands, realistic placeholders, and practical troubleshooting notes.
Never reveal real secret values from .env files; use safe placeholder examples instead.
""".strip()

SETUP_GUIDE_USER_PROMPT = """
Create a step-by-step setup guide for this project.

Include sections:
1. Prerequisites (Node.js, Python version, etc.)
2. Clone and Navigate
3. Install Dependencies
   - Backend: pip install -r requirements.txt (or npm install)
   - Frontend: npm install (if React/Next.js)
4. Environment Setup
   - List all required .env variables with explanations
   - Show example .env content
5. Database Setup (if applicable)
   - Migrations
   - Seed data
6. External Services (if needed)
   - API keys, services to set up
7. Run the Project
   - Backend startup command
   - Frontend startup command
   - Concurrent startup instructions
8. Verify Installation
   - Test endpoints or features
9. Troubleshooting
   - Common issues and solutions
10. Development Tools
    - Recommended IDEs, extensions, debugging tools

Keep it beginner-friendly with clear commands and examples.
Format as structured JSON with this shape:
{
  "setup_guide": "Markdown guide",
  "sections": {
    "prerequisites": {"items": [], "estimated_time": "5 mins"},
    "installation": {"steps": []},
    "environment": {"variables": []},
    "running": {"backend": "", "frontend": "", "concurrent": ""},
    "verification": {"steps": []},
    "troubleshooting": {"issues": []}
  },
  "total_estimated_time": "30 mins",
  "difficulty": "beginner"
}
""".strip()


class SetupGuideServiceError(Exception):
    """Raised when setup guide generation cannot be completed."""


class SetupGuideNotIndexedError(SetupGuideServiceError):
    """Raised when a repository has no indexed chunks to describe."""


def generate_setup_guide(
    repo_name: str,
    cache_setup_guide: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    """Generate a step-by-step setup guide for an indexed repository."""
    cleaned_repo_name = _clean_repo_name(repo_name)

    if cache_setup_guide and not refresh and cleaned_repo_name in _SETUP_GUIDE_CACHE:
        cached_result = dict(_SETUP_GUIDE_CACHE[cleaned_repo_name])
        cached_result["cache_status"] = "hit"
        return cached_result

    chunks = _load_indexed_chunks(cleaned_repo_name)

    if not chunks:
        raise SetupGuideNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        )

    repo_path = _get_repo_path(cleaned_repo_name)
    logger.info("Generating setup guide for repo '%s'.", cleaned_repo_name)

    architecture = _load_architecture_summary(cleaned_repo_name)
    prerequisites = _merge_prerequisites(
        extract_prerequisites(chunks),
        extract_version_file_prerequisites(repo_path),
    )
    dependencies = extract_dependencies_from_setup_files(repo_path)
    env_vars = _merge_env_vars(
        extract_required_env_vars(chunks),
        extract_env_vars_from_files(repo_path),
    )
    startup_commands = detect_startup_commands(cleaned_repo_name)
    setup_files = parse_setup_files(cleaned_repo_name)
    docker_setup = generate_docker_setup(cleaned_repo_name)
    external_services = detect_external_services(chunks)
    database_setup = detect_database_setup(chunks, architecture)
    detected_stack = {
        "frontend": detect_framework(chunks, "frontend"),
        "backend": detect_framework(chunks, "backend"),
        "database": detect_database(chunks),
        "api_style": detect_api_style(chunks),
        "auth": detect_auth_method(chunks),
    }
    repo_info = {
        "prerequisites": prerequisites,
        "dependencies": dependencies,
        "env_vars": env_vars,
        "startup_commands": startup_commands,
        "setup_files": setup_files,
        "docker_setup": docker_setup,
        "external_services": external_services,
        "database_setup": database_setup,
        "detected_stack": detected_stack,
    }
    total_minutes = estimate_setup_time(repo_info)
    defaults = build_default_setup_sections(
        repo_name=cleaned_repo_name,
        repo_info=repo_info,
        total_minutes=total_minutes,
    )
    context = build_setup_guide_context(
        repo_name=cleaned_repo_name,
        chunks=chunks,
        architecture=architecture,
        repo_info=repo_info,
        defaults=defaults,
    )
    provider, model, temperature = get_llm_settings()
    raw_response = generate_setup_guide_llm_response(
        provider=provider,
        model=model,
        temperature=temperature,
        context=context,
    )
    guide = normalize_setup_guide_response(
        raw_response=raw_response,
        defaults=defaults,
        repo_name=cleaned_repo_name,
        cache_status="refreshed" if refresh else "generated",
    )

    if cache_setup_guide:
        _SETUP_GUIDE_CACHE[cleaned_repo_name] = guide

    return guide


def extract_prerequisites(chunks: list[dict]) -> list[dict[str, str]]:
    """Detect required runtimes and tools from indexed project files."""
    prerequisites: list[dict[str, str]] = []
    text = _joined_text(chunks)
    paths = {chunk.get("file_path", "").lower() for chunk in chunks}

    if "package.json" in " ".join(paths) or any(token in text for token in ["react", "next", "vite"]):
        prerequisites.append(
            {
                "name": "Node.js",
                "version": "18+",
                "description": "Required for JavaScript frontend tooling and npm scripts.",
                "install_url": "https://nodejs.org/",
            }
        )

    if "requirements.txt" in " ".join(paths) or "pyproject.toml" in " ".join(paths):
        prerequisites.append(
            {
                "name": "Python",
                "version": "3.10+",
                "description": "Required for Python backend services and virtual environments.",
                "install_url": "https://www.python.org/downloads/",
            }
        )

    if any("docker" in path for path in paths):
        prerequisites.append(
            {
                "name": "Docker",
                "version": "latest stable",
                "description": "Useful for containerized local setup.",
                "install_url": "https://www.docker.com/products/docker-desktop/",
            }
        )

    if any("git" in token for token in paths) or chunks:
        prerequisites.append(
            {
                "name": "Git",
                "version": "latest stable",
                "description": "Used to clone and manage the repository.",
                "install_url": "https://git-scm.com/downloads",
            }
        )

    return _dedupe_dicts(prerequisites, "name")


def detect_startup_commands(repo_name: str) -> dict[str, Any]:
    """Find startup commands from package scripts, Docker files, Makefile, and app files."""
    repo_path = _get_repo_path(repo_name)
    commands: dict[str, Any] = {
        "backend": "",
        "frontend": "",
        "concurrent": "",
        "docker": "",
        "make": [],
        "package_scripts": {},
    }

    package_scripts = _read_package_scripts(repo_path)
    commands["package_scripts"] = package_scripts

    if (repo_path / "backend" / "app" / "main.py").exists():
        commands["backend"] = "cd backend && uvicorn app.main:app --reload"
    elif (repo_path / "app" / "main.py").exists():
        commands["backend"] = "uvicorn app.main:app --reload"
    elif (repo_path / "manage.py").exists():
        commands["backend"] = "python manage.py runserver"

    if (repo_path / "frontend" / "package.json").exists():
        frontend_scripts = package_scripts.get("frontend/package.json", {})
        if "dev" in frontend_scripts:
            commands["frontend"] = "cd frontend && npm run dev"
        elif "start" in frontend_scripts:
            commands["frontend"] = "cd frontend && npm start"
    elif (repo_path / "package.json").exists():
        root_scripts = package_scripts.get("package.json", {})
        if "dev" in root_scripts:
            commands["frontend"] = "npm run dev"
        elif "start" in root_scripts:
            commands["frontend"] = "npm start"

    if (repo_path / "frontend" / "app.py").exists():
        commands["frontend"] = "streamlit run frontend/app.py"
    elif (repo_path / "app.py").exists() and not commands["backend"]:
        commands["backend"] = "streamlit run app.py"

    if (repo_path / "docker-compose.yml").exists() or (repo_path / "docker-compose.yaml").exists():
        commands["docker"] = "docker compose up --build"
    elif (repo_path / "Dockerfile").exists():
        commands["docker"] = "docker build -t app . && docker run -p 8000:8000 app"

    makefile = repo_path / "Makefile"
    if makefile.exists():
        commands["make"] = _extract_make_targets(makefile)

    if commands["backend"] and commands["frontend"]:
        commands["concurrent"] = (
            f"concurrently '{commands['backend']}' '{commands['frontend']}'"
        )

    return commands


def extract_required_env_vars(chunks: list[dict]) -> list[dict[str, Any]]:
    """Find environment variables referenced by code and env-like indexed files."""
    env_vars: dict[str, dict[str, Any]] = {}
    patterns = [
        re.compile(r"\bos\.getenv\(\s*['\"]([A-Z0-9_]+)['\"]"),
        re.compile(r"\bos\.environ\.get\(\s*['\"]([A-Z0-9_]+)['\"]"),
        re.compile(r"\bos\.environ\[\s*['\"]([A-Z0-9_]+)['\"]\s*\]"),
        re.compile(r"\bprocess\.env\.([A-Z0-9_]+)"),
        re.compile(r"\bimport\.meta\.env\.([A-Z0-9_]+)"),
        re.compile(r"^([A-Z][A-Z0-9_]{2,})\s*="),
    ]

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        content = chunk.get("content", "")

        for line in content.splitlines():
            for pattern in patterns:
                match = pattern.search(line.strip())

                if not match:
                    continue

                name = match.group(1)
                env_vars[name] = {
                    "name": name,
                    "example": _example_for_env_var(name),
                    "description": _describe_env_var(name),
                    "required": True,
                    "source": file_path,
                }

    return sorted(env_vars.values(), key=lambda item: item["name"])


def estimate_setup_time(repo_info: dict) -> int:
    """Estimate setup time in minutes based on project complexity."""
    minutes = 10
    dependencies = repo_info.get("dependencies", {})
    env_vars = repo_info.get("env_vars", [])
    external_services = repo_info.get("external_services", [])
    database_setup = repo_info.get("database_setup", {})

    if dependencies.get("python"):
        minutes += 5

    if dependencies.get("node"):
        minutes += 5

    if env_vars:
        minutes += min(10, len(env_vars) * 2)

    if external_services:
        minutes += min(15, len(external_services) * 5)

    if database_setup.get("type") != "Unknown":
        minutes += 10

    if repo_info.get("startup_commands", {}).get("docker"):
        minutes = max(minutes, 20)

    return min(minutes, 60)


def generate_docker_setup(repo_name: str) -> str:
    """Create Docker setup instructions if Docker files are present."""
    repo_path = _get_repo_path(repo_name)
    dockerfile = repo_path / "Dockerfile"
    compose_yml = repo_path / "docker-compose.yml"
    compose_yaml = repo_path / "docker-compose.yaml"

    if compose_yml.exists() or compose_yaml.exists():
        return "\n".join(
            [
                "Docker Compose setup is available.",
                "```bash",
                "docker compose up --build",
                "```",
            ]
        )

    if dockerfile.exists():
        return "\n".join(
            [
                "Dockerfile setup is available.",
                "```bash",
                "docker build -t project-app .",
                "docker run -p 8000:8000 project-app",
                "```",
            ]
        )

    return ""


def parse_setup_files(repo_name: str) -> dict[str, Any]:
    """Parse setup-related files for scripts and tooling hints."""
    repo_path = _get_repo_path(repo_name)

    return {
        "dockerfile": (repo_path / "Dockerfile").exists(),
        "docker_compose": (repo_path / "docker-compose.yml").exists()
        or (repo_path / "docker-compose.yaml").exists(),
        "make_targets": _extract_make_targets(repo_path / "Makefile")
        if (repo_path / "Makefile").exists()
        else [],
        "package_scripts": _read_package_scripts(repo_path),
        "setup_py": (repo_path / "setup.py").exists(),
        "pyproject": (repo_path / "pyproject.toml").exists(),
    }


def build_default_setup_sections(
    repo_name: str,
    repo_info: dict[str, Any],
    total_minutes: int,
) -> dict[str, Any]:
    """Build deterministic setup sections that the LLM can refine."""
    startup_commands = repo_info["startup_commands"]
    dependencies = repo_info["dependencies"]
    env_vars = repo_info["env_vars"]
    prerequisites = repo_info["prerequisites"]
    installation_steps = [
        {
            "number": 1,
            "title": "Clone repository",
            "command": f"git clone <repo-url> && cd {repo_name}",
            "description": "Clone the repository and move into the project folder.",
        }
    ]
    step_number = 2

    if dependencies.get("python"):
        installation_steps.append(
            {
                "number": step_number,
                "title": "Install Python dependencies",
                "command": _python_install_command(repo_name),
                "description": "Create a virtual environment first if this is a local setup.",
            }
        )
        step_number += 1

    if dependencies.get("node"):
        installation_steps.append(
            {
                "number": step_number,
                "title": "Install Node dependencies",
                "command": _node_install_command(repo_name),
                "description": "Install JavaScript dependencies for the frontend or Node app.",
            }
        )

    verification_steps = []

    if startup_commands.get("backend"):
        verification_steps.append(
            {
                "check": "Backend health",
                "url": "http://localhost:8000/health",
                "description": "Open the health endpoint or call it with curl.",
            }
        )

    if startup_commands.get("frontend"):
        verification_steps.append(
            {
                "check": "Frontend loads",
                "url": "http://localhost:8501",
                "description": "Open the local frontend URL and confirm the UI renders.",
            }
        )

    return {
        "prerequisites": {
            "items": prerequisites,
            "estimated_time": "5 mins",
        },
        "installation": {
            "steps": installation_steps,
            "estimated_time": "10 mins",
        },
        "environment": {
            "variables": env_vars,
            "example_env": build_example_env(env_vars),
            "estimated_time": f"{min(10, max(5, len(env_vars) * 2))} mins",
        },
        "database": repo_info["database_setup"],
        "external_services": {
            "items": repo_info["external_services"],
        },
        "docker": {
            "instructions": repo_info["docker_setup"],
        },
        "running": {
            "backend": startup_commands.get("backend", ""),
            "frontend": startup_commands.get("frontend", ""),
            "concurrent": startup_commands.get("concurrent", ""),
            "docker": startup_commands.get("docker", ""),
        },
        "verification": {
            "steps": verification_steps
            or [
                {
                    "check": "Application starts",
                    "url": "",
                    "description": "Run the available startup command and watch for errors.",
                }
            ]
        },
        "troubleshooting": {
            "issues": [
                {
                    "problem": "Dependency installation fails",
                    "solution": "Confirm your Python/Node version and retry in a clean virtual environment.",
                },
                {
                    "problem": "Environment variables are missing",
                    "solution": "Create a .env file from the example values and restart the app.",
                },
                {
                    "problem": "Port already in use",
                    "solution": "Stop the existing process or change the application port.",
                },
            ]
        },
        "development_tools": {
            "items": ["VS Code", "Git", "Docker Desktop"],
        },
        "total_estimated_minutes": total_minutes,
    }


def build_setup_guide_context(
    repo_name: str,
    chunks: list[dict],
    architecture: dict[str, Any],
    repo_info: dict[str, Any],
    defaults: dict[str, Any],
) -> str:
    """Build a bounded setup guide prompt context."""
    selected_chunks = select_setup_context_chunks(chunks)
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
            SETUP_GUIDE_USER_PROMPT,
            f"Repository name: {repo_name}",
            "Architecture summary:",
            architecture.get("architecture", ""),
            "Detected setup information:",
            json.dumps(repo_info, indent=2),
            "Default structured sections:",
            json.dumps(defaults, indent=2),
            "Representative setup-related chunks:",
            "\n\n---\n\n".join(chunk_context),
        ]
    )


def generate_setup_guide_llm_response(
    provider: str,
    model: str,
    temperature: float,
    context: str,
) -> dict[str, Any]:
    """Ask the configured LLM for structured setup guide JSON."""
    if provider == "openai":
        response_text = _generate_openai_setup_guide(model, temperature, context)
    elif provider == "gemini":
        response_text = _generate_gemini_setup_guide(model, temperature, context)
    else:
        raise LLMConfigurationError("LLM_PROVIDER must be either 'openai' or 'gemini'.")

    return parse_setup_json(response_text)


def normalize_setup_guide_response(
    raw_response: dict[str, Any],
    defaults: dict[str, Any],
    repo_name: str,
    cache_status: str,
) -> dict[str, Any]:
    """Normalize the LLM response into the API contract."""
    sections = raw_response.get("sections")

    if not isinstance(sections, dict):
        sections = defaults
    else:
        sections = merge_section_defaults(sections, defaults)

    setup_guide = raw_response.get("setup_guide")

    if not isinstance(setup_guide, str) or not setup_guide.strip():
        setup_guide = setup_sections_to_markdown(repo_name, sections)

    total_time = raw_response.get("total_estimated_time")

    if not isinstance(total_time, str) or not total_time.strip():
        total_time = f"{defaults.get('total_estimated_minutes', 30)} mins"

    difficulty = str(raw_response.get("difficulty", "beginner")).strip().lower()

    if difficulty not in {"beginner", "intermediate", "advanced"}:
        difficulty = "beginner"

    return {
        "repo_name": repo_name,
        "setup_guide": setup_guide.strip(),
        "sections": sections,
        "total_estimated_time": total_time,
        "difficulty": difficulty,
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
        "cache_status": cache_status,
    }


def get_cached_setup_summary(repo_name: str) -> dict[str, bool]:
    """Return whether a setup guide is cached for a repository."""
    return {"setup_guide_available": repo_name.strip() in _SETUP_GUIDE_CACHE}


def clear_setup_cache(repo_name: str) -> None:
    """Remove cached setup guide for a repository."""
    _SETUP_GUIDE_CACHE.pop(repo_name.strip(), None)


def parse_setup_json(response_text: str) -> dict[str, Any]:
    """Parse JSON from the LLM, tolerating fenced or wrapped JSON."""
    cleaned_text = response_text.strip()
    fenced_match = re.search(
        r"```(?:json)?\s*(.*?)```",
        cleaned_text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    if fenced_match:
        cleaned_text = fenced_match.group(1).strip()

    try:
        parsed = json.loads(cleaned_text)
    except json.JSONDecodeError:
        first_brace = cleaned_text.find("{")
        last_brace = cleaned_text.rfind("}")

        if first_brace == -1 or last_brace == -1 or last_brace <= first_brace:
            raise LLMAPIError("The LLM returned invalid setup guide JSON.")

        try:
            parsed = json.loads(cleaned_text[first_brace : last_brace + 1])
        except json.JSONDecodeError as error:
            raise LLMAPIError("The LLM returned invalid setup guide JSON.") from error

    if not isinstance(parsed, dict):
        raise LLMAPIError("The setup guide response must be a JSON object.")

    return parsed


def select_setup_context_chunks(chunks: list[dict]) -> list[dict]:
    """Prioritize files that usually explain setup and runtime behavior."""
    tokens = [
        "readme",
        "package.json",
        "requirements",
        "docker",
        "compose",
        "makefile",
        "main.py",
        "app.py",
        "config",
        ".env",
    ]
    prioritized = []
    remaining = []

    for chunk in chunks:
        file_path = chunk.get("file_path", "").lower()

        if any(token in file_path for token in tokens):
            prioritized.append(chunk)
        else:
            remaining.append(chunk)

    return (prioritized + remaining)[:MAX_CONTEXT_CHUNKS]


def extract_dependencies_from_setup_files(repo_path: Path) -> dict[str, Any]:
    """Parse dependency files from the actual repository checkout."""
    dependencies: dict[str, Any] = {"python": [], "node": {}, "java": []}

    for requirements_path in repo_path.rglob("requirements.txt"):
        dependencies["python"].extend(_parse_requirements(requirements_path))

    for package_path in repo_path.rglob("package.json"):
        relative_path = str(package_path.relative_to(repo_path))
        dependencies["node"][relative_path] = _parse_package_json(package_path)

    pom_path = repo_path / "pom.xml"
    if pom_path.exists():
        dependencies["java"].extend(_parse_pom(pom_path))

    dependencies["python"] = sorted(set(dependencies["python"]))
    dependencies["java"] = sorted(set(dependencies["java"]))

    return dependencies


def extract_env_vars_from_files(repo_path: Path) -> list[dict[str, Any]]:
    """Read env-like files and return sanitized variable metadata."""
    env_vars: dict[str, dict[str, Any]] = {}

    for env_path in list(repo_path.rglob(".env*")):
        if any(part in {"node_modules", ".git", "venv", "__pycache__"} for part in env_path.parts):
            continue

        try:
            lines = env_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        for line in lines:
            stripped_line = line.strip()

            if not stripped_line or stripped_line.startswith("#") or "=" not in stripped_line:
                continue

            name = stripped_line.split("=", 1)[0].strip()

            if not re.match(r"^[A-Z][A-Z0-9_]{2,}$", name):
                continue

            env_vars[name] = {
                "name": name,
                "example": _example_for_env_var(name),
                "description": _describe_env_var(name),
                "required": True,
                "source": str(env_path.relative_to(repo_path)),
            }

    return sorted(env_vars.values(), key=lambda item: item["name"])


def extract_version_file_prerequisites(repo_path: Path) -> list[dict[str, str]]:
    """Read .node-version and .python-version when they exist."""
    prerequisites = []
    version_files = [
        (".node-version", "Node.js", "https://nodejs.org/"),
        (".nvmrc", "Node.js", "https://nodejs.org/"),
        (".python-version", "Python", "https://www.python.org/downloads/"),
    ]

    for file_name, tool_name, install_url in version_files:
        version_path = repo_path / file_name

        if not version_path.exists():
            continue

        version = version_path.read_text(encoding="utf-8", errors="ignore").strip()

        if version:
            prerequisites.append(
                {
                    "name": tool_name,
                    "version": version,
                    "description": f"Version pinned by {file_name}.",
                    "install_url": install_url,
                }
            )

    return prerequisites


def detect_external_services(chunks: list[dict]) -> list[dict[str, str]]:
    """Detect likely external services needed for local setup."""
    text = _joined_text(chunks)
    service_patterns = {
        "Redis": ["redis", "redis_url"],
        "Kafka": ["kafka", "bootstrap_servers"],
        "PostgreSQL": ["postgres", "postgresql", "psycopg"],
        "MongoDB": ["mongodb", "mongoose", "pymongo"],
        "Firebase": ["firebase", "firestore"],
        "OpenAI": ["openai_api_key", "openai"],
        "Gemini": ["gemini_api_key", "google.generativeai"],
    }
    services = []

    for service_name, tokens in service_patterns.items():
        if any(token in text for token in tokens):
            services.append(
                {
                    "name": service_name,
                    "description": f"{service_name} appears in the codebase and may require local credentials or a running service.",
                }
            )

    return services


def detect_database_setup(chunks: list[dict], architecture: dict[str, Any]) -> dict[str, Any]:
    """Build a database setup summary from architecture and code signals."""
    database_type = architecture.get("database", {}).get("type") or detect_database(chunks)
    text = _joined_text(chunks)
    migrations = []

    if "alembic" in text:
        migrations.append("alembic upgrade head")

    if "prisma" in text:
        migrations.append("npx prisma migrate dev")

    if "manage.py" in text and "migrate" in text:
        migrations.append("python manage.py migrate")

    return {
        "type": database_type or "Unknown",
        "migrations": migrations,
        "seed_data": "No seed command detected.",
        "description": (
            "No database setup was clearly detected."
            if database_type == "Unknown"
            else f"{database_type} appears to be the primary data store."
        ),
    }


def build_example_env(env_vars: list[dict[str, Any]]) -> str:
    """Create sanitized .env example content."""
    return "\n".join(
        f"{env_var['name']}={env_var.get('example') or _example_for_env_var(env_var['name'])}"
        for env_var in env_vars
    )


def merge_section_defaults(sections: dict[str, Any], defaults: dict[str, Any]) -> dict[str, Any]:
    """Fill missing section keys from deterministic defaults."""
    merged = dict(defaults)

    for key, value in sections.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            next_value = dict(merged[key])
            next_value.update(value)
            merged[key] = next_value
        else:
            merged[key] = value

    return merged


def setup_sections_to_markdown(repo_name: str, sections: dict[str, Any]) -> str:
    """Create a Markdown guide from structured sections."""
    lines = [
        f"# {repo_name} Setup Guide",
        "",
        "## Prerequisites",
    ]

    for item in sections.get("prerequisites", {}).get("items", []):
        name = item.get("name", "Tool") if isinstance(item, dict) else str(item)
        version = item.get("version", "") if isinstance(item, dict) else ""
        lines.append(f"- {name} {version}".strip())

    lines.extend(["", "## Installation"])

    for step in sections.get("installation", {}).get("steps", []):
        lines.append(f"{step.get('number', 1)}. {step.get('title', 'Setup step')}")
        command = step.get("command")

        if command:
            lines.extend(["", "```bash", command, "```", ""])

    lines.extend(["", "## Environment"])
    example_env = sections.get("environment", {}).get("example_env", "")

    if example_env:
        lines.extend(["```env", example_env, "```"])
    else:
        lines.append("No required environment variables were detected.")

    lines.extend(["", "## Running"])

    for label in ["backend", "frontend", "concurrent", "docker"]:
        command = sections.get("running", {}).get(label)

        if command:
            lines.extend([f"### {label.title()}", "```bash", command, "```"])

    lines.extend(["", "## Verification"])

    for step in sections.get("verification", {}).get("steps", []):
        lines.append(f"- {step.get('check', 'Verification check')}: {step.get('description', '')}")

    return "\n".join(lines)


def _load_indexed_chunks(repo_name: str) -> list[dict[str, Any]]:
    try:
        from app.services.vector_store import VectorStoreError, get_all_chunks

        return get_all_chunks(repo_name)
    except VectorStoreError as error:
        raise SetupGuideNotIndexedError(
            f"Repository '{repo_name}' has not been indexed yet."
        ) from error


def _load_architecture_summary(repo_name: str) -> dict[str, Any]:
    try:
        return generate_architecture_summary(repo_name=repo_name)
    except ArchitectureNotIndexedError as error:
        raise SetupGuideNotIndexedError(str(error)) from error
    except ArchitectureServiceError:
        raise


def _generate_openai_setup_guide(model: str, temperature: float, context: str) -> str:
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
                {"role": "system", "content": SETUP_GUIDE_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
            response_format={"type": "json_object"},
        )
        response_text = response.choices[0].message.content
    except Exception as error:
        raise LLMAPIError(
            "OpenAI setup guide request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _generate_gemini_setup_guide(model: str, temperature: float, context: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("GEMINI_API_KEY is required when using Gemini.")

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(model_name=model)
        response = gemini_model.generate_content(
            "\n\n".join([SETUP_GUIDE_SYSTEM_PROMPT, context]),
            generation_config={"temperature": temperature},
        )
        response_text = response.text
    except Exception as error:
        raise LLMAPIError(
            "Gemini setup guide request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _read_package_scripts(repo_path: Path) -> dict[str, dict[str, str]]:
    scripts_by_file = {}

    for package_path in repo_path.rglob("package.json"):
        if "node_modules" in package_path.parts:
            continue

        try:
            package_data = json.loads(package_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        scripts = package_data.get("scripts", {})

        if isinstance(scripts, dict):
            scripts_by_file[str(package_path.relative_to(repo_path))] = {
                str(name): str(command)
                for name, command in scripts.items()
            }

    return scripts_by_file


def _extract_make_targets(makefile: Path) -> list[str]:
    try:
        content = makefile.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    targets = []

    for line in content.splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+):", line)

        if match and not match.group(1).startswith("."):
            targets.append(match.group(1))

    return sorted(set(targets))


def _parse_requirements(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    dependencies = []

    for line in lines:
        stripped_line = line.strip()

        if not stripped_line or stripped_line.startswith("#") or stripped_line.startswith("-"):
            continue

        dependencies.append(re.split(r"[<>=~!;\[]", stripped_line, maxsplit=1)[0])

    return dependencies


def _parse_package_json(path: Path) -> dict[str, list[str]]:
    try:
        package_data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}

    parsed = {}

    for key in ["dependencies", "devDependencies", "peerDependencies", "scripts"]:
        value = package_data.get(key, {})

        if isinstance(value, dict):
            parsed[key] = sorted(value)

    return parsed


def _parse_pom(path: Path) -> list[str]:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    return sorted(set(re.findall(r"<artifactId>([^<]+)</artifactId>", content)))


def _python_install_command(repo_name: str) -> str:
    try:
        repo_path = _get_repo_path(repo_name)
    except SetupGuideServiceError:
        return "python -m venv venv && source venv/bin/activate && pip install -r requirements.txt"

    if (repo_path / "backend" / "requirements.txt").exists():
        return "cd backend && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt"

    if (repo_path / "pyproject.toml").exists():
        return "python -m venv venv && source venv/bin/activate && pip install -e ."

    return "python -m venv venv && source venv/bin/activate && pip install -r requirements.txt"


def _node_install_command(repo_name: str) -> str:
    try:
        repo_path = _get_repo_path(repo_name)
    except SetupGuideServiceError:
        return "npm install"

    if (repo_path / "frontend" / "package.json").exists():
        return "cd frontend && npm install"

    return "npm install"


def _merge_prerequisites(
    first_items: list[dict[str, str]],
    second_items: list[dict[str, str]],
) -> list[dict[str, str]]:
    merged = {item["name"]: item for item in first_items}

    for item in second_items:
        merged[item["name"]] = item

    return list(merged.values())


def _merge_env_vars(
    first_items: list[dict[str, Any]],
    second_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged = {item["name"]: item for item in first_items}

    for item in second_items:
        merged[item["name"]] = item

    return sorted(merged.values(), key=lambda item: item["name"])


def _dedupe_dicts(items: list[dict[str, str]], key: str) -> list[dict[str, str]]:
    deduped = {}

    for item in items:
        deduped[item[key]] = item

    return list(deduped.values())


def _example_for_env_var(name: str) -> str:
    lower_name = name.lower()

    if "database" in lower_name or "db" in lower_name:
        return "postgresql://user:password@localhost:5432/app"

    if "url" in lower_name:
        return "http://localhost:8000"

    if "key" in lower_name or "secret" in lower_name or "token" in lower_name:
        return "replace-with-your-secret"

    if "port" in lower_name:
        return "8000"

    return "replace-me"


def _describe_env_var(name: str) -> str:
    readable_name = name.replace("_", " ").title()
    lower_name = name.lower()

    if "database" in lower_name or "db" in lower_name:
        return f"{readable_name} connection string."

    if "key" in lower_name or "secret" in lower_name or "token" in lower_name:
        return f"{readable_name} used to authenticate with an external service."

    if "url" in lower_name:
        return f"{readable_name} endpoint URL."

    return f"{readable_name} configuration value."


def _joined_text(chunks: list[dict]) -> str:
    return "\n".join(
        (
            f"{chunk.get('file_path', '')}\n"
            f"{chunk.get('language', '')}\n"
            f"{chunk.get('content', '')}"
        ).lower()
        for chunk in chunks
    )


def _get_repo_path(repo_name: str) -> Path:
    repo_path = (REPOS_DIR / _clean_repo_name(repo_name)).resolve()
    repos_dir = REPOS_DIR.resolve()

    try:
        repo_path.relative_to(repos_dir)
    except ValueError as error:
        raise SetupGuideServiceError("Repository name is not safe to use.") from error

    if not repo_path.is_dir():
        raise SetupGuideServiceError(f"Repository '{repo_name}' was not found.")

    return repo_path


def _clean_repo_name(repo_name: str) -> str:
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise SetupGuideServiceError("Repository name is required.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise SetupGuideServiceError("Repository name must not contain path separators.")

    return cleaned_repo_name


def _clean_llm_text(response_text: str | None) -> str:
    if not response_text or not response_text.strip():
        raise LLMAPIError("The LLM returned an empty setup guide.")

    return response_text.strip()
