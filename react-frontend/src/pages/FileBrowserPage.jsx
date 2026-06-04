import { useState } from "react";
import { ChevronDown, Files } from "lucide-react";
import { LanguageBadge, StatusBadge } from "../components/Badges.jsx";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { files, repos } from "../data/mockData.js";

export function FileBrowserPage() {
  const [expanded, setExpanded] = useState(files[0].path);
  const [query, setQuery] = useState("");
  const visibleFiles = files.filter((file) => file.path.toLowerCase().includes(query.toLowerCase()));

  return (
    <div>
      <PageHeader icon={Files} title="File Browser" subtitle="Inspect valid indexed source files and code content." />
      <div className="grid gap-3 md:grid-cols-2">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <input className="input-dark h-10 px-3" onChange={(event) => setQuery(event.target.value)} placeholder="Search files..." value={query} />
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <StatCard label="Total Files" value={visibleFiles.length} icon={Files} color="#60A5FA" />
        <StatCard label="Skipped Files" value="3" icon={Files} color="#EAB308" />
      </div>
      <div className="mt-5 overflow-hidden rounded-lg border border-app-border">
        {visibleFiles.map((file, index) => (
          <div className={index % 2 === 0 ? "bg-app-card" : "bg-app-sidebar"} key={file.path}>
            <button
              className="flex w-full items-center gap-3 px-4 py-3 text-left"
              onClick={() => setExpanded(expanded === file.path ? "" : file.path)}
              type="button"
            >
              <ChevronDown className={expanded === file.path ? "rotate-180 transition" : "transition"} size={16} />
              <span className="flex-1 font-mono text-sm text-app-text">{file.path}</span>
              <LanguageBadge language={file.language} />
              <span className="text-sm text-app-secondary">{file.lines} lines</span>
              <StatusBadge tone="info">cited {file.cited}</StatusBadge>
            </button>
            {expanded === file.path ? (
              <div className="border-t border-app-divider px-4 pb-4">
                <CodeBlock code={file.content} language={file.language} />
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}
