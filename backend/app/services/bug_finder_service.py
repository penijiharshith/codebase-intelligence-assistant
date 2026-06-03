import json
import logging
import os
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from app.services.chat_service import (
    LLMAPIError,
    LLMConfigurationError,
    get_llm_settings,
)


logger = logging.getLogger(__name__)

BUG_FINDER_SYSTEM_PROMPT = """
You are a senior code reviewer. Analyze code for likely bugs, runtime errors,
incorrect behavior, missing validation, and reliability risks.
Return only valid JSON. Do not include Markdown fences or prose outside JSON.
If there are no clear bugs, return an empty bugs array.
""".strip()

BUG_FINDER_USER_PROMPT = """
Analyze this codebase for potential bugs, errors, and issues.

Look for:
1. Null/undefined reference errors
2. Type mismatches
3. Missing error handling
4. Resource leaks (unclosed files, connections)
5. Race conditions (if async code)
6. Off-by-one errors in loops
7. Hardcoded values that should be configurable
8. Missing input validation
9. Unhandled exceptions
10. Logic errors in conditionals
11. Incorrect API usage
12. Memory leaks

For each issue found, provide:
- Bug description
- Severity (critical, high, medium, low)
- File and line range where it occurs
- Why it's a bug
- Suggested fix
- Category

Format as structured JSON with this shape:
{
  "bugs": [
    {
      "description": "Missing null check in login handler",
      "severity": "critical",
      "file_path": "backend/app/routes/auth.py",
      "start_line": 42,
      "end_line": 48,
      "why": "User object could be None if query fails",
      "suggested_fix": "Add if user is None check before accessing user.id",
      "category": "null_reference"
    }
  ]
}
""".strip()

BUG_CATEGORIES = {
    "null_reference",
    "type_mismatch",
    "missing_error_handling",
    "resource_leak",
    "race_condition",
    "off_by_one",
    "hardcoded_value",
    "missing_validation",
    "unhandled_exception",
    "logic_error",
    "incorrect_api_usage",
    "memory_leak",
}
SEVERITY_LEVELS = {"critical", "high", "medium", "low"}
FOCUS_AREAS = {
    "authentication",
    "database",
    "api_routes",
    "file_io",
    "error_handling",
    "all_areas",
}
MAX_CONTEXT_CHUNKS = 45
MAX_CHUNK_CHARS = 1800
_BUG_SCAN_CACHE: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}


class BugFinderServiceError(Exception):
    """Raised when bug analysis cannot be completed."""


class BugFinderNotIndexedError(BugFinderServiceError):
    """Raised when a repository has no indexed chunks to analyze."""


def find_bugs(
    repo_name: str,
    focus_areas: list[str] | None = None,
    cache_bug_scan: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    """Analyze indexed code chunks for likely bugs using the configured LLM."""
    cleaned_repo_name = _clean_repo_name(repo_name)
    normalized_focus_areas = normalize_focus_areas(focus_areas)
    cache_key = (cleaned_repo_name, tuple(normalized_focus_areas))

    if cache_bug_scan and not refresh and cache_key in _BUG_SCAN_CACHE:
        cached_result = dict(_BUG_SCAN_CACHE[cache_key])
        cached_result["cache_status"] = "hit"
        return cached_result

    chunks = _load_indexed_chunks(cleaned_repo_name)

    if not chunks:
        raise BugFinderNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        )

    logger.info(
        "Running bug finder for repo '%s' with focus areas: %s",
        cleaned_repo_name,
        ", ".join(normalized_focus_areas),
    )

    provider, model, temperature = get_llm_settings()
    context = build_bug_detection_context(
        repo_name=cleaned_repo_name,
        chunks=chunks,
        focus_areas=normalized_focus_areas,
    )
    raw_response = generate_bug_finder_llm_response(
        provider=provider,
        model=model,
        temperature=temperature,
        context=context,
    )
    bugs = normalize_bug_items(raw_response)
    result = build_bug_result(
        repo_name=cleaned_repo_name,
        focus_areas=normalized_focus_areas,
        bugs=bugs,
        cache_status="refreshed" if refresh else "generated",
    )

    if cache_bug_scan:
        _BUG_SCAN_CACHE[cache_key] = result

    return result


def normalize_focus_areas(focus_areas: list[str] | None) -> list[str]:
    """Normalize user-facing focus labels into stable API values."""
    if not focus_areas:
        return ["all_areas"]

    normalized = []

    for focus_area in focus_areas:
        cleaned_focus_area = (
            str(focus_area)
            .strip()
            .lower()
            .replace("-", "_")
            .replace(" ", "_")
            .replace("/", "_")
        )

        if cleaned_focus_area == "all":
            cleaned_focus_area = "all_areas"

        if cleaned_focus_area not in FOCUS_AREAS:
            raise BugFinderServiceError(
                "focus_areas must contain only: "
                "authentication, database, api_routes, file_io, "
                "error_handling, all_areas."
            )

        normalized.append(cleaned_focus_area)

    if "all_areas" in normalized:
        return ["all_areas"]

    return sorted(set(normalized))


def build_bug_detection_context(
    repo_name: str,
    chunks: list[dict],
    focus_areas: list[str],
) -> str:
    """Build a bounded prompt context for bug analysis."""
    selected_chunks = select_bug_context_chunks(chunks, focus_areas)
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
            BUG_FINDER_USER_PROMPT,
            f"Repository name: {repo_name}",
            "Focus areas:",
            "\n".join(f"- {focus_area}" for focus_area in focus_areas),
            "Allowed categories:",
            ", ".join(sorted(BUG_CATEGORIES)),
            "Severity guide:",
            "- critical: Can cause crashes or data loss",
            "- high: Can cause incorrect behavior",
            "- medium: Code quality issue with potential impact",
            "- low: Minor issue or best practice violation",
            "Representative code chunks:",
            "\n\n---\n\n".join(context_chunks),
        ]
    )


def select_bug_context_chunks(chunks: list[dict], focus_areas: list[str]) -> list[dict]:
    """Prioritize chunks related to the requested bug scan focus areas."""
    if focus_areas == ["all_areas"]:
        return chunks[:MAX_CONTEXT_CHUNKS]

    focus_tokens = {
        "authentication": ["auth", "login", "token", "jwt", "session", "password"],
        "database": ["db", "database", "model", "schema", "query", "sql", "mongo"],
        "api_routes": ["route", "router", "endpoint", "controller", "api", "@app", "@router"],
        "file_io": ["file", "path", "open(", "read", "write", "upload", "download"],
        "error_handling": ["except", "catch", "raise", "error", "exception", "try"],
    }
    requested_tokens = []

    for focus_area in focus_areas:
        requested_tokens.extend(focus_tokens.get(focus_area, []))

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


def generate_bug_finder_llm_response(
    provider: str,
    model: str,
    temperature: float,
    context: str,
) -> dict[str, Any]:
    """Ask the configured LLM for structured bug findings."""
    if provider == "openai":
        response_text = _generate_openai_bug_report(model, temperature, context)
    elif provider == "gemini":
        response_text = _generate_gemini_bug_report(model, temperature, context)
    else:
        raise LLMConfigurationError("LLM_PROVIDER must be either 'openai' or 'gemini'.")

    return parse_bug_json(response_text)


def parse_bug_json(response_text: str) -> dict[str, Any]:
    """Parse JSON from the LLM, tolerating fenced JSON blocks."""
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
            raise LLMAPIError("The LLM returned invalid bug report JSON.")

        try:
            parsed = json.loads(cleaned_text[first_brace : last_brace + 1])
        except json.JSONDecodeError as error:
            raise LLMAPIError("The LLM returned invalid bug report JSON.") from error

    if isinstance(parsed, list):
        return {"bugs": parsed}

    if not isinstance(parsed, dict):
        raise LLMAPIError("The LLM bug report must be a JSON object.")

    return parsed


def normalize_bug_items(raw_response: dict[str, Any]) -> list[dict[str, Any]]:
    """Validate and normalize bug items returned by the LLM."""
    raw_bugs = raw_response.get("bugs", [])

    if raw_bugs is None:
        raw_bugs = []

    if not isinstance(raw_bugs, list):
        raise LLMAPIError("The bug report JSON must contain a 'bugs' list.")

    normalized_bugs = []

    for index, raw_bug in enumerate(raw_bugs, start=1):
        if not isinstance(raw_bug, dict):
            continue

        severity = str(raw_bug.get("severity", "medium")).strip().lower()

        if severity not in SEVERITY_LEVELS:
            severity = "medium"

        category = str(raw_bug.get("category", "logic_error")).strip().lower()
        category = category.replace("-", "_").replace(" ", "_")

        if category not in BUG_CATEGORIES:
            category = "logic_error"

        start_line = _safe_positive_int(raw_bug.get("start_line"), default=1)
        end_line = _safe_positive_int(raw_bug.get("end_line"), default=start_line)

        if end_line < start_line:
            end_line = start_line

        normalized_bugs.append(
            {
                "id": raw_bug.get("id") or f"bug-{index:03d}",
                "description": _clean_text(raw_bug.get("description"), "Potential bug"),
                "severity": severity,
                "file_path": _clean_text(raw_bug.get("file_path"), "unknown"),
                "start_line": start_line,
                "end_line": end_line,
                "why": _clean_text(raw_bug.get("why"), "No explanation provided."),
                "suggested_fix": _clean_text(
                    raw_bug.get("suggested_fix"),
                    "Review the surrounding logic and add a targeted fix.",
                ),
                "category": category,
            }
        )

    return normalized_bugs


def build_bug_result(
    repo_name: str,
    focus_areas: list[str],
    bugs: list[dict[str, Any]],
    cache_status: str,
) -> dict[str, Any]:
    """Build the final API response with severity counts."""
    severity_counts = Counter(bug["severity"] for bug in bugs)

    return {
        "repo_name": repo_name,
        "bugs_found": len(bugs),
        "critical": severity_counts.get("critical", 0),
        "high": severity_counts.get("high", 0),
        "medium": severity_counts.get("medium", 0),
        "low": severity_counts.get("low", 0),
        "bugs": bugs,
        "focus_areas": focus_areas,
        "analyzed_at": datetime.now(timezone.utc).date().isoformat(),
        "cache_status": cache_status,
    }


def get_cached_bug_summary(repo_name: str) -> dict[str, int]:
    """Return the latest cached bug counts for repository list badges."""
    cleaned_repo_name = repo_name.strip()
    latest_summary = {
        "bug_count": 0,
        "critical_bug_count": 0,
    }

    for (cached_repo_name, _focus_areas), cached_result in _BUG_SCAN_CACHE.items():
        if cached_repo_name != cleaned_repo_name:
            continue

        if cached_result.get("bugs_found", 0) >= latest_summary["bug_count"]:
            latest_summary = {
                "bug_count": int(cached_result.get("bugs_found", 0)),
                "critical_bug_count": int(cached_result.get("critical", 0)),
            }

    return latest_summary


def clear_bug_cache(repo_name: str) -> None:
    """Remove cached bug scans for a repository."""
    cleaned_repo_name = repo_name.strip()

    for cache_key in list(_BUG_SCAN_CACHE):
        if cache_key[0] == cleaned_repo_name:
            del _BUG_SCAN_CACHE[cache_key]


def _load_indexed_chunks(repo_name: str) -> list[dict[str, Any]]:
    try:
        from app.services.vector_store import VectorStoreError, get_all_chunks

        return get_all_chunks(repo_name)
    except VectorStoreError as error:
        raise BugFinderNotIndexedError(
            f"Repository '{repo_name}' has not been indexed yet."
        ) from error


def _generate_openai_bug_report(model: str, temperature: float, context: str) -> str:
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
                {"role": "system", "content": BUG_FINDER_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
            response_format={"type": "json_object"},
        )
        response_text = response.choices[0].message.content
    except Exception as error:
        raise LLMAPIError(
            "OpenAI bug finder request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _generate_gemini_bug_report(model: str, temperature: float, context: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError("GEMINI_API_KEY is required when using Gemini.")

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(model_name=model)
        response = gemini_model.generate_content(
            "\n\n".join([BUG_FINDER_SYSTEM_PROMPT, context]),
            generation_config={"temperature": temperature},
        )
        response_text = response.text
    except Exception as error:
        raise LLMAPIError(
            "Gemini bug finder request failed. Check API key, model, and network access."
        ) from error

    return _clean_llm_text(response_text)


def _clean_repo_name(repo_name: str) -> str:
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise BugFinderServiceError("Repository name is required.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise BugFinderServiceError("Repository name must not contain path separators.")

    return cleaned_repo_name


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
        raise LLMAPIError("The LLM returned an empty bug report.")

    return response_text.strip()
