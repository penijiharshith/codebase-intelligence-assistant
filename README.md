# Codebase Intelligence Assistant

FastAPI and Streamlit app for importing repositories, indexing code chunks, searching semantically, and chatting with cited code sources.

## Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Frontend

From the project root:

```bash
pip install -r frontend/requirements.txt
streamlit run frontend/app.py
```

The frontend reads `BACKEND_URL` from `frontend/.env`.

## Citations

The Streamlit app includes a Citations page that tracks sources from Chat and Search during the current session. It supports grouped citation history, JSON/CSV export, copy buttons, and backend export through `POST /api/citations-export`.

## Architecture Summary

The Architecture page generates a cached AI summary for indexed repositories, including frontend/backend framework detection, API style, database/auth signals, main data flow, architecture patterns, key files, Markdown copy, and PDF export.

## README Generator

The README page generates project documentation from indexed code, architecture summaries, dependencies, environment variables, setup hints, and detected API routes. It supports comprehensive, quick-start, and API-focused templates, plus Markdown/HTML downloads and saving `GENERATED_README.md` back into the cloned repository.

## Bug Finder

The Bug Finder page scans indexed repositories for likely bugs, groups findings by severity, links each issue back to the File Browser, and exports bug reports as JSON or CSV.

## Security Scanner

The Security page scans indexed code and repository config files for hardcoded secrets, injection risks, authentication issues, CORS problems, vulnerable dependency signals, and related OWASP-style findings. It includes severity grouping, CWE links, risk scoring, and JSON/PDF report export.

## Setup Guide

The Setup Guide page generates step-by-step installation and configuration instructions from detected frameworks, dependency files, env vars, Docker/Makefile signals, startup commands, and architecture context. It includes Quick Start, Full Guide, and interactive Checklist views with copyable commands and PDF export.
