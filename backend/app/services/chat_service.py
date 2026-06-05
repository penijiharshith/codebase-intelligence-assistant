import logging
import os
from typing import Any

import ollama

from app.services.search_service import MAX_TOP_K, search_chunks


logger = logging.getLogger(__name__)

DEFAULT_LLM_PROVIDER = "ollama"
DEFAULT_LLM_MODEL = "qwen2.5-coder:7b"
DEFAULT_LLM_TEMPERATURE = 0.3
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_LLM_TIMEOUT_SECONDS = 180.0

SYSTEM_PROMPT = """
You are a code analysis expert. Answer questions about the codebase using the provided code chunks.
Always cite the exact file paths and line ranges where your answer comes from.
Format citations as: "Source: path/to/file.py lines 10-25".
Explain code clearly for beginners.
""".strip()


class ChatServiceError(Exception):
    """Raised when the chat answer cannot be generated."""


class InvalidQuestionError(ValueError):
    """Raised when a question is too short or empty."""


class NoRelevantChunksError(ChatServiceError):
    """Raised when semantic search does not find useful code chunks."""


class LLMConfigurationError(ChatServiceError):
    """Raised when the selected LLM provider is not configured."""


class LLMAPIError(ChatServiceError):
    """Raised when the LLM provider fails to generate an answer."""


def answer_question(repo_name: str, question: str, top_k: int = 5) -> dict:
    """Answer a codebase question using semantic search plus an LLM."""
    cleaned_repo_name = repo_name.strip()
    cleaned_question = question.strip()

    validate_chat_input(cleaned_repo_name, cleaned_question, top_k)
    logger.info(
        "Answering chat question for repo '%s' with top_k=%s: %s",
        cleaned_repo_name,
        top_k,
        cleaned_question,
    )

    search_result = search_chunks(
        repo_name=cleaned_repo_name,
        query=cleaned_question,
        top_k=top_k,
    )
    chunks = search_result["results"]

    if not chunks:
        raise NoRelevantChunksError(
            "No relevant code chunks were found. Index the repo or try a more specific question."
        )

    context = build_context(chunks)
    provider, model, temperature = get_llm_settings()
    answer = generate_llm_answer(
        provider=provider,
        model=model,
        temperature=temperature,
        context=context,
        question=cleaned_question,
    )

    return {
        "repo_name": cleaned_repo_name,
        "question": cleaned_question,
        "answer": answer,
        "sources": build_sources(chunks),
        "chunks_used": len(chunks),
        "model": model,
    }


def validate_chat_input(repo_name: str, question: str, top_k: int) -> None:
    """Validate chat input before search and LLM calls."""
    if not repo_name:
        raise InvalidQuestionError("Repository name is required.")

    if len(question) < 5:
        raise InvalidQuestionError("Question must be at least 5 characters long.")

    if not 1 <= top_k <= MAX_TOP_K:
        raise InvalidQuestionError("top_k must be between 1 and 20.")


def build_context(chunks: list[dict[str, Any]]) -> str:
    """Build a citation-rich context block for the LLM."""
    context_parts = []

    for index, chunk in enumerate(chunks, start=1):
        file_path = chunk["file_path"]
        start_line = chunk["start_line"]
        end_line = chunk["end_line"]
        language = chunk["language"]
        content = chunk["content"]

        context_parts.append(
            "\n".join(
                [
                    f"Chunk {index}",
                    f"Source: {file_path} lines {start_line}-{end_line}",
                    f"Language: {language}",
                    "Code:",
                    content,
                ]
            )
        )

    return "\n\n---\n\n".join(context_parts)


def build_sources(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return source metadata for chunks used in the answer."""
    sources = []

    for chunk in chunks:
        sources.append(
            {
                "file_path": chunk["file_path"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "language": chunk["language"],
            }
        )

    return sources


def get_llm_settings() -> tuple[str, str, float]:
    """Read LLM provider settings from environment variables."""
    provider = DEFAULT_LLM_PROVIDER
    model = os.getenv("OLLAMA_MODEL", DEFAULT_LLM_MODEL).strip()
    temperature = _get_float_env("LLM_TEMPERATURE", DEFAULT_LLM_TEMPERATURE)

    return provider, model, temperature


def generate_llm_answer(
    provider: str,
    model: str,
    temperature: float,
    context: str,
    question: str,
) -> str:
    """Generate an answer with the configured LLM provider."""
    return _clean_answer(
        generate_llm_text(
            provider=provider,
            model=model,
            temperature=temperature,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=_build_user_prompt(context=context, question=question),
            request_label="chat",
        )
    )


def generate_llm_text(
    provider: str,
    model: str,
    temperature: float,
    system_prompt: str,
    user_prompt: str,
    request_label: str,
    response_format: dict[str, str] | None = None,
) -> str:
    """Generate text with the local Ollama model."""
    if provider != "ollama":
        raise LLMConfigurationError("Only local Ollama is supported.")

    return _generate_ollama_text(
        model=model,
        temperature=temperature,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        request_label=request_label,
        response_format=response_format,
    )


def _generate_ollama_text(
    model: str,
    temperature: float,
    system_prompt: str,
    user_prompt: str,
    request_label: str,
    response_format: dict[str, str] | None = None,
) -> str:
    host = os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST).strip()

    try:
        client = ollama.Client(host=host, timeout=_get_llm_timeout_seconds())
        request_kwargs: dict[str, Any] = {
            "options": {"temperature": temperature},
        }

        if response_format:
            request_kwargs["format"] = "json"

        response = client.chat(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            **request_kwargs,
        )
        response_text = response["message"]["content"]
    except Exception as error:
        raise LLMAPIError(
            "Ollama "
            f"{request_label} request failed. Make sure Ollama is running on "
            f"{host}, OLLAMA_HOST is correct, and the configured OLLAMA_MODEL "
            "is pulled locally."
        ) from error

    return _clean_llm_text(response_text)


def _build_user_prompt(context: str, question: str) -> str:
    return "\n\n".join(
        [
            "User context:",
            context,
            "User question:",
            question,
        ]
    )


def _clean_answer(answer: str | None) -> str:
    return _clean_llm_text(answer)


def _clean_llm_text(answer: str | None) -> str:
    if not answer or not answer.strip():
        raise LLMAPIError("The LLM returned an empty answer.")

    return answer.strip()


def _get_llm_timeout_seconds() -> float:
    return _get_float_env("LLM_TIMEOUT_SECONDS", DEFAULT_LLM_TIMEOUT_SECONDS)


def _get_float_env(name: str, default: float) -> float:
    raw_value = os.getenv(name)

    if raw_value is None:
        return default

    try:
        return float(raw_value)
    except ValueError:
        logger.warning("Invalid %s value '%s'. Using %s.", name, raw_value, default)
        return default
