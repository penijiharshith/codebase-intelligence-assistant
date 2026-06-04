import { useMemo, useState } from "react";
import { ExternalLink, FileSearch, FolderGit2, Search, Trash2 } from "lucide-react";
import { LanguageBadge, StatusBadge } from "../components/Badges.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { repos } from "../data/mockData.js";

export function RepositoriesPage() {
  const [query, setQuery] = useState("");
  const [risk, setRisk] = useState("All");
  const filteredRepos = useMemo(
    () => repos.filter((repo) => repo.name.toLowerCase().includes(query.toLowerCase()) && (risk === "All" || repo.risk === risk)),
    [query, risk],
  );

  const totals = {
    files: repos.reduce((sum, repo) => sum + repo.files, 0),
    chunks: repos.reduce((sum, repo) => sum + repo.chunks, 0),
    findings: repos.reduce((sum, repo) => sum + repo.findings, 0),
  };

  return (
    <div>
      <PageHeader icon={FolderGit2} title="Repositories" subtitle="Browse indexed codebases and jump into analysis workflows." />
      <div className="grid gap-4 md:grid-cols-4">
        <StatCard label="Repositories" value={repos.length} icon={FolderGit2} color="#22C55E" />
        <StatCard label="Files" value={totals.files.toLocaleString()} icon={FileSearch} color="#60A5FA" />
        <StatCard label="Chunks" value={totals.chunks.toLocaleString()} icon={Search} color="#F0F0F0" />
        <StatCard label="Findings" value={totals.findings} icon={Trash2} color="#EAB308" />
      </div>

      <div className="mt-5 grid gap-3 md:grid-cols-[1fr_180px]">
        <input className="input-dark h-10 px-3" onChange={(event) => setQuery(event.target.value)} placeholder="Search repositories..." value={query} />
        <select className="input-dark h-10 px-3" onChange={(event) => setRisk(event.target.value)} value={risk}>
          {["All", "Low", "Medium", "High"].map((option) => (
            <option key={option}>{option}</option>
          ))}
        </select>
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        {filteredRepos.map((repo) => (
          <GlassCard key={repo.id}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="font-semibold text-app-text">{repo.name}</p>
                <p className="mt-1 text-sm text-app-secondary">{repo.owner}</p>
              </div>
              <StatusBadge tone="success">{repo.status}</StatusBadge>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <LanguageBadge language={repo.language} />
              <StatusBadge tone={repo.risk === "Low" ? "success" : repo.risk === "Medium" ? "warning" : "danger"}>{repo.risk} Risk</StatusBadge>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div>
                <p className="text-app-muted">Files</p>
                <p className="font-semibold text-app-text">{repo.files.toLocaleString()}</p>
              </div>
              <div>
                <p className="text-app-muted">Chunks</p>
                <p className="font-semibold text-app-text">{repo.chunks.toLocaleString()}</p>
              </div>
            </div>
            <div className="mt-4 flex gap-2">
              {[ExternalLink, FileSearch, Trash2].map((Icon, index) => (
                <button className="secondary-button flex h-8 w-8 items-center justify-center" key={`${repo.id}-${index}`} type="button">
                  <Icon size={15} />
                </button>
              ))}
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
