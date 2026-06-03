import logging
import os
from typing import Any


logger = logging.getLogger(__name__)

DEFAULT_TOP_K = 5
MAX_TOP_K = 20


class SearchServiceError(Exception):
    """Raised when semantic search cannot be completed."""


class RepoNotIndexedError(SearchServiceError):
    """Raised when a repository does not have indexed chunks in ChromaDB."""


class InvalidSearchQueryError(ValueError):
    """Raised when a search query is too short or empty."""


class InvalidTopKError(ValueError):
    """Raised when top_k is outside the allowed range."""


def search_chunks(repo_name: str, query: str, top_k: int = DEFAULT_TOP_K) -> dict:
    """Search a repository's ChromaDB collection for relevant code chunks."""
    cleaned_repo_name = repo_name.strip()
    cleaned_query = query.strip()

    validate_search_input(cleaned_repo_name, cleaned_query, top_k)
    logger.info(
        "Searching repo '%s' with query '%s' and top_k=%s.",
        cleaned_repo_name,
        cleaned_query,
        top_k,
    )

    VectorStoreError, get_chunk_count, get_collection = _get_vector_store_tools()

    try:
        indexed_chunk_count = get_chunk_count(cleaned_repo_name)
    except VectorStoreError as error:
        raise RepoNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        ) from error

    if indexed_chunk_count == 0:
        return _empty_search_result(cleaned_repo_name, cleaned_query)

    try:
        collection = get_collection(cleaned_repo_name)
        search_result = collection.query(
            query_texts=[cleaned_query],
            n_results=min(top_k, indexed_chunk_count),
            include=["documents", "metadatas", "distances"],
        )
    except VectorStoreError as error:
        raise RepoNotIndexedError(
            f"Repository '{cleaned_repo_name}' has not been indexed yet."
        ) from error
    except Exception as error:
        raise SearchServiceError(
            "Semantic search failed. Check the embedding configuration and ChromaDB data."
        ) from error

    results = _format_search_results(search_result)

    return {
        "query": cleaned_query,
        "repo_name": cleaned_repo_name,
        "results": results,
        "total_results": len(results),
    }


def get_default_top_k() -> int:
    """Read the default number of search results from environment variables."""
    raw_value = os.getenv("TOP_K_DEFAULT")

    if raw_value is None:
        return DEFAULT_TOP_K

    try:
        top_k = int(raw_value)
    except ValueError:
        logger.warning("Invalid TOP_K_DEFAULT value '%s'. Using %s.", raw_value, DEFAULT_TOP_K)
        return DEFAULT_TOP_K

    if not 1 <= top_k <= MAX_TOP_K:
        logger.warning("TOP_K_DEFAULT must be between 1 and 20. Using %s.", DEFAULT_TOP_K)
        return DEFAULT_TOP_K

    return top_k


def _get_vector_store_tools():
    try:
        from app.services.vector_store import VectorStoreError, get_chunk_count, get_collection
    except ImportError as error:
        raise SearchServiceError(
            "Vector store dependencies are not installed. "
            "Run 'pip install -r requirements.txt'."
        ) from error

    return VectorStoreError, get_chunk_count, get_collection


def validate_search_input(repo_name: str, query: str, top_k: int) -> None:
    """Validate search input before querying ChromaDB."""
    if not repo_name:
        raise InvalidSearchQueryError("Repository name is required.")

    if len(query) < 3:
        raise InvalidSearchQueryError("Search query must be at least 3 characters long.")

    if not 1 <= top_k <= MAX_TOP_K:
        raise InvalidTopKError("top_k must be between 1 and 20.")


def _format_search_results(search_result: dict[str, Any]) -> list[dict[str, Any]]:
    ids = _first_result_list(search_result, "ids")
    documents = _first_result_list(search_result, "documents")
    metadatas = _first_result_list(search_result, "metadatas")
    distances = _first_result_list(search_result, "distances")

    results: list[dict[str, Any]] = []

    for index, document in enumerate(documents):
        metadata = metadatas[index] if index < len(metadatas) else {}
        chunk_id = metadata.get("chunk_id")

        if not chunk_id and index < len(ids):
            chunk_id = ids[index]

        distance = distances[index] if index < len(distances) else None

        results.append(
            {
                "file_path": str(metadata.get("file_path", "")),
                "start_line": int(metadata.get("start_line", 0)),
                "end_line": int(metadata.get("end_line", 0)),
                "language": str(metadata.get("language", "text")),
                "content": document or "",
                "similarity": _distance_to_similarity(distance),
                "chunk_id": str(chunk_id),
            }
        )

    return results


def _first_result_list(search_result: dict[str, Any], key: str) -> list:
    values = search_result.get(key) or []

    if not values:
        return []

    return values[0] or []


def _distance_to_similarity(distance: float | None) -> float:
    if distance is None:
        return 0.0

    distance_value = float(distance)

    if 0 <= distance_value <= 1:
        similarity = 1 - distance_value
    else:
        similarity = 1 / (1 + max(distance_value, 0))

    return round(max(0.0, min(1.0, similarity)), 4)


def _empty_search_result(repo_name: str, query: str) -> dict:
    return {
        "query": query,
        "repo_name": repo_name,
        "results": [],
        "total_results": 0,
    }
