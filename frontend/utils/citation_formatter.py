from datetime import datetime
from pathlib import Path


def format_citation_apa(source: dict, repo_name: str) -> str:
    """Format a code source citation in a simple APA-like style."""
    year = datetime.now().year
    return (
        f"{repo_name}/{source['file_path']}, "
        f"lines {source['start_line']}-{source['end_line']} ({year})"
    )


def format_citation_mla(source: dict, repo_name: str) -> str:
    """Format a code source citation in a simple MLA-like style."""
    year = datetime.now().year
    return (
        f'"{Path(source["file_path"]).name}." {repo_name}, '
        f"{source['file_path']}, lines {source['start_line']}-"
        f"{source['end_line']}, {year}."
    )


def format_citation_markdown(source: dict) -> str:
    """Format a compact Markdown citation."""
    file_name = Path(source["file_path"]).name
    return (
        f"[{file_name}]({source['file_path']}) "
        f"(lines {source['start_line']}-{source['end_line']})"
    )
