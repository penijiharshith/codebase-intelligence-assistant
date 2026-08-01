import os
import re
import shutil
from pathlib import Path
from typing import Any

from git import Repo
from git.exc import GitCommandError, GitError

from app.services.code_chunker import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    chunk_files,
)
from app.services.file_reader import read_repo_files, read_repo_files_with_stats
from app.services.vector_store import (
    VectorStoreError,
    delete_collection,
    get_chunk_count,
    get_collection_indexed_at,
    store_chunks,
)
from app.utils.file_utils import should_ignore_directory, should_ignore_file


BACKEND_DIR = Path(__file__).resolve().parents[2]
REPOS_DIR = Path(
    os.getenv("REPOS_DIR", str(BACKEND_DIR / "repos"))
).expanduser().resolve()

GITHUB_REPO_URL_PATTERN = re.compile(
    r"^(?:https://github\.com/|git@github\.com:)"
    r"(?P<owner>[A-Za-z0-9_.-]+)/"
    r"(?P<repo>[A-Za-z0-9_.-]+)/?$"
)


class InvalidRepoUrlError(ValueError):
    """Raised when a repository URL is not a supported GitHub URL."""


class RepoCloneError(Exception):
    """Raised when the repository cannot be cloned or reused."""


class InvalidRepoNameError(ValueError):
    """Raised when a repository name cannot be safely used on disk."""


class RepoNotFoundError(FileNotFoundError):
    """Raised when a repository has not been imported yet."""


def import_repository(repo_url: str) -> dict[str, Any]:
    """Clone a GitHub repository if needed, then count valid files."""
    cleaned_repo_url = repo_url.strip().rstrip("/")
    repo_name = extract_repo_name(cleaned_repo_url)
    REPOS_DIR.mkdir(parents=True, exist_ok=True)

    local_repo_path = REPOS_DIR / repo_name

    if local_repo_path.exists():
        # Existing repositories are reused so repeated imports are safe.
        if not local_repo_path.is_dir():
            raise RepoCloneError(
                f"Cannot import repo because '{local_repo_path}' already exists "
                "and is not a folder."
            )
    else:
        clone_repository(cleaned_repo_url, local_repo_path)

    return {
        "repo_name": repo_name,
        "repo_path": f"repos/{repo_name}",
        "total_files": count_valid_files(local_repo_path),
    }


def index_repository(repo_name: str) -> dict[str, Any]:
    """Index a repository that has already been imported."""
    return import_and_index_repo(repo_name)


def import_and_index_repo(repo_name: str) -> dict[str, Any]:
    """Read a repository, create chunks, and store them in ChromaDB."""
    cleaned_repo_name = normalize_repo_name(repo_name)
    local_repo_path = get_repository_path(cleaned_repo_name)
    read_result = read_repo_files_with_stats(str(local_repo_path))
    files = read_result["files"]
    chunk_size, overlap = get_chunk_settings()
    chunks = chunk_files(
        files=files,
        chunk_size=chunk_size,
        overlap=overlap,
        repo_name=cleaned_repo_name,
    )

    try:
        storage_result = store_chunks(cleaned_repo_name, chunks)
    except VectorStoreError as error:
        return {
            "repo_name": cleaned_repo_name,
            "total_files": len(files),
            "total_chunks": len(chunks),
            "chunks_stored": 0,
            "chunks_failed": len(chunks),
            "embedding_status": f"failed: {error}",
            "vector_db": "chromadb",
        }

    failed_chunks = storage_result["failed"]
    stored_chunks = storage_result["stored"]

    if failed_chunks == 0 and stored_chunks == len(chunks):
        embedding_status = "success"
    elif stored_chunks > 0:
        embedding_status = "partial_success"
    else:
        embedding_status = "failed"

    return {
        "repo_name": cleaned_repo_name,
        "total_files": len(files),
        "total_chunks": len(chunks),
        "chunks_stored": stored_chunks,
        "chunks_failed": failed_chunks,
        "embedding_status": embedding_status,
        "vector_db": "chromadb",
    }


def list_repositories() -> list[dict[str, Any]]:
    """List imported repositories with file and indexing metadata."""
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    repositories = []

    for repo_path in sorted(REPOS_DIR.iterdir()):
        if not repo_path.is_dir():
            continue

        repo_name = repo_path.name
        total_chunks = 0
        indexed_date = None

        try:
            total_chunks = get_chunk_count(repo_name)
            indexed_date = get_collection_indexed_at(repo_name)
        except VectorStoreError:
            # The repository can be imported before it has been indexed.
            total_chunks = 0

        try:
            from app.services.bug_finder_service import get_cached_bug_summary

            bug_summary = get_cached_bug_summary(repo_name)
        except Exception:
            bug_summary = {"bug_count": 0, "critical_bug_count": 0}

        try:
            from app.services.security_scanner_service import get_cached_security_summary

            security_summary = get_cached_security_summary(repo_name)
        except Exception:
            security_summary = {
                "vulnerability_count": 0,
                "critical_vulnerability_count": 0,
                "risk_score": 0,
            }

        try:
            from app.services.setup_guide_service import get_cached_setup_summary

            setup_summary = get_cached_setup_summary(repo_name)
        except Exception:
            setup_summary = {"setup_guide_available": False}

        repositories.append(
            {
                "repo_name": repo_name,
                "total_files": count_valid_files(repo_path),
                "total_chunks": total_chunks,
                "indexed_date": indexed_date,
                "readme_available": (repo_path / "GENERATED_README.md").exists(),
                "setup_guide_available": setup_summary["setup_guide_available"],
                "bug_count": bug_summary["bug_count"],
                "critical_bug_count": bug_summary["critical_bug_count"],
                "vulnerability_count": security_summary["vulnerability_count"],
                "critical_vulnerability_count": security_summary[
                    "critical_vulnerability_count"
                ],
                "risk_score": security_summary["risk_score"],
            }
        )

    return repositories


def delete_repository(repo_name: str) -> dict[str, Any]:
    """Delete an imported repository and its vector database collection."""
    cleaned_repo_name = normalize_repo_name(repo_name)
    local_repo_path = get_repository_path(cleaned_repo_name)

    try:
        delete_collection(cleaned_repo_name)
    except VectorStoreError:
        # If vector dependencies are unavailable, still remove the cloned repo.
        pass

    try:
        from app.services.bug_finder_service import clear_bug_cache

        clear_bug_cache(cleaned_repo_name)
    except Exception:
        pass

    try:
        from app.services.security_scanner_service import clear_security_cache

        clear_security_cache(cleaned_repo_name)
    except Exception:
        pass

    try:
        from app.services.setup_guide_service import clear_setup_cache

        clear_setup_cache(cleaned_repo_name)
    except Exception:
        pass

    shutil.rmtree(local_repo_path)

    return {
        "success": True,
        "repo_name": cleaned_repo_name,
        "message": f"Repository '{cleaned_repo_name}' was deleted.",
    }


def extract_repo_name(repo_url: str) -> str:
    """Extract the repository folder name from a GitHub HTTPS or SSH URL."""
    cleaned_url = repo_url.strip().rstrip("/")

    if cleaned_url.endswith(".git"):
        cleaned_url = cleaned_url[:-4]

    match = GITHUB_REPO_URL_PATTERN.match(cleaned_url)
    if not match:
        raise InvalidRepoUrlError(
            "Invalid GitHub URL. Use a URL like "
            "https://github.com/user/repo.git or git@github.com:user/repo.git."
        )

    return match.group("repo")


def clone_repository(repo_url: str, local_repo_path: Path) -> None:
    """Clone a repository and clean up partial files if cloning fails."""
    try:
        Repo.clone_from(repo_url, local_repo_path)
    except (GitCommandError, GitError) as error:
        if local_repo_path.exists():
            shutil.rmtree(local_repo_path, ignore_errors=True)

        raise RepoCloneError(
            "Failed to clone repository. Check that the URL is correct "
            "and that the repository is accessible."
        ) from error


def get_repository_path(repo_name: str) -> Path:
    """Return a safe path to an imported repository."""
    cleaned_repo_name = normalize_repo_name(repo_name)
    local_repo_path = (REPOS_DIR / cleaned_repo_name).resolve()
    repos_dir = REPOS_DIR.resolve()

    try:
        local_repo_path.relative_to(repos_dir)
    except ValueError as error:
        raise InvalidRepoNameError("Repository name is not safe to use.") from error

    if not local_repo_path.is_dir():
        raise RepoNotFoundError(
            f"Repository '{cleaned_repo_name}' was not found. Import it first."
        )

    return local_repo_path


def normalize_repo_name(repo_name: str) -> str:
    """Clean and validate a repository name from an API request."""
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise InvalidRepoNameError("Repository name is required.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise InvalidRepoNameError("Repository name must not contain path separators.")

    return cleaned_repo_name


def read_repository_files(repo_path: Path) -> list[dict[str, Any]]:
    """Read all valid text files from an imported repository."""
    return read_repo_files(str(repo_path))


def get_chunk_settings() -> tuple[int, int]:
    """Read chunking settings from environment variables."""
    chunk_size = _get_int_env("CHUNK_SIZE", DEFAULT_CHUNK_SIZE)
    overlap = _get_int_env("CHUNK_OVERLAP", DEFAULT_CHUNK_OVERLAP)

    if overlap >= chunk_size:
        raise InvalidRepoNameError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")

    return chunk_size, overlap


def _get_int_env(name: str, default: int) -> int:
    raw_value = os.getenv(name)

    if raw_value is None:
        return default

    try:
        value = int(raw_value)
    except ValueError as error:
        raise InvalidRepoNameError(f"{name} must be an integer.") from error

    if value < 0:
        raise InvalidRepoNameError(f"{name} must be 0 or greater.")

    if name == "CHUNK_SIZE" and value == 0:
        raise InvalidRepoNameError("CHUNK_SIZE must be greater than 0.")

    return value


def count_valid_files(repo_path: Path) -> int:
    """Count files that are useful for codebase analysis."""
    total_files = 0

    for current_folder, folder_names, file_names in os.walk(repo_path):
        # Prevent walking into dependency, cache, and build folders.
        folder_names[:] = [
            folder_name
            for folder_name in folder_names
            if not should_ignore_directory(folder_name)
        ]

        for file_name in file_names:
            file_path = Path(current_folder) / file_name
            relative_file_path = file_path.relative_to(repo_path)

            if not should_ignore_file(relative_file_path):
                total_files += 1

    return total_files
