import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from app.security import require_api_key
from app.services.architecture_service import (
    ArchitectureNotIndexedError,
    ArchitectureServiceError,
    generate_architecture_summary,
)
from app.services.bug_finder_service import (
    BugFinderNotIndexedError,
    BugFinderServiceError,
    find_bugs,
)
from app.services.chat_service import (
    ChatServiceError,
    InvalidQuestionError,
    NoRelevantChunksError,
    answer_question,
)
from app.services.file_reader import read_repo_files_with_stats
from app.services.readme_service import (
    ReadmeNotIndexedError,
    ReadmeServiceError,
    export_readme as export_generated_readme,
    generate_readme,
)
from app.services.repo_service import (
    InvalidRepoNameError,
    InvalidRepoUrlError,
    RepoCloneError,
    RepoNotFoundError,
    delete_repository,
    get_repository_path,
    index_repository,
    import_repository,
    list_repositories,
)
from app.services.search_service import (
    InvalidSearchQueryError,
    InvalidTopKError,
    RepoNotIndexedError,
    SearchServiceError,
    get_default_top_k,
    search_chunks,
)
from app.services.security_scanner_service import (
    SecurityScannerNotIndexedError,
    SecurityScannerServiceError,
    scan_security,
)
from app.services.setup_guide_service import (
    SetupGuideNotIndexedError,
    SetupGuideServiceError,
    generate_setup_guide,
)
from app.services.vector_store import (
    VectorStoreError,
    get_all_chunks,
    get_chunks_by_ids,
    list_collections,
)


router = APIRouter(
    prefix="/api",
    tags=["repositories"],
    dependencies=[Depends(require_api_key)],
)


class ImportRepoRequest(BaseModel):
    url: str | None = None
    repo_url: str | None = None


class ImportRepoResponse(BaseModel):
    success: bool
    repo_name: str
    repo_path: str
    total_files: int
    total_chunks: int | None = None
    status: str | None = None


class IndexRepoRequest(BaseModel):
    repo_name: str


class IndexRepoResponse(BaseModel):
    repo_name: str
    total_files: int
    total_chunks: int
    chunks_stored: int
    chunks_failed: int
    embedding_status: str
    vector_db: str


class RepositorySummary(BaseModel):
    repo_name: str
    total_files: int
    total_chunks: int
    indexed_date: str | None = None
    readme_available: bool = False
    setup_guide_available: bool = False
    bug_count: int = 0
    critical_bug_count: int = 0
    vulnerability_count: int = 0
    critical_vulnerability_count: int = 0
    risk_score: int = 0


class RepositoriesResponse(BaseModel):
    total_repos: int
    repos: list[RepositorySummary]


class DeleteRepoResponse(BaseModel):
    success: bool
    repo_name: str
    message: str


class RepoFileSummary(BaseModel):
    file_path: str
    language: str
    total_lines: int
    content: str | None = None


class RepoFilesResponse(BaseModel):
    repo_name: str
    total_files: int
    skipped_files: int
    files: list[RepoFileSummary]


class SearchRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    query: str
    top_k: int | None = None
    threshold: float | None = None


class SearchResult(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    language: str
    content: str
    similarity: float
    chunk_id: str


class SearchResponse(BaseModel):
    query: str
    repo_name: str
    results: list[SearchResult]
    total_results: int


class ChatRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    question: str
    top_k: int | None = None


class ChatSource(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    language: str


class ChatResponse(BaseModel):
    repo_name: str
    question: str
    answer: str
    sources: list[ChatSource]
    chunks_used: int
    model: str


class CitationsExportRequest(BaseModel):
    chunk_ids: list[str]
    format: str = "json"
    repo_name: str | None = None


class CitationExportItem(BaseModel):
    chunk_id: str
    repo_name: str
    file_path: str
    language: str
    start_line: int
    end_line: int


class CitationsExportResponse(BaseModel):
    format: str
    citations: list[CitationExportItem]
    content: str


class ArchitectureSummaryRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    cache_architecture_summary: bool = True
    refresh: bool = False


class ArchitectureSection(BaseModel):
    framework: str | None = None
    type: str | None = None
    method: str | None = None
    description: str


class ArchitectureSummaryResponse(BaseModel):
    repo_name: str
    architecture: str
    frontend: ArchitectureSection
    backend: ArchitectureSection
    database: ArchitectureSection
    auth: ArchitectureSection
    api_style: ArchitectureSection
    main_flow: str
    patterns: list[str]
    key_files: list[str]
    generated_at: str


class GenerateReadmeRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    template: str = "comprehensive"
    cache_readme: bool = True
    refresh: bool = False


class GenerateReadmeResponse(BaseModel):
    repo_name: str
    readme_content: str
    sections: list[str]
    includes_setup: bool
    includes_api_docs: bool
    generated_at: str
    template: str
    cache_status: str


class ExportReadmeRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    format: str = "md"


class ExportReadmeResponse(BaseModel):
    success: bool
    repo_name: str
    format: str
    file_path: str
    download_link: str
    message: str
    content: str


class FindBugsRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    focus_areas: list[str] | None = None
    cache_bug_scan: bool = True
    refresh: bool = False


class BugFinding(BaseModel):
    id: str
    description: str
    severity: str
    file_path: str
    start_line: int
    end_line: int
    why: str
    suggested_fix: str
    category: str


class FindBugsResponse(BaseModel):
    repo_name: str
    bugs_found: int
    critical: int
    high: int
    medium: int
    low: int
    bugs: list[BugFinding]
    focus_areas: list[str]
    analyzed_at: str
    cache_status: str


class SecurityScanRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    scan_types: list[str] | None = None
    cache_security_scan: bool = True
    refresh: bool = False


class SecurityVulnerability(BaseModel):
    id: str
    name: str
    severity: str
    cwe: str
    file_path: str
    start_line: int
    end_line: int
    description: str
    risk: str
    fix: str
    category: str


class SecurityScanResponse(BaseModel):
    repo_name: str
    vulnerabilities_found: int
    critical: int
    high: int
    medium: int
    low: int
    risk_score: int
    vulnerabilities: list[SecurityVulnerability]
    scan_types: list[str]
    scanned_at: str
    cache_status: str


class SetupGuideRequest(BaseModel):
    repo_name: str | None = None
    repo_id: str | None = None
    cache_setup_guide: bool = True
    refresh: bool = False


class SetupGuideResponse(BaseModel):
    repo_name: str
    setup_guide: str
    sections: dict[str, Any]
    total_estimated_time: str
    difficulty: str
    generated_at: str
    cache_status: str


@router.post(
    "/import",
    response_model=ImportRepoResponse,
    status_code=status.HTTP_200_OK,
)
def import_repo(request: ImportRepoRequest) -> ImportRepoResponse:
    """Import and index a GitHub repository."""
    url = request.url or request.repo_url
    if not url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="url or repo_url is required.",
        )
    try:
        repo_data = import_repository(url)
        index_data = index_repository(repo_data["repo_name"])
    except InvalidRepoUrlError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoCloneError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    except (InvalidRepoNameError, RepoNotFoundError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return ImportRepoResponse(
        success=True,
        repo_name=repo_data["repo_name"],
        repo_path=repo_data["repo_path"],
        total_files=index_data["total_files"],
        total_chunks=index_data["total_chunks"],
        status="indexed" if index_data["embedding_status"] == "success" else index_data["embedding_status"],
    )


@router.post(
    "/index-repo",
    response_model=IndexRepoResponse,
    status_code=status.HTTP_200_OK,
)
def index_repo(request: IndexRepoRequest) -> IndexRepoResponse:
    """Read a repository, create code chunks, and store them in ChromaDB."""
    try:
        index_data = index_repository(request.repo_name)
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    return IndexRepoResponse(**index_data)


@router.get(
    "/repos",
    response_model=RepositoriesResponse,
    status_code=status.HTTP_200_OK,
)
def list_repos() -> RepositoriesResponse:
    """List all imported repositories and their indexing status."""
    repositories = [RepositorySummary(**repo) for repo in list_repositories()]

    return RepositoriesResponse(
        total_repos=len(repositories),
        repos=repositories,
    )


@router.post(
    "/repos/{repo_name}/delete",
    response_model=DeleteRepoResponse,
    status_code=status.HTTP_200_OK,
)
def delete_repo(repo_name: str) -> DeleteRepoResponse:
    """Delete an imported repository and its vector database data."""
    try:
        delete_result = delete_repository(repo_name)
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    return DeleteRepoResponse(**delete_result)


@router.delete(
    "/repos/{id}",
    response_model=DeleteRepoResponse,
    status_code=status.HTTP_200_OK,
)
def delete_repo_for_react(id: str) -> DeleteRepoResponse:
    """Delete an imported repository using the React dashboard REST route."""
    return delete_repo(id)


@router.get(
    "/repos/{id}/files",
    response_model=RepoFilesResponse,
    status_code=status.HTTP_200_OK,
)
def list_repo_files(id: str) -> RepoFilesResponse:
    """List valid files in an imported repository with read-only contents."""
    repo_name = id
    try:
        repo_path = get_repository_path(repo_name)
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    read_result = read_repo_files_with_stats(str(repo_path))
    files = [
        RepoFileSummary(
            file_path=file_data["file_path"],
            language=file_data["language"],
            total_lines=file_data["total_lines"],
            content=file_data.get("content"),
        )
        for file_data in read_result["files"]
    ]

    return RepoFilesResponse(
        repo_name=repo_name.strip(),
        total_files=read_result["total_files"],
        skipped_files=read_result["skipped_files"],
        files=files,
    )


@router.post(
    "/search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
)
def search_repo(request: SearchRequest) -> SearchResponse:
    """Search indexed code chunks and return file citations."""
    top_k = request.top_k if request.top_k is not None else get_default_top_k()
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        search_result = search_chunks(
            repo_name=repo_name,
            query=request.query,
            top_k=top_k,
        )
    except (InvalidRepoNameError, InvalidSearchQueryError, InvalidTopKError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except RepoNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except SearchServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return SearchResponse(**search_result)


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
)
def chat_with_repo(request: ChatRequest) -> ChatResponse:
    """Answer a codebase question using semantic search and an LLM."""
    top_k = request.top_k if request.top_k is not None else get_default_top_k()
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        chat_result = answer_question(
            repo_name=repo_name,
            question=request.question,
            top_k=top_k,
        )
    except (InvalidRepoNameError, InvalidQuestionError, InvalidTopKError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except (RepoNotIndexedError, NoRelevantChunksError) as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except (SearchServiceError, ChatServiceError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return ChatResponse(**chat_result)


@router.post(
    "/architecture-summary",
    response_model=ArchitectureSummaryResponse,
    status_code=status.HTTP_200_OK,
)
def architecture_summary(
    request: ArchitectureSummaryRequest,
) -> ArchitectureSummaryResponse:
    """Generate an AI-assisted architecture summary for an indexed repository."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        summary = generate_architecture_summary(
            repo_name=repo_name,
            cache_architecture_summary=request.cache_architecture_summary,
            refresh=request.refresh,
        )
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ArchitectureNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except (ArchitectureServiceError, ChatServiceError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return ArchitectureSummaryResponse(**summary)


@router.post(
    "/architecture",
    response_model=ArchitectureSummaryResponse,
    status_code=status.HTTP_200_OK,
)
def architecture_summary_for_react(
    request: ArchitectureSummaryRequest,
) -> ArchitectureSummaryResponse:
    """React dashboard alias for architecture summaries."""
    return architecture_summary(request)


@router.post(
    "/generate-readme",
    response_model=GenerateReadmeResponse,
    status_code=status.HTTP_200_OK,
)
def readme_generation(request: GenerateReadmeRequest) -> GenerateReadmeResponse:
    """Generate a professional README for an indexed repository."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        readme_result = generate_readme(
            repo_name=repo_name,
            template=request.template,
            cache_readme=request.cache_readme,
            refresh=request.refresh,
        )
    except (InvalidRepoNameError, ReadmeServiceError) as error:
        if isinstance(error, ReadmeNotIndexedError):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(error),
            ) from error

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ArchitectureNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except (ArchitectureServiceError, ChatServiceError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return GenerateReadmeResponse(**readme_result)


@router.post(
    "/readme",
    response_model=GenerateReadmeResponse,
    status_code=status.HTTP_200_OK,
)
def readme_generation_for_react(request: GenerateReadmeRequest) -> GenerateReadmeResponse:
    """React dashboard alias for README generation."""
    return readme_generation(request)


@router.post(
    "/export-readme",
    response_model=ExportReadmeResponse,
    status_code=status.HTTP_200_OK,
)
def readme_export(request: ExportReadmeRequest) -> ExportReadmeResponse:
    """Save the generated README to the repo and return export content."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        export_result = export_generated_readme(
            repo_name=repo_name,
            export_format=request.format,
        )
    except (InvalidRepoNameError, ReadmeServiceError) as error:
        if isinstance(error, ReadmeNotIndexedError):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(error),
            ) from error

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ArchitectureNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except (ArchitectureServiceError, ChatServiceError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return ExportReadmeResponse(**export_result)


@router.post(
    "/setup-guide",
    response_model=SetupGuideResponse,
    status_code=status.HTTP_200_OK,
)
def setup_guide(request: SetupGuideRequest) -> SetupGuideResponse:
    """Generate a step-by-step setup guide for an indexed repository."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        guide_result = generate_setup_guide(
            repo_name=repo_name,
            cache_setup_guide=request.cache_setup_guide,
            refresh=request.refresh,
        )
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except SetupGuideNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except SetupGuideServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except (ArchitectureServiceError, ChatServiceError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return SetupGuideResponse(**guide_result)


@router.post(
    "/setup",
    response_model=SetupGuideResponse,
    status_code=status.HTTP_200_OK,
)
def setup_guide_for_react(request: SetupGuideRequest) -> SetupGuideResponse:
    """React dashboard alias for setup guide generation."""
    return setup_guide(request)


@router.post(
    "/find-bugs",
    response_model=FindBugsResponse,
    status_code=status.HTTP_200_OK,
)
def bug_finder(request: FindBugsRequest) -> FindBugsResponse:
    """Analyze indexed code chunks for likely bugs and reliability issues."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        bug_result = find_bugs(
            repo_name=repo_name,
            focus_areas=request.focus_areas,
            cache_bug_scan=request.cache_bug_scan,
            refresh=request.refresh,
        )
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except BugFinderNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except BugFinderServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except ChatServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return FindBugsResponse(**bug_result)


@router.post(
    "/bugs",
    response_model=FindBugsResponse,
    status_code=status.HTTP_200_OK,
)
def bug_finder_for_react(request: FindBugsRequest) -> FindBugsResponse:
    """React dashboard alias for bug analysis."""
    return bug_finder(request)


@router.post(
    "/security-scan",
    response_model=SecurityScanResponse,
    status_code=status.HTTP_200_OK,
)
def security_scan(request: SecurityScanRequest) -> SecurityScanResponse:
    """Scan indexed code and config files for common security vulnerabilities."""
    repo_name = _get_request_repo_name(request)

    try:
        get_repository_path(repo_name)
        scan_result = scan_security(
            repo_name=repo_name,
            scan_types=request.scan_types,
            cache_security_scan=request.cache_security_scan,
            refresh=request.refresh,
        )
    except InvalidRepoNameError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except RepoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except SecurityScannerNotIndexedError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except SecurityScannerServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except ChatServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    return SecurityScanResponse(**scan_result)


@router.post(
    "/security",
    response_model=SecurityScanResponse,
    status_code=status.HTTP_200_OK,
)
def security_scan_for_react(request: SecurityScanRequest) -> SecurityScanResponse:
    """React dashboard alias for security scanning."""
    return security_scan(request)


@router.get(
    "/citations",
    status_code=status.HTTP_200_OK,
)
def list_citations(repo_name: str | None = None) -> list[dict[str, Any]]:
    """List stored chunk citations for the React dashboard."""
    return _collect_citations(repo_name)


@router.delete(
    "/citations/{id}",
    status_code=status.HTTP_200_OK,
)
def delete_citation(id: str) -> dict[str, Any]:
    """Acknowledge citation deletion for dashboard session state."""
    return {
        "success": True,
        "id": id,
        "message": "Citation removed from the dashboard session.",
    }


@router.get(
    "/citations/export",
    status_code=status.HTTP_200_OK,
)
def export_citations_for_react(
    format: str = "json",
    repo_name: str | None = None,
) -> Response:
    """Export citations in JSON, CSV, or TXT for the React dashboard."""
    export_format = format.lower()

    if export_format not in {"json", "csv", "txt"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="format must be one of: json, csv, txt.",
        )

    citations = _collect_citations(repo_name)

    if export_format == "json":
        return Response(
            content=json.dumps(citations, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="citations.json"'},
        )

    if export_format == "csv":
        import csv
        from io import StringIO

        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "repo_name", "file", "language", "line_start", "line_end"])

        for citation in citations:
            writer.writerow(
                [
                    citation["id"],
                    citation["repo_name"],
                    citation["file"],
                    citation["language"],
                    citation["line_start"],
                    citation["line_end"],
                ]
            )

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="citations.csv"'},
        )

    content = "\n".join(
        f'{citation["repo_name"]}/{citation["file"]} lines {citation["line_start"]}-{citation["line_end"]}'
        for citation in citations
    )
    return Response(
        content=content,
        media_type="text/plain",
        headers={"Content-Disposition": 'attachment; filename="citations.txt"'},
    )


@router.post(
    "/citations-export",
    response_model=CitationsExportResponse,
    status_code=status.HTTP_200_OK,
)
def export_citations(request: CitationsExportRequest) -> CitationsExportResponse:
    """Export chunk citations from ChromaDB in JSON, CSV, or TXT format."""
    if not request.chunk_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one chunk_id is required.",
        )

    export_format = request.format.lower()

    if export_format not in {"json", "csv", "txt"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="format must be one of: json, csv, txt.",
        )

    repo_name = request.repo_name or _infer_repo_name_from_chunk_id(request.chunk_ids[0])

    try:
        chunks = get_chunks_by_ids(repo_name, request.chunk_ids)
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    citations = [
        CitationExportItem(
            chunk_id=chunk["chunk_id"],
            repo_name=chunk["repo_name"],
            file_path=chunk["file_path"],
            language=chunk["language"],
            start_line=chunk["start_line"],
            end_line=chunk["end_line"],
        )
        for chunk in chunks
    ]

    return CitationsExportResponse(
        format=export_format,
        citations=citations,
        content=_format_export_content(citations, export_format),
    )


def _get_request_repo_name(request: BaseModel) -> str:
    repo_name = getattr(request, "repo_name", None) or getattr(request, "repo_id", None)

    if not repo_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="repo_name or repo_id is required.",
        )

    return repo_name


def _collect_citations(repo_name: str | None = None) -> list[dict[str, Any]]:
    repo_names = [repo_name] if repo_name else list_collections()
    citations: list[dict[str, Any]] = []

    for current_repo_name in repo_names:
        if not current_repo_name:
            continue

        try:
            chunks = get_all_chunks(current_repo_name)
        except VectorStoreError:
            continue

        for chunk in chunks:
            citations.append(
                {
                    "id": chunk["chunk_id"],
                    "chunk_id": chunk["chunk_id"],
                    "repo_name": chunk["repo_name"],
                    "repo_id": chunk["repo_name"],
                    "file": chunk["file_path"],
                    "file_path": chunk["file_path"],
                    "language": chunk["language"],
                    "line_start": chunk["start_line"],
                    "line_end": chunk["end_line"],
                    "start_line": chunk["start_line"],
                    "end_line": chunk["end_line"],
                    "snippet": chunk["content"],
                    "content": chunk["content"],
                }
            )

    return citations


def _infer_repo_name_from_chunk_id(chunk_id: str) -> str:
    if "__" not in chunk_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="repo_name is required when chunk_id does not include a repo prefix.",
        )

    return chunk_id.split("__", 1)[0]


def _format_export_content(citations: list[CitationExportItem], export_format: str) -> str:
    if export_format == "json":
        import json

        return json.dumps([citation.dict() for citation in citations], indent=2)

    if export_format == "csv":
        import csv
        from io import StringIO

        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["chunk_id", "repo_name", "file_path", "language", "start_line", "end_line"])

        for citation in citations:
            writer.writerow(
                [
                    citation.chunk_id,
                    citation.repo_name,
                    citation.file_path,
                    citation.language,
                    citation.start_line,
                    citation.end_line,
                ]
            )

        return output.getvalue()

    return "\n".join(
        (
            f"{citation.repo_name}/{citation.file_path} "
            f"lines {citation.start_line}-{citation.end_line}"
        )
        for citation in citations
    )
