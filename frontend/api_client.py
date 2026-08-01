import os
from typing import Any

import requests


class APIError(Exception):
    """Raised when the backend returns an error or cannot be reached."""


def health_check(base_url: str) -> dict[str, Any]:
    return request_json("GET", base_url, "/health", timeout=5)


def import_repo(base_url: str, repo_url: str) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/import",
        json={"repo_url": repo_url},
        timeout=120,
    )


def index_repo(base_url: str, repo_name: str) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/index-repo",
        json={"repo_name": repo_name},
        timeout=300,
    )


def list_repos(base_url: str) -> dict[str, Any]:
    return request_json("GET", base_url, "/api/repos", timeout=30)


def delete_repo(base_url: str, repo_name: str) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        f"/api/repos/{repo_name}/delete",
        timeout=60,
    )


def list_files(base_url: str, repo_name: str) -> dict[str, Any]:
    return request_json(
        "GET",
        base_url,
        f"/api/repos/{repo_name}/files",
        timeout=60,
    )


def search_repo(
    base_url: str,
    repo_name: str,
    query: str,
    top_k: int,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/search",
        json={"repo_name": repo_name, "query": query, "top_k": top_k},
        timeout=120,
    )


def chat_repo(
    base_url: str,
    repo_name: str,
    question: str,
    top_k: int,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/chat",
        json={"repo_name": repo_name, "question": question, "top_k": top_k},
        timeout=180,
    )


def export_citations(
    base_url: str,
    chunk_ids: list[str],
    export_format: str,
    repo_name: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "chunk_ids": chunk_ids,
        "format": export_format,
    }

    if repo_name:
        payload["repo_name"] = repo_name

    return request_json(
        "POST",
        base_url,
        "/api/citations-export",
        json=payload,
        timeout=60,
    )


def architecture_summary(
    base_url: str,
    repo_name: str,
    cache_architecture_summary: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/architecture-summary",
        json={
            "repo_name": repo_name,
            "cache_architecture_summary": cache_architecture_summary,
            "refresh": refresh,
        },
        timeout=240,
    )


def generate_readme(
    base_url: str,
    repo_name: str,
    template: str = "comprehensive",
    cache_readme: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/generate-readme",
        json={
            "repo_name": repo_name,
            "template": template,
            "cache_readme": cache_readme,
            "refresh": refresh,
        },
        timeout=300,
    )


def export_readme(
    base_url: str,
    repo_name: str,
    export_format: str = "md",
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/export-readme",
        json={"repo_name": repo_name, "format": export_format},
        timeout=300,
    )


def find_bugs(
    base_url: str,
    repo_name: str,
    focus_areas: list[str] | None = None,
    cache_bug_scan: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/find-bugs",
        json={
            "repo_name": repo_name,
            "focus_areas": focus_areas,
            "cache_bug_scan": cache_bug_scan,
            "refresh": refresh,
        },
        timeout=300,
    )


def security_scan(
    base_url: str,
    repo_name: str,
    scan_types: list[str] | None = None,
    cache_security_scan: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/security-scan",
        json={
            "repo_name": repo_name,
            "scan_types": scan_types,
            "cache_security_scan": cache_security_scan,
            "refresh": refresh,
        },
        timeout=300,
    )


def setup_guide(
    base_url: str,
    repo_name: str,
    cache_setup_guide: bool = True,
    refresh: bool = False,
) -> dict[str, Any]:
    return request_json(
        "POST",
        base_url,
        "/api/setup-guide",
        json={
            "repo_name": repo_name,
            "cache_setup_guide": cache_setup_guide,
            "refresh": refresh,
        },
        timeout=300,
    )


def request_json(
    method: str,
    base_url: str,
    path: str,
    json: dict[str, Any] | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    normalized_base_url = base_url.strip().rstrip("/")
    if not normalized_base_url.startswith(("http://", "https://")):
        normalized_base_url = f"http://{normalized_base_url}"

    url = f"{normalized_base_url}{path}"
    headers = _build_headers(path)

    try:
        response = requests.request(
            method,
            url,
            headers=headers,
            json=json,
            timeout=timeout,
        )
    except requests.RequestException as error:
        raise APIError(f"Could not connect to backend at {base_url}.") from error

    if response.status_code >= 400:
        raise APIError(_extract_error_message(response))

    try:
        return response.json()
    except ValueError as error:
        raise APIError("Backend returned an invalid JSON response.") from error


def _extract_error_message(response: requests.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text or f"Request failed with status {response.status_code}."

    detail = payload.get("detail")

    if isinstance(detail, str):
        return detail

    return f"Request failed with status {response.status_code}."


def _build_headers(path: str) -> dict[str, str]:
    if not path.startswith("/api/"):
        return {}

    return {"X-API-Key": os.getenv("CODEBASE_API_KEY", "")}
