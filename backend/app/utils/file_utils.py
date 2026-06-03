from pathlib import Path


EXTENSION_LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescriptreact",
    ".jsx": "javascriptreact",
    ".java": "java",
    ".md": "markdown",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".sql": "sql",
    ".html": "html",
    ".css": "css",
    ".php": "php",
}

IGNORED_PATH_PARTS = {
    "node_modules",
    ".git",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
}

ALLOWED_FILE_EXTENSIONS = set(EXTENSION_LANGUAGE_MAP)


def get_language_from_extension(extension: str) -> str:
    """Return a readable language name for a file extension."""
    normalized_extension = extension.lower()

    if normalized_extension and not normalized_extension.startswith("."):
        normalized_extension = f".{normalized_extension}"

    return EXTENSION_LANGUAGE_MAP.get(normalized_extension, "text")


def is_valid_file_type(filename: str | Path) -> bool:
    """Return True when a file has an extension the app can analyze."""
    return Path(filename).suffix.lower() in ALLOWED_FILE_EXTENSIONS


def should_ignore_file(file_path: str | Path) -> bool:
    """Return True when a file should be skipped during analysis."""
    path = Path(file_path)

    # Ignore files inside generated, dependency, or environment folders.
    if any(path_part in IGNORED_PATH_PARTS for path_part in path.parts):
        return True

    # Only count file types that are useful for the first version of analysis.
    return not is_valid_file_type(path)


def should_ignore_directory(directory_name: str) -> bool:
    """Return True when a folder should not be searched."""
    return directory_name in IGNORED_PATH_PARTS
