import { useState } from "react";
import { FileCode2 } from "lucide-react";
import { LanguageBadge } from "../components/Badges.jsx";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { savedCitations } from "../data/mockData.js";

export function CitationsPage() {
  const [openFile, setOpenFile] = useState(savedCitations[0].file);
  const mostCited = savedCitations.reduce((top, citation) => (citation.count > top.count ? citation : top), savedCitations[0]);

  return (
    <div>
      <PageHeader icon={FileCode2} title="Citations" subtitle="Track evidence used by chat and semantic search." />
      <div className="grid gap-4 md:grid-cols-3">
        <StatCard label="Saved Citations" value={savedCitations.length} icon={FileCode2} color="#60A5FA" />
        <StatCard label="Files Cited" value={savedCitations.length} icon={FileCode2} color="#F0F0F0" />
        <StatCard label="Most Cited File" value={mostCited.file.split("/").pop()} icon={FileCode2} color="#22C55E" />
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        {["Export JSON", "Export CSV", "Export TXT"].map((label) => (
          <button className="secondary-button px-3 py-2 text-sm" key={label} type="button">{label}</button>
        ))}
      </div>

      <div className="mt-5 space-y-3">
        {savedCitations.map((citation) => (
          <GlassCard key={citation.file}>
            <button className="flex w-full items-center justify-between text-left" onClick={() => setOpenFile(openFile === citation.file ? "" : citation.file)} type="button">
              <span className="font-mono text-sm text-app-text">{citation.file}</span>
              <span className="text-sm text-app-secondary">{citation.count} citations</span>
            </button>
            {openFile === citation.file ? (
              <div className="mt-3">
                <div className="mb-3 flex flex-wrap items-center gap-2">
                  <LanguageBadge language={citation.language} />
                  <span className="text-xs text-app-secondary">lines {citation.lines}</span>
                  <button className="secondary-button px-2 py-1 text-xs" type="button">Save</button>
                  <button className="secondary-button px-2 py-1 text-xs" type="button">Remove</button>
                </div>
                <CodeBlock code={citation.code} language={citation.language} lines={citation.lines} />
              </div>
            ) : null}
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
