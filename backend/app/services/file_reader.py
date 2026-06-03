import logging
import os
from pathlib import Path
from typing import Any

from app.utils.file_utils import get_language_from_extension, should_ignore_file


logger = logging.getLogger(__name__)


def read_repo_files(repo_path: str) -> list[dict]:
    """Read all valid code files from a cloned repository."""
    result = read_repo_files_with_stats(repo_path)
    return result["files"]


def read_repo_files_with_stats(repo_path: str) -> dict[str, Any]:
    """Read valid files and return both successful and skipped counts."""
    repo_root = Path(repo_path).resolve()
    files: list[dict] = []
    skipped_files = 0

    if not repo_root.is_dir():
        logger.warning("Repository path does not exist or is not a directory: %s", repo_root)
        return {"files": files, "total_files": 0, "skipped_files": 0}

    for current_folder, folder_names, file_names in os.walk(repo_root):
        current_path = Path(current_folder)

        # Keep os.walk out of ignored folders like .git, node_modules, and venv.
        folder_names[:] = [
            folder_name
            for folder_name in folder_names
            if not _should_skip_directory(repo_root, current_path, folder_name)
        ]

        for file_name in file_names:
            file_path = current_path / file_name
            relative_file_path = file_path.relative_to(repo_root)

            if should_ignore_file(relative_file_path):
                continue

            try:
                content = _read_text_file(file_path)
            except UnicodeDecodeError:
                skipped_files += 1
                logger.warning("Skipped unreadable file: %s", relative_file_path)
                continue
            except OSError as error:
                skipped_files += 1
                logger.warning("Skipped file %s: %s", relative_file_path, error)
                continue
            except ValueError as error:
                skipped_files += 1
                logger.warning("Skipped binary file %s: %s", relative_file_path, error)
                continue

            files.append(
                {
                    "file_path": relative_file_path.as_posix(),
                    "language": get_language_from_extension(file_path.suffix),
                    "content": content,
                    "total_lines": _count_lines(content),
                }
            )

    return {
        "files": files,
        "total_files": len(files),
        "skipped_files": skipped_files,
    }


def _should_skip_directory(
    repo_root: Path,
    current_path: Path,
    folder_name: str,
) -> bool:
    folder_path = current_path / folder_name
    relative_folder_path = folder_path.relative_to(repo_root)

    # Add a valid dummy filename so should_ignore_file checks ignored path parts.
    return should_ignore_file(relative_folder_path / "placeholder.py")


def _read_text_file(file_path: Path) -> str:
    file_bytes = file_path.read_bytes()

    if _looks_binary(file_bytes):
        raise ValueError("file contains binary data")

    return file_bytes.decode("utf-8")


def _looks_binary(file_bytes: bytes) -> bool:
    return b"\0" in file_bytes[:1024]


def _count_lines(content: str) -> int:
    if not content:
        return 0

    return len(content.splitlines())
