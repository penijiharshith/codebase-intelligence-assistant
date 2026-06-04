import logging
import os
import re
import shutil
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
DEFAULT_CHROMA_DB_PATH = BACKEND_DIR / "chroma_db"
DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"
OPENAI_EMBEDDING_MODEL = "text-embedding-ada-002"

load_dotenv(BACKEND_DIR / ".env")


class VectorStoreError(Exception):
    """Raised when ChromaDB or the embedding provider cannot be used."""


def initialize_chromadb(repo_name: str) -> None:
    """Create the persistent ChromaDB collection for a repository."""
    client = _get_client(repo_name)
    client.get_or_create_collection(
        name=_get_collection_name(repo_name),
        embedding_function=_get_embedding_function(),
        metadata={"repo_name": repo_name},
    )
    logger.info("Initialized ChromaDB collection for repo '%s'.", repo_name)


def store_chunks(repo_name: str, chunks: list[dict]) -> dict[str, Any]:
    """Embed and store code chunks in ChromaDB, skipping invalid chunks."""
    initialize_chromadb(repo_name)
    collection = get_collection(repo_name)

    stored = 0
    failed = 0
    prepared_chunks = []

    for chunk in chunks:
        try:
            prepared_chunks.append(_prepare_chunk_for_storage(repo_name, chunk))
        except ValueError as error:
            failed += 1
            logger.warning("Skipping invalid chunk: %s", error)

    for batch in _chunk_items(prepared_chunks, batch_size=25):
        try:
            collection.upsert(
                ids=[item["id"] for item in batch],
                documents=[item["document"] for item in batch],
                metadatas=[item["metadata"] for item in batch],
            )
            stored += len(batch)
            logger.info("Stored %s chunks for repo '%s'.", stored, repo_name)
        except Exception as error:
            logger.warning(
                "Batch storage failed for repo '%s'. Retrying chunks one by one. Error: %s",
                repo_name,
                error,
            )

            for item in batch:
                try:
                    collection.upsert(
                        ids=[item["id"]],
                        documents=[item["document"]],
                        metadatas=[item["metadata"]],
                    )
                    stored += 1
                except Exception as chunk_error:
                    failed += 1
                    logger.warning(
                        "Failed to store chunk '%s': %s",
                        item["id"],
                        chunk_error,
                    )

    return {
        "stored": stored,
        "failed": failed,
        "collection": _get_collection_name(repo_name),
    }


def get_collection(repo_name: str):
    """Retrieve an existing ChromaDB collection for a repository."""
    client = _get_client(repo_name)

    try:
        return client.get_collection(
            name=_get_collection_name(repo_name),
            embedding_function=_get_embedding_function(),
        )
    except Exception as error:
        raise VectorStoreError(
            f"ChromaDB collection for repo '{repo_name}' was not found."
        ) from error


def delete_collection(repo_name: str) -> None:
    """Delete a repository collection and its local ChromaDB files."""
    client = _get_client(repo_name)
    collection_name = _get_collection_name(repo_name)

    try:
        client.delete_collection(name=collection_name)
    except Exception:
        logger.info("Collection '%s' did not exist or was already removed.", collection_name)

    repo_chroma_path = _get_repo_chroma_path(repo_name)
    if repo_chroma_path.exists():
        shutil.rmtree(repo_chroma_path)


def list_collections() -> list[str]:
    """List repository names that have ChromaDB storage folders."""
    chroma_root = _get_chroma_root()

    if not chroma_root.exists():
        return []

    return sorted(
        repo_folder.name
        for repo_folder in chroma_root.iterdir()
        if repo_folder.is_dir()
    )


def get_chunk_count(repo_name: str) -> int:
    """Return the number of chunks stored for a repository."""
    collection = _get_read_collection(repo_name)
    return collection.count()


def get_chunks_by_ids(repo_name: str, chunk_ids: list[str]) -> list[dict[str, Any]]:
    """Retrieve stored chunk metadata and content by ChromaDB ids."""
    collection = _get_read_collection(repo_name)

    try:
        result = collection.get(
            ids=chunk_ids,
            include=["documents", "metadatas"],
        )
    except Exception as error:
        raise VectorStoreError("Failed to retrieve citations from ChromaDB.") from error

    ids = result.get("ids", [])
    documents = result.get("documents", [])
    metadatas = result.get("metadatas", [])
    chunks = []

    for index, chunk_id in enumerate(ids):
        metadata = metadatas[index] if index < len(metadatas) else {}
        document = documents[index] if index < len(documents) else ""

        chunks.append(
            {
                "chunk_id": metadata.get("chunk_id") or chunk_id,
                "repo_name": metadata.get("repo_name") or repo_name,
                "file_path": metadata.get("file_path", ""),
                "language": metadata.get("language", "text"),
                "start_line": int(metadata.get("start_line", 0)),
                "end_line": int(metadata.get("end_line", 0)),
                "content": document,
            }
        )

    return chunks


def get_all_chunks(repo_name: str) -> list[dict[str, Any]]:
    """Retrieve all stored chunks for a repository."""
    collection = _get_read_collection(repo_name)

    try:
        result = collection.get(include=["documents", "metadatas"])
    except Exception as error:
        raise VectorStoreError("Failed to retrieve chunks from ChromaDB.") from error

    ids = result.get("ids", [])
    documents = result.get("documents", [])
    metadatas = result.get("metadatas", [])
    chunks = []

    for index, chunk_id in enumerate(ids):
        metadata = metadatas[index] if index < len(metadatas) else {}
        document = documents[index] if index < len(documents) else ""

        chunks.append(
            {
                "chunk_id": metadata.get("chunk_id") or chunk_id,
                "repo_name": metadata.get("repo_name") or repo_name,
                "file_path": metadata.get("file_path", ""),
                "language": metadata.get("language", "text"),
                "start_line": int(metadata.get("start_line", 0)),
                "end_line": int(metadata.get("end_line", 0)),
                "content": document,
            }
        )

    return chunks


def get_collection_indexed_at(repo_name: str) -> str | None:
    """Return the last modified time for a repository's ChromaDB folder."""
    repo_chroma_path = _get_repo_chroma_path(repo_name)

    if not repo_chroma_path.exists():
        return None

    from datetime import datetime, timezone

    modified_at = datetime.fromtimestamp(
        repo_chroma_path.stat().st_mtime,
        tz=timezone.utc,
    )
    return modified_at.isoformat()


def _prepare_chunk_for_storage(repo_name: str, chunk: dict) -> dict[str, Any]:
    content = chunk.get("content") or chunk.get("text") or chunk.get("code")
    file_path = chunk.get("file_path")
    start_line = chunk.get("start_line")
    end_line = chunk.get("end_line")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("chunk content is required")

    if not file_path:
        raise ValueError("chunk file_path is required")

    if start_line is None or end_line is None:
        raise ValueError("chunk start_line and end_line are required")

    chunk_id = chunk.get("chunk_id") or _build_chunk_id(
        repo_name=repo_name,
        file_path=str(file_path),
        start_line=int(start_line),
        end_line=int(end_line),
    )

    metadata = {
        "repo_name": repo_name,
        "file_path": str(file_path),
        "language": str(chunk.get("language", "text")),
        "start_line": int(start_line),
        "end_line": int(end_line),
        "chunk_id": str(chunk_id),
    }

    return {
        "id": str(chunk_id),
        "document": content,
        "metadata": metadata,
    }


def _get_embedding_function():
    embedding_model = os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()

    try:
        from chromadb.utils import embedding_functions
    except ImportError as error:
        raise VectorStoreError(
            "ChromaDB is not installed. Run 'pip install -r requirements.txt'."
        ) from error

    if embedding_model.lower() in {"openai", "ada-002", OPENAI_EMBEDDING_MODEL}:
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise VectorStoreError(
                "OPENAI_API_KEY is required when EMBEDDING_MODEL is set to OpenAI."
            )

        return embedding_functions.OpenAIEmbeddingFunction(
            api_key=api_key,
            model_name=OPENAI_EMBEDDING_MODEL,
        )

    try:
        return embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=embedding_model,
        )
    except Exception as error:
        raise VectorStoreError(
            "Failed to initialize HuggingFace embeddings. "
            "Install sentence-transformers or choose OpenAI embeddings."
        ) from error


def _get_client(repo_name: str):
    try:
        import chromadb
    except ImportError as error:
        raise VectorStoreError(
            "ChromaDB is not installed. Run 'pip install -r requirements.txt'."
        ) from error

    repo_chroma_path = _get_repo_chroma_path(repo_name)
    repo_chroma_path.mkdir(parents=True, exist_ok=True)

    try:
        return chromadb.PersistentClient(path=str(repo_chroma_path))
    except Exception as error:
        raise VectorStoreError(
            f"Failed to open ChromaDB storage for repo '{repo_name}'."
        ) from error


def _get_read_collection(repo_name: str):
    client = _get_client(repo_name)

    try:
        return client.get_collection(name=_get_collection_name(repo_name))
    except Exception as error:
        raise VectorStoreError(
            f"ChromaDB collection for repo '{repo_name}' was not found."
        ) from error


def _get_chroma_root() -> Path:
    configured_path = os.getenv("CHROMA_DB_PATH")

    if not configured_path:
        return DEFAULT_CHROMA_DB_PATH

    path = Path(configured_path).expanduser()

    if path.is_absolute():
        return path

    if path.parts and path.parts[0] == BACKEND_DIR.name:
        return PROJECT_DIR / path

    return BACKEND_DIR / path


def _get_repo_chroma_path(repo_name: str) -> Path:
    return _get_chroma_root() / _clean_repo_name(repo_name)


def _get_collection_name(repo_name: str) -> str:
    collection_name = re.sub(r"[^A-Za-z0-9_-]", "_", _clean_repo_name(repo_name))
    collection_name = collection_name.strip("_-") or "repo"

    if len(collection_name) < 3:
        collection_name = f"{collection_name}_repo"

    collection_name = collection_name[:63].rstrip("_-")

    if not collection_name[-1].isalnum():
        collection_name = f"{collection_name}0"[:63]

    return collection_name


def _clean_repo_name(repo_name: str) -> str:
    cleaned_repo_name = repo_name.strip()

    if not cleaned_repo_name:
        raise VectorStoreError("Repository name is required for ChromaDB storage.")

    if "/" in cleaned_repo_name or "\\" in cleaned_repo_name:
        raise VectorStoreError("Repository name must not contain path separators.")

    return cleaned_repo_name


def _build_chunk_id(
    repo_name: str,
    file_path: str,
    start_line: int,
    end_line: int,
) -> str:
    safe_file_path = file_path.replace("/", "__").replace("\\", "__")
    return f"{repo_name}__{safe_file_path}__{start_line}_{end_line}"


def _chunk_items(items: list[dict[str, Any]], batch_size: int):
    for start_index in range(0, len(items), batch_size):
        yield items[start_index : start_index + batch_size]
