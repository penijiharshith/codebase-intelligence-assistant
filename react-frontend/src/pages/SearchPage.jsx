import { useState } from "react";
import { Copy, Maximize2, Search } from "lucide-react";
import { LanguageBadge } from "../components/Badges.jsx";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { GlassCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { ProgressBar } from "../components/ProgressBar.jsx";
import { repos, savedCitations, searchResults } from "../data/mockData.js";

function scoreTone(score) {
  if (score >= 85) return "success";
  if (score >= 70) return "warning";
  return "danger";
}

export function SearchPage() {
  const [topK, setTopK] = useState(5);
  const [threshold, setThreshold] = useState(60);
  const [sort, setSort] = useState("Relevance");
  const [query, setQuery] = useState("database connection pooling");
  const results = searchResults
    .filter((result) => result.similarity >= threshold)
    .slice(0, topK);

  return (
    <div>
      <PageHeader icon={Search} title="Search" subtitle="Find relevant code chunks by semantic meaning." />
      <div className="grid gap-4 lg:grid-cols-[1fr_280px]">
        <main>
          <GlassCard>
            <select className="input-dark mb-3 h-10 w-full px-3">
              {repos.map((repo) => (
                <option key={repo.id}>{repo.name}</option>
              ))}
            </select>
            <input className="input-dark h-12 w-full px-4" onChange={(event) => setQuery(event.target.value)} value={query} />
            <div className="mt-4 grid gap-4 md:grid-cols-3">
              <label className="text-sm text-app-secondary">
                Top-K
                <input className="mt-2 w-full accent-[#F0F0F0]" max="20" min="1" onChange={(event) => setTopK(Number(event.target.value))} type="range" value={topK} />
              </label>
              <label className="text-sm text-app-secondary">
                Similarity Threshold
                <input className="mt-2 w-full accent-[#F0F0F0]" max="100" min="1" onChange={(event) => setThreshold(Number(event.target.value))} type="range" value={threshold} />
              </label>
              <label className="text-sm text-app-secondary">
                Sort
                <select className="input-dark mt-2 h-9 w-full px-3" onChange={(event) => setSort(event.target.value)} value={sort}>
                  {["Relevance", "File path", "Language"].map((option) => (
                    <option key={option}>{option}</option>
                  ))}
                </select>
              </label>
            </div>
          </GlassCard>

          <div className="mt-4 space-y-3">
            {results.map((result, index) => (
              <GlassCard className="animate-fade-in" key={result.file} style={{ animationDelay: `${index * 50}ms` }}>
                <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm text-app-text">{result.file}</span>
                    <LanguageBadge language={result.language} />
                    <span className="text-xs text-app-secondary">lines {result.lines}</span>
                  </div>
                  <span className="text-sm font-semibold text-app-text">{result.similarity}%</span>
                </div>
                <ProgressBar value={result.similarity} tone={scoreTone(result.similarity)} />
                <div className="mt-3">
                  <CodeBlock code={result.snippet} language={result.language} lines={result.lines} />
                </div>
                <div className="mt-3 flex gap-2">
                  <button className="secondary-button flex items-center gap-2 px-3 py-2 text-sm" type="button"><Copy size={15} /> Copy</button>
                  <button className="secondary-button flex items-center gap-2 px-3 py-2 text-sm" type="button"><Maximize2 size={15} /> Expand</button>
                </div>
              </GlassCard>
            ))}
          </div>
        </main>

        <aside className="space-y-4">
          <GlassCard>
            <p className="font-semibold text-app-text">Search History</p>
            {["Database connection pool", "React component state management", "Error handling middleware"].map((item) => (
              <p className="mt-3 text-sm text-app-secondary" key={item}>{item}</p>
            ))}
          </GlassCard>
          <GlassCard>
            <p className="font-semibold text-app-text">Saved Citations</p>
            {savedCitations.slice(0, 3).map((citation) => (
              <p className="mt-3 text-xs text-app-secondary" key={citation.file}>{citation.file} ({citation.lines})</p>
            ))}
          </GlassCard>
        </aside>
      </div>
    </div>
  );
}
