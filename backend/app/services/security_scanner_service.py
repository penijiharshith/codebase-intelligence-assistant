import json
import logging
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.services.chat_service import (
    LLMAPIError,
    LLMConfigurationError,
    get_llm_settings,
)
from app.utils.file_utils import should_ignore_directory


logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPOS_DIR = BACKEND_DIR / "repos"
MAX_CONTEXT_CHUNKS = 45
MAX_CHUNK_CHARS = 1800
MAX_FILE_BYTES = 750_000

SECURITY_SYSTEM_PROMPT = """
You are a senior application security reviewer. Scan code for practical
vulnerabilities, insecure configuration, and risky dependency or auth patterns.
Return only valid JSON. Do not include Markdown fences or prose outside JSON.
If there are no clear vulnerabilities, return an empty vulnerabilities array.
""".strip()

SECURITY_USER_PROMPT = """
Scan this codebase for security vulnerabilities and issues.

Check for:
1. Hardcoded API keys, secrets, passwords
2. SQL injection vulnerabilities
3. Cross-site scripting (XSS) vulnerabilities
4. Insecure authentication (plaintext passwords, weak hashing)
5. Missing CSRF protection
6. Insecure CORS configuration (allow *)
7. Exposed sensitive endpoints
8. Insecure deserialization
9. Path traversal vulnerabilities
10. Insecure randomness
11. Hardcoded database credentials
12. Exposed .env files in repo
13. Unvalidated redirects
14. Insecure dependency versions
15. Missing input validation

For each vulnerability found, provide:
- Vulnerability name
- Severity (critical, high, medium, low)
- File and line range
- Description of the issue
- Risk explanation
- How to fix it
- CWE reference if applicable

Format as structured JSON with this shape:
{
  "vulnerabilities": [
    {
      "name": "Hardcoded API Key",
      "severity": "critical",
      "cwe": "CWE-798",
      "file_path": "backend/.env.example",
      "start_line": 5,
      "end_line": 5,
      "description": "API key is hardcoded in config file",
      "risk": "Attackers can use this key to access external services",
      "fix": "Move to environment variables and use .env with .gitignore",
      "category": "hardcoded_secret"
    }
  ]
}
""".strip()

VULNERABILITY_CATEGORIES = {
    "hardcoded_secret",
    "sql_injection",
    "xss",
    "authentication_issue",
    "cors_issue",
    "deserialization",
    "path_traversal",
    "input_validation",
    "unvalidated_redirect",
    "insecure_randomness",
    "weak_hashing",
    "exposed_endpoint",
    "dependency_vulnerability",
    "missing_csrf",
    "insecure_serialization",
}
SCAN_TYPES = {
    "hardcoded_secrets",
    "sql_injection",
    "xss_vulnerabilities",
    "authentication_issues",
    "cors_issues",
    "deserialization",
    "path_traversal",
    "input_validation",
    "all_scans",
}
SEVERITY_LEVELS = {"critical", "high", "medium", "low"}
RISK_POINTS = {
    "critical": 25,
    "high": 15,
    "medium": 5,
    "low": 1,
}
SCAN_FILE_NAMES = {
    ".env",
    ".env.example",
    ".env.local",
    ".env.development",
    ".env.production",
    "requirements.txt",
    "package.json",
    "package-lock.json",
    "pyproject.toml",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
}
SCAN_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".java",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".sql",
    ".html",
    ".css",
    ".ini",
    ".cfg",
    ".conf",
    ".properties",
}
SECRET_PATTERNS = [
    re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd|pwd|private[_-]?key)"
        r"\b\s*[:=]\s*['\"]?([^'\"\s#]{8,})"
    ),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]
DEPENDENCY_RULES = {
    "lodash": {"safe": "4.17.21", "severity": "high", "cwe": "CWE-400"},
    "express": {"safe": "4.18.2", "severity": "medium", "cwe": "CWE-20"},
    "django": {"safe": "4.2.0", "severity": "high", "cwe": "CWE-79"},
    "flask": {"safe": "2.3.2", "severity": "medium", "cwe": "CWE-79"},
    "requests": {"safe": "2.31.0", "severity": "medium", "cwe": "CWE-295"},
    "pyjwt": {"safe": "2.4.0", "severity": "high", "cwe": "CWE-347"},
    "cryptography": {"safe": "39.0.1", "severity": "high", "cwe": "CWE-327"},
}
_SECURITY_SCAN_CACHE: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}


class SecurityScannerServiceError(Exception):
    """Raised when a security scan cannot be completed."""


class SecurityScannerNotIndexedError(SecurityScannerServiceError):
    """Raised when a repository has no indexed chunks to scan."""


def scan_security(
    repo_name: str,
    scan_types: list[str] | None = None,
    cache_security_scan: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    """Scan indexed code and real config files for security issues."""
    cleaned_repo_name = _clean_repo_name(repo_name)
    normalized_scan_types = normalize_scan_types(scan_types)
    cache_key = (cleaned_repo_name, tuple(normalized_scan_types))

    if cache_security_scan and not refresh and cache_key in _SECURITY_SCAN_CACHE:
        cached_result = dict(_SECURITY_SCAN_CACHE[cache_key])
        cached_result["cache_status"] = "hit"
        return cached_result

    chunks = _load_indexed_chunks(cleaned_repo_name)

    if not chunks:
        raise SecurityScannerNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        )

    repo_path = _get_repo_path(cleaned_repo_name)
    logger.info(
        "Running security scan for repo '%s' with scan types: %s",
        cleaned_repo_name,
        ", ".join(normalized_scan_types),
    )

    deterministic_findings = []

    if _should_run_scan(normalized_scan_types, "hardcoded_secrets"):
        deterministic_findings.extend(detect_hardcoded_secrets(str(repo_path)))

    if normalized_scan_types == ["all_scans"]:
        deterministic_findings.extend(check_dependency_vulnerabilities(chunks))

    auth_patterns = extract_authentication_patterns(chunks)
    provider, model, temperature = get_llm_settings()
    context = build_security_context(
        repo_name=cleaned_repo_name,
        repo_path=repo_path,
        chunks=chunks,
        scan_types=normalized_scan_types,
        deterministic_findings=deterministic_findings,
        auth_patterns=auth_patterns,
    )
    raw_response = generate_security_llm_response(
        provider=provider,
        model=model,
        temperature=temperature,
        context=context,
    )
    llm_findings = normalize_vulnerability_items(raw_response)
    vulnerabilities = normalize_and_dedupe_vulnerabilities(
        deterministic_findings + llm_findings
    )
    result = build_security_result(
        repo_name=cleaned_repo_name,
        scan_types=normalized_scan_types,
        vulnerabilities=vulnerabilities,
        cache_status="refreshed" if refresh else "generated",
    )

    if cache_security_scan:
        _SECURITY_SCAN_CACHE[cache_key] = result

    return result


def normalize_scan_types(scan_types: list[str] | None) -> list[str]:
    """Normalize user-facing scan labels into stable API values."""
    if not scan_types:
        return ["all_scans"]

    normalized = []

    for scan_type in scan_types:
        cleaned_scan_type = (
            str(scan_type)
            .strip()
            .lower()
            .replace("-", "_")
            .replace(" ", "_")
            .replace("/", "_")
        )

        if cleaned_scan_type in {"all", "all_scan"}:
            cleaned_scan_type = "all_scans"

        if cleaned_scan_type not in SCAN_TYPES:
            raise SecurityScannerServiceError(
                "scan_types must contain only: hardcoded_secrets, sql_injection, "
                "xss_vulnerabilities, authentication_issues, cors_issues, "
                "deserialization, path_traversal, input_validation, all_scans."
            )

        normalized.append(cleaned_scan_type)

    if "all_scans" in normalized:
        return ["all_scans"]

    return sorted(set(normalized))


def detect_hardcoded_secrets(repo_path: str) -> list[dict[str, Any]]:
    """Find likely hardcoded secrets in source, config, dependency, and env files."""
    root_path = Path(repo_path)
    findings = []

    for file_path in _iter_security_scan_files(root_path):
        relative_path = str(file_path.relative_to(root_path))

        try:
            lines = file_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError as error:
            logger.warning("Skipping unreadable security scan file %s: %s", file_path, error)
            continue

        if file_path.name.lower().startswith(".env"):
            findings.append(
                {
                    "name": "Exposed .env File",
                    "severity": "medium",
                    "cwe": "CWE-200",
                    "file_path": relative_path,
                    "start_line": 1,
                    "end_line": max(len(lines), 1),
                    "description": ".env-style configuration file is present in the repository.",
                    "risk": "Environment files often contain credentials or deployment secrets.",
                    "fix": "Keep real .env files out of source control and commit only sanitized examples.",
                    "category": "hardcoded_secret",
                }
            )

        for line_number, line in enumerate(lines, start=1):
            if _is_comment_or_placeholder(line):
                continue

            for pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "name": "Hardcoded Secret",
                            "severity": "critical",
                            "cwe": "CWE-798",
                            "file_path": relative_path,
                            "start_line": line_number,
                            "end_line": line_number,
                            "description": "A credential-like value appears to be hardcoded.",
                            "risk": "Anyone with repository access may be able to use this secret.",
                            "fix": "Move the value to a secret manager or environment variable and rotate it if it is real.",
                            "category": "hardcoded_secret",
                        }
                    )
                    break

    return findings


def check_dependency_vulnerabilities(chunks: list[dict]) -> list[dict[str, Any]]:
    """Flag simple known-risk dependency versions from indexed package files."""
    findings = []

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        filename = Path(file_path).name.lower()
        content = chunk.get("content", "")

        if filename not in {"requirements.txt", "package.json", "pyproject.toml"}:
            continue

        for line_index, line in enumerate(content.splitlines(), start=int(chunk.get("start_line", 1))):
            dependency_name, version = _extract_dependency_from_line(filename, line)

            if not dependency_name or not version:
                continue

            rule = DEPENDENCY_RULES.get(dependency_name.lower())

            if not rule:
                continue

            if _version_tuple(version) < _version_tuple(rule["safe"]):
                findings.append(
                    {
                        "name": "Potentially Vulnerable Dependency",
                        "severity": rule["severity"],
                        "cwe": rule["cwe"],
                        "file_path": file_path,
                        "start_line": line_index,
                        "end_line": line_index,
                        "description": (
                            f"{dependency_name} version {version} is below "
                            f"the recommended minimum {rule['safe']}."
                        ),
                        "risk": "Older dependency versions may include public security vulnerabilities.",
                        "fix": f"Upgrade {dependency_name} to {rule['safe']} or newer and run tests.",
                        "category": "dependency_vulnerability",
                    }
                )

    return findings


def extract_authentication_patterns(chunks: list[dict]) -> list[dict[str, str]]:
    """Identify likely authentication mechanisms from indexed chunks."""
    patterns = {
        "jwt": ["jwt", "bearer", "jsonwebtoken"],
        "oauth": ["oauth", "openid", "authlib"],
        "session": ["session", "cookie", "set-cookie"],
        "password_hashing": ["bcrypt", "argon2", "pbkdf2", "hashpw"],
        "plain_password_risk": ["password == ", "plaintext", "plain_text_password"],
        "api_key": ["api_key", "x-api-key", "authorization"],
    }
    detected = []
    seen = set()

    for chunk in chunks:
        file_path = chunk.get("file_path", "")
        text = f"{file_path}\n{chunk.get('content', '')}".lower()

        for pattern_name, tokens in patterns.items():
            if pattern_name in seen:
                continue

            if any(token in text for token in tokens):
                seen.add(pattern_name)
                detected.append(
                    {
                        "pattern": pattern_name,
                        "file_path": file_path,
                        "description": f"Detected {pattern_name.replace('_', ' ')} signals.",
                    }
                )

    return detected


def build_security_context(
    repo_name: str,
    repo_path: Path,
    chunks: list[dict],
    scan_types: list[str],
    deterministic_findings: list[dict[str, Any]],
    auth_patterns: list[dict[str, str]],
) -> str:
    """Build a bounded prompt context for LLM security analysis."""
    selected_chunks = select_security_context_chunks(chunks, scan_types)
    config_files = read_security_context_files(repo_path)
    context_chunks = []

    for chunk in selected_chunks:
        context_chunks.append(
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
            SECURITY_USER_PROMPT,
            f"Repository name: {repo_name}",
            "Scan types:",
            "\n".join(f"- {scan_type}" for scan_type in scan_types),
            "Allowed categories:",
            ", ".join(sorted(VULNERABILITY_CATEGORIES)),
            "Deterministic pattern findings:",
            json.dumps(deterministic_findings, indent=2),
            "Authentication patterns:",
            json.dumps(auth_patterns, indent=2),
            "Configuration and dependency file snippets:",
            json.dumps(config_files, indent=2),
            "Representative code chunks:",
            "\n\n---\n\n".join(context_chunks),
        ]
    )


def select_security_context_chunks(chunks: list[dict], scan_types: list[str]) -> list[dict]:
    """Prioritize chunks related to requested security scan types."""
    if scan_types == ["all_scans"]:
        return chunks[:MAX_CONTEXT_CHUNKS]

    scan_tokens = {
        "hardcoded_secrets": ["secret", "token", "api_key", "password", ".env"],
        "sql_injection": ["sql", "query", "execute(", "raw", "select ", "where "],
        "xss_vulnerabilities": ["html", "innerhtml", "dangerouslysetinnerhtml", "template"],
        "authentication_issues": ["auth", "login", "jwt", "session", "password"],
        "cors_issues": ["cors", "allow_origins", "origin", "credentials"],
        "deserialization": ["pickle", "yaml.load", "deserialize", "objectinputstream"],
        "path_traversal": ["path", "filename", "open(", "send_file", "download"],
        "input_validation": ["request.", "body", "params", "query", "validate"],
    }
    requested_tokens = []

    for scan_type in scan_types:
        requested_tokens.extend(scan_tokens.get(scan_type, []))

    prioritized = []
    remaining = []

    for chunk in chunks:
        searchable = (
            f"{chunk.get('file_path', '')}\n"
            f"{chunk.get('language', '')}\n"
            f"{chunk.get('content', '')}"
        ).lower()

        if any(token in searchable for token in requested_tokens):
            prioritized.append(chunk)
        else:
            remaining.append(chunk)

    return (prioritized + remaining)[:MAX_CONTEXT_CHUNKS]


def read_security_context_files(repo_path: Path, max_files: int = 25) -> list[dict[str, Any]]:
    """Read small config, env, and dependency files for security context."""
    files = []

    for file_path in _iter_security_scan_files(repo_path):
        if len(files) >= max_files:
            break

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        files.append(
            {
                "file_path": str(file_path.relative_to(repo_path)),
                "content": content[:MAX_CHUNK_CHARS],
            }
        )

    return files


def generate_security_llm_response(
    provider: str,
    model: str,
    temperature: float,
    context: str,
) -> dict[str, Any]:
    """Ask the configured LLM for structured security findings."""
    if provider == "openai":
        response_text = _generate_openai_security_report(model, temperature, context)
    elif provider == "gemini":
        response_text = _generate_gemini_security_report(model, temperature, context)
    else:
        raise LLMConfigurationError("LLM_PROVIDER must be either 'openai' or 'gemini'.")

    return parse_security_json(response_text)


def parse_security_json(response_text: str) -> dict[str, Any]:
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
            raise LLMAPIError("The LLM returned invalid security report JSON.")

        try:
            parsed = json.loads(cleaned_text[first_brace : last_brace + 1])
        except json.JSONDecodeError as error:
            raise LLMAPIError("The LLM returned invalid security report JSON.") from error

    if isinstance(parsed, list):
        return {"vulnerabilities": parsed}

    if not isinstance(parsed, dict):
        raise LLMAPIError("The LLM security report must be a JSON object.")

    return parsed


def normalize_vulnerability_items(raw_response: dict[str, Any]) -> list[dict[str, Any]]:
    """Validate and normalize vulnerability items returned by scanners or LLM."""
    raw_vulnerabilities = raw_response.get("vulnerabilities", [])

    if raw_vulnerabilities is None:
        raw_vulnerabilities = []

    if not isinstance(raw_vulnerabilities, list):
        raise LLMAPIError("The security report JSON must contain a 'vulnerabilities' list.")

    return [
        _normalize_vulnerability(raw_vulnerability, index)
        for index, raw_vulnerability in enumerate(raw_vulnerabilities, start=1)
        if isinstance(raw_vulnerability, dict)
    ]


def normalize_and_dedupe_vulnerabilities(
    vulnerabilities: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize scanner findings and remove obvious duplicates."""
    normalized = []
    seen = set()

    for index, vulnerability in enumerate(vulnerabilities, start=1):
        normalized_vulnerability = _normalize_vulnerability(vulnerability, index)
        key = (
            normalized_vulnerability["name"].lower(),
            normalized_vulnerability["file_path"],
            normalized_vulnerability["start_line"],
            normalized_vulnerability["category"],
        )

        if key in seen:
            continue

        seen.add(key)
        normalized_vulnerability["id"] = f"sec-{len(normalized) + 1:03d}"
        normalized.append(normalized_vulnerability)

    return normalized


def build_security_result(
    repo_name: str,
    scan_types: list[str],
    vulnerabilities: list[dict[str, Any]],
    cache_status: str,
) -> dict[str, Any]:
    """Build the final API response with severity counts and risk score."""
    severity_counts = Counter(vulnerability["severity"] for vulnerability in vulnerabilities)
    risk_score = min(
        100,
        sum(RISK_POINTS[vulnerability["severity"]] for vulnerability in vulnerabilities),
    )

    return {
        "repo_name": repo_name,
        "vulnerabilities_found": len(vulnerabilities),
        "critical": severity_counts.get("critical", 0),
        "high": severity_counts.get("high", 0),
        "medium": severity_counts.get("medium", 0),
        "low": severity_counts.get("low", 0),
        "risk_score": risk_score,
        "vulnerabilities": vulnerabilities,
        "scan_types": scan_types,
        "scanned_at": datetime.now(timezone.utc).date().isoformat(),
        "cache_status": cache_status,
    }


def get_cached_security_summary(repo_name: str) -> dict[str, int]:
    """Return latest cached security counts for repository badges."""
    cleaned_repo_name = repo_name.strip()
    latest_summary = {
        "vulnerability_count": 0,
        "critical_vulnerability_count": 0,
        "risk_score": 0,
    }

    for (cached_repo_name, _scan_types), cached_result in _SECURITY_SCAN_CACHE.items():
        if cached_repo_name != cleaned_repo_name:
            continue

        if cached_result.get("risk_score", 0) >= latest_summary["risk_score"]:
            latest_summary = {
                "vulnerability_count": int(cached_result.get("vulnerabilities_found", 0)),
                "critical_vulnerability_count": int(cached_result.get("critical", 0)),
                "risk_score": int(cached_result.get("risk_score", 0)),
            }

    return latest_summary


def clear_security_cache(repo_name: str) -> None:
    """Remove cached security scans for a repository."""
    cleaned_repo_name = repo_name.strip()

    for cache_key in list(_SECURITY_SCAN_CACHE):
        if cache_key[0] == cleaned_repo_name:
            del _SECURITY_SCAN_CACHE[cache_key]


def _iter_security_scan_files(root_path: Path):
    for current_folder, folder_names, file_names in os.walk(root_path):
        folder_names[:] = [
            folder_name
            for folder_name in folder_names
            if not should_ignore_directory(folder_name)
        ]

        for file_name in file_names:
            file_path = Path(current_folder) / file_name

            if file_path.stat().st_size > MAX_FILE_BYTES:
                continue

            lower_name = file_path.name.lower()

            if lower_name in SCAN_FILE_NAMES or file_path.suffix.lower() in SCAN_EXTENSIONS:
                yield file_path


def _load_indexed_chunks(repo_name: str) -> list[dict[str, Any]]:
    try:
        from app.services.vector_store import VectorStoreError, get_all_chunks

        return get_all_chunks(repo_name)
    except VectorStoreError as error:
        raise SecurityScannerNotIndexedError(
            f"Repository '{repo_name}' has not been indexed yet."
        ) from error


def _generate_openai_security_report(model: str, temperature: float, context: str) -> str:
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
                {"role": "system", "content": SECURITY_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
            response_format={"type": "json_object"},
        )
        response_text = response.choices[0].message.content
    except Exception as error:
        raise LLMAPIError(
            "OpenAI security scan request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _generate_gemini_security_report(model: str, temperature: float, context: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("GEMINI_API_KEY is required when using Gemini.")

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(model_name=model)
        response = gemini_model.generate_content(
            "\n\n".join([SECURITY_SYSTEM_PROMPT, context]),
            generation_config={"temperature": temperature},
        )
        response_text = response.text
    except Exception as error:
        raise LLMAPIError(
            "Gemini security scan request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _normalize_vulnerability(raw_vulnerability: dict[str, Any], index: int) -> dict[str, Any]:
    severity = str(raw_vulnerability.get("severity", "medium")).strip().lower()

    if severity not in SEVERITY_LEVELS:
        severity = "medium"

    category = str(raw_vulnerability.get("category", "input_validation")).strip().lower()
    category = category.replace("-", "_").replace(" ", "_")

    if category not in VULNERABILITY_CATEGORIES:
        category = "input_validation"

    start_line = _safe_positive_int(raw_vulnerability.get("start_line"), default=1)
    end_line = _safe_positive_int(raw_vulnerability.get("end_line"), default=start_line)

    if end_line < start_line:
        end_line = start_line

    cwe = _clean_text(raw_vulnerability.get("cwe"), "N/A")

    return {
        "id": raw_vulnerability.get("id") or f"sec-{index:03d}",
        "name": _clean_text(raw_vulnerability.get("name"), "Security Finding"),
        "severity": severity,
        "cwe": cwe,
        "file_path": _clean_text(raw_vulnerability.get("file_path"), "unknown"),
        "start_line": start_line,
        "end_line": end_line,
        "description": _clean_text(raw_vulnerability.get("description"), "No description provided."),
        "risk": _clean_text(raw_vulnerability.get("risk"), "Risk was not explained."),
        "fix": _clean_text(raw_vulnerability.get("fix"), "Review and harden this code path."),
        "category": category,
    }


def _extract_dependency_from_line(filename: str, line: str) -> tuple[str | None, str | None]:
    stripped_line = line.strip().strip(",")

    if not stripped_line or stripped_line.startswith("#"):
        return None, None

    if filename == "requirements.txt":
        match = re.match(r"([A-Za-z0-9_.-]+)==([0-9][A-Za-z0-9_.-]*)", stripped_line)
    elif filename == "package.json":
        match = re.search(r'"([^"]+)"\s*:\s*"[\^~]?([0-9][^"]*)"', stripped_line)
    else:
        match = re.search(r'["\']([A-Za-z0-9_.-]+)[<>=!~ ]+([0-9][^"\']*)["\']', stripped_line)

    if not match:
        return None, None

    return match.group(1), match.group(2).split()[0].strip(",")


def _version_tuple(version: str) -> tuple[int, ...]:
    numbers = re.findall(r"\d+", version)
    return tuple(int(number) for number in numbers[:3]) or (0,)


def _should_run_scan(scan_types: list[str], scan_type: str) -> bool:
    return scan_types == ["all_scans"] or scan_type in scan_types


def _get_repo_path(repo_name: str) -> Path:
    repo_path = (REPOS_DIR / _clean_repo_name(repo_name)).resolve()
    repos_dir = REPOS_DIR.resolve()

    try:
        repo_path.relative_to(repos_dir)
    except ValueError as error:
        raise SecurityScannerServiceError("Repository name is not safe to use.") from error

    if not repo_path.is_dir():
        raise SecurityScannerServiceError(f"Repository '{repo_name}' was not found.")

    return repo_path


def _clean_repo_name(repo_name: str) -> str:
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise SecurityScannerServiceError("Repository name is required.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise SecurityScannerServiceError("Repository name must not contain path separators.")

    return cleaned_repo_name


def _is_comment_or_placeholder(line: str) -> bool:
    stripped_line = line.strip()
    lower_line = stripped_line.lower()
    placeholder_tokens = [
        "your_",
        "example",
        "changeme",
        "replace_me",
        "sk-...",
        "<",
        "...",
    ]

    if not stripped_line or stripped_line.startswith("#"):
        return True

    if any(token in lower_line for token in placeholder_tokens):
        return True

    diagnostic_tokens = [
        "os.getenv(",
        "os.environ",
        "api_key=api_key",
        "api_key is required",
        "check openai_api_key",
        "check api key",
        "configure(api_key=api_key",
    ]

    return any(token in lower_line for token in diagnostic_tokens)


def _safe_positive_int(value: Any, default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default

    return max(number, 1)


def _clean_text(value: Any, default: str) -> str:
    if value is None:
        return default

    cleaned_value = str(value).strip()
    return cleaned_value or default


def _clean_llm_text(response_text: str | None) -> str:
    if not response_text or not response_text.strip():
        raise LLMAPIError("The LLM returned an empty security report.")

    return response_text.strip()
