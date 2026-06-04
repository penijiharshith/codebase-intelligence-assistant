export const repos = [
  {
    id: "backend-api",
    name: "acme/backend-api",
    owner: "acme",
    files: 156,
    chunks: 1250,
    findings: 12,
    language: "Python",
    status: "Indexed",
    risk: "Low",
    indexedAt: "2 min ago",
  },
  {
    id: "frontend-app",
    name: "team/frontend-app",
    owner: "team",
    files: 241,
    chunks: 980,
    findings: 45,
    language: "TypeScript",
    status: "Indexed",
    risk: "Medium",
    indexedAt: "1 hour ago",
  },
  {
    id: "ml-pipeline",
    name: "user/ml-pipeline",
    owner: "user",
    files: 89,
    chunks: 620,
    findings: 8,
    language: "Python",
    status: "Indexed",
    risk: "High",
    indexedAt: "3 hours ago",
  },
];

export const files = [
  {
    path: "backend/app/main.py",
    language: "Python",
    lines: 142,
    cited: 4,
    content: `from fastapi import FastAPI\nfrom app.routes import auth, repo\n\napp = FastAPI(title="Codebase Intelligence Assistant API")\napp.include_router(auth.router)\napp.include_router(repo.router)\n\n@app.get("/health")\ndef health():\n    return {"status": "ok"}`,
  },
  {
    path: "backend/app/routes/auth.py",
    language: "Python",
    lines: 213,
    cited: 9,
    content: `def authenticate(request):\n    token = request.headers.get("Authorization")\n    if not token:\n        raise Unauthorized("Missing token")\n    user = verify_token(token)\n    return user`,
  },
  {
    path: "backend/app/database.py",
    language: "Python",
    lines: 98,
    cited: 5,
    content: `class DatabasePool:\n    def __init__(self, url):\n        self.url = url\n        self.pool = create_pool(url, min_size=2, max_size=10)\n\n    def session(self):\n        return self.pool.acquire()`,
  },
  {
    path: "frontend/src/helpers.ts",
    language: "TypeScript",
    lines: 76,
    cited: 1,
    content: `export function formatCitation(path: string, start: number, end: number) {\n  return \`\${path} lines \${start}-\${end}\`;\n}`,
  },
  {
    path: "frontend/src/Dashboard.tsx",
    language: "TypeScript",
    lines: 188,
    cited: 2,
    content: `export function Dashboard() {\n  return <main className="dashboard">Repository intelligence</main>;\n}`,
  },
];

export const chatTurns = [
  {
    role: "user",
    text: "How does authentication work?",
  },
  {
    role: "assistant",
    text: "Authentication is handled by middleware that reads the Authorization header, validates the token, and attaches the resolved user to the request context before protected routes execute.",
    citations: [
      {
        file: "backend/app/routes/auth.py",
        language: "Python",
        lines: "45-89",
        snippet: `token = request.headers.get("Authorization")\nuser = verify_token(token)\nrequest.state.user = user`,
      },
      {
        file: "backend/app/main.py",
        language: "Python",
        lines: "12-30",
        snippet: `app.include_router(auth.router)\napp.add_middleware(AuthMiddleware)`,
      },
    ],
  },
  {
    role: "user",
    text: "Where is database connection pooling configured?",
  },
  {
    role: "assistant",
    text: "The pool is created in the database module with minimum and maximum connection bounds. Route handlers request sessions through the pool wrapper instead of opening raw connections.",
    citations: [
      {
        file: "backend/app/database.py",
        language: "Python",
        lines: "16-42",
        snippet: `self.pool = create_pool(url, min_size=2, max_size=10)\nreturn self.pool.acquire()`,
      },
    ],
  },
];

export const searchResults = [
  {
    file: "backend/app/database.py",
    language: "Python",
    lines: "16-42",
    similarity: 94,
    snippet: `class DatabasePool:\n    def __init__(self, url):\n        self.pool = create_pool(url, min_size=2, max_size=10)\n\n    def session(self):\n        return self.pool.acquire()`,
  },
  {
    file: "backend/app/routes/users.py",
    language: "Python",
    lines: "77-105",
    similarity: 87,
    snippet: `with database.session() as session:\n    user = session.query(User).filter(User.id == user_id).first()\n    return user`,
  },
  {
    file: "backend/app/services/repo_service.py",
    language: "Python",
    lines: "120-160",
    similarity: 79,
    snippet: `def index_repository(repo_name):\n    files = read_repo_files(repo_name)\n    chunks = chunk_files(files)\n    return vector_store.store_chunks(repo_name, chunks)`,
  },
  {
    file: "frontend/src/helpers.ts",
    language: "TypeScript",
    lines: "10-25",
    similarity: 71,
    snippet: `export const formatResult = (path: string, score: number) => ({\n  path,\n  score,\n  label: \`\${score}% match\`,\n});`,
  },
  {
    file: "README.md",
    language: "Markdown",
    lines: "44-62",
    similarity: 63,
    snippet: `## Database\nThe backend uses pooled database sessions for route handlers and background indexing tasks.`,
  },
];

export const savedCitations = [
  {
    file: "backend/app/routes/auth.py",
    language: "Python",
    lines: "45-89",
    count: 5,
    code: `token = request.headers.get("Authorization")\nuser = verify_token(token)`,
  },
  {
    file: "backend/app/database.py",
    language: "Python",
    lines: "16-42",
    count: 3,
    code: `self.pool = create_pool(url, min_size=2, max_size=10)`,
  },
  {
    file: "frontend/src/Dashboard.tsx",
    language: "TypeScript",
    lines: "21-44",
    count: 2,
    code: `return <RepositoryDashboard repos={repos} />;`,
  },
];

export const bugs = [
  {
    title: "Null reference in auth middleware",
    severity: "Critical",
    file: "backend/app/routes/auth.py",
    line: "74",
    description: "Token verification may return null but the user object is accessed immediately.",
    fix: `if user is None:\n    raise Unauthorized("Invalid token")`,
  },
  {
    title: "SQL injection in search handler",
    severity: "High",
    file: "backend/app/routes/search.py",
    line: "118",
    description: "Search query is interpolated directly into SQL text.",
    fix: `cursor.execute("SELECT * FROM docs WHERE body LIKE %s", (pattern,))`,
  },
  {
    title: "Memory leak in WebSocket",
    severity: "Medium",
    file: "backend/app/ws.py",
    line: "52",
    description: "Disconnected clients are not removed from the active connection set.",
    fix: `finally:\n    active_connections.discard(websocket)`,
  },
];

export const vulnerabilities = [
  {
    title: "Hardcoded credentials",
    severity: "Critical",
    file: "backend/app/config.py",
    explanation: "A credential-like string is assigned directly in source code.",
    recommendation: "Move credentials into environment variables and rotate the exposed value.",
  },
  {
    title: "Outdated dependency CVE",
    severity: "High",
    file: "requirements.txt",
    explanation: "A pinned dependency version has known security advisories.",
    recommendation: "Upgrade to the patched version and run the test suite.",
  },
  {
    title: "Missing rate limiting",
    severity: "Medium",
    file: "backend/app/routes/chat.py",
    explanation: "The chat endpoint can be called repeatedly without throttling.",
    recommendation: "Add per-user and per-IP request limits.",
  },
];

export const readmeMarkdown = `# Codebase Intelligence Assistant

AI-powered repository analysis with semantic search, cited chat, architecture summaries, and setup guidance.

## Features
- Import GitHub repositories
- Index source files into searchable chunks
- Ask codebase-aware questions with citations
- Generate architecture and setup documentation

## Quick Start
\`\`\`bash
npm install
npm run dev
\`\`\``;

export const setupSteps = [
  "Prerequisites: Node.js 18+, Python 3.11+",
  "Clone repository",
  "Install dependencies",
  "Configure environment variables",
  "Verify installation",
];
