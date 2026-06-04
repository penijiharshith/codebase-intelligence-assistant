import { useState } from "react";
import { Bug, ChevronDown, FileJson } from "lucide-react";
import { SeverityBadge } from "../components/Badges.jsx";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { bugs, repos } from "../data/mockData.js";

export function BugFinderPage() {
  const [open, setOpen] = useState(bugs[0].title);
  const counts = { Critical: 1, High: 1, Medium: 1, Low: 0 };

  return (
    <div>
      <PageHeader icon={Bug} title="Bug Finder" subtitle="Scan indexed code for correctness and reliability risks." />
      <div className="grid gap-3 md:grid-cols-[1fr_180px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <button className="primary-button h-10 px-4" type="button">Run Bug Scan</button>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-4">
        <StatCard label="Critical" value={counts.Critical} icon={Bug} color="#EF4444" />
        <StatCard label="High" value={counts.High} icon={Bug} color="#F97316" />
        <StatCard label="Medium" value={counts.Medium} icon={Bug} color="#EAB308" />
        <StatCard label="Low" value={counts.Low} icon={Bug} color="#22C55E" />
      </div>
      <div className="mt-5 space-y-3">
        {bugs.map((bug) => (
          <GlassCard key={bug.title}>
            <button className="flex w-full items-center justify-between gap-3 text-left" onClick={() => setOpen(open === bug.title ? "" : bug.title)} type="button">
              <span className="font-semibold text-app-text">{bug.title}</span>
              <ChevronDown className={open === bug.title ? "rotate-180 transition" : "transition"} size={16} />
            </button>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <SeverityBadge severity={bug.severity} />
              <span className="font-mono text-xs text-app-secondary">{bug.file}:{bug.line}</span>
            </div>
            {open === bug.title ? (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-app-secondary">{bug.description}</p>
                <CodeBlock code={bug.fix} language="text" />
                <button className="secondary-button px-3 py-2 text-sm" type="button">Open File</button>
              </div>
            ) : null}
          </GlassCard>
        ))}
      </div>
      <div className="mt-5 flex gap-2">
        <button className="secondary-button px-3 py-2 text-sm" type="button"><FileJson size={15} className="inline" /> Export JSON</button>
        <button className="secondary-button px-3 py-2 text-sm" type="button"><FileJson size={15} className="inline" /> Export CSV</button>
      </div>
    </div>
  );
}
