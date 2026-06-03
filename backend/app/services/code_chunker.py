import logging
from pathlib import Path
from typing import Any

from app.utils.file_utils import get_language_from_extension


logger = logging.getLogger(__name__)

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 100
REQUIRED_CHUNK_FIELDS = {
    "repo_name",
    "file_path",
    "language",
    "start_line",
    "end_line",
    "content",
    "chunk_id",
}


def chunk_files(
    files: list[dict],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    repo_name: str | None = None,
) -> list[dict[str, Any]]:
    """Split file-reader output into line-based chunks with metadata."""
    _validate_chunk_settings(chunk_size=chunk_size, overlap=overlap)

    chunks: list[dict[str, Any]] = []
    seen_chunk_ids: set[str] = set()

    for file_data in files:
        try:
            file_repo_name = repo_name or str(file_data["repo_name"])
            file_path = str(file_data["file_path"])
            content = file_data["content"]
        except KeyError as error:
            logger.warning("Skipping file with missing chunking field: %s", error)
            continue

        if not isinstance(content, str):
            logger.warning("Skipping file with non-text content: %s", file_path)
            continue

        lines = content.splitlines()
        total_lines = len(lines)

        if total_lines == 0:
            logger.info("Skipping empty file during chunking: %s", file_path)
            continue

        logger.info("Chunking file '%s' with %s lines.", file_path, total_lines)

        start_index = 0
        while start_index < total_lines:
            end_index = min(start_index + chunk_size, total_lines)
            chunk_lines = lines[start_index:end_index]
            start_line = start_index + 1
            end_line = start_index + len(chunk_lines)
            chunk_id = build_chunk_id(
                repo_name=file_repo_name,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
            )

            if chunk_id in seen_chunk_ids:
                logger.warning("Skipping duplicate chunk id: %s", chunk_id)
                start_index = _next_start_index(end_index, overlap, total_lines)
                continue

            chunk = {
                "repo_name": file_repo_name,
                "file_path": file_path,
                "language": file_data.get("language") or detect_language(file_path),
                "start_line": start_line,
                "end_line": end_line,
                "content": "\n".join(chunk_lines),
                "chunk_id": chunk_id,
            }

            if not is_valid_chunk(chunk):
                logger.warning("Skipping invalid chunk: %s", chunk_id)
                start_index = _next_start_index(end_index, overlap, total_lines)
                continue

            seen_chunk_ids.add(chunk_id)
            chunks.append(chunk)

            start_index = _next_start_index(end_index, overlap, total_lines)

    logger.info("Created %s chunks from %s files.", len(chunks), len(files))

    return chunks


def create_chunks(
    repo_name: str,
    files: list[dict[str, Any]],
    chunk_size_lines: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """Backward-compatible wrapper around chunk_files()."""
    return chunk_files(
        files=files,
        chunk_size=chunk_size_lines,
        overlap=overlap,
        repo_name=repo_name,
    )


def detect_language(file_path: str) -> str:
    """Return a readable language name from a supported file extension."""
    return get_language_from_extension(Path(file_path).suffix)


def build_chunk_id(
    repo_name: str,
    file_path: str,
    start_line: int,
    end_line: int,
) -> str:
    """Create a stable chunk id that can be reused on repeated indexing."""
    safe_file_path = file_path.replace("/", "__").replace("\\", "__")
    return f"{repo_name}__{safe_file_path}__{start_line}_{end_line}"


def is_valid_chunk(chunk: dict[str, Any]) -> bool:
    """Validate that a chunk has the metadata needed for vector storage."""
    if not REQUIRED_CHUNK_FIELDS.issubset(chunk):
        return False

    if not isinstance(chunk["content"], str) or not chunk["content"].strip():
        return False

    if int(chunk["start_line"]) < 1:
        return False

    if int(chunk["end_line"]) < int(chunk["start_line"]):
        return False

    return bool(chunk["chunk_id"])


def _validate_chunk_settings(chunk_size: int, overlap: int) -> None:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")

    if overlap < 0:
        raise ValueError("overlap must be 0 or greater.")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size.")


def _next_start_index(end_index: int, overlap: int, total_lines: int) -> int:
    if end_index >= total_lines:
        return total_lines

    return end_index - overlap
