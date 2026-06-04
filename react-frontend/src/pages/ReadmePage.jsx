import { useState } from "react";
import { BookOpen, Download } from "lucide-react";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { TabBar } from "../components/TabBar.jsx";
import { readmeMarkdown, repos } from "../data/mockData.js";

export function ReadmePage() {
  const [template, setTemplate] = useState("Comprehensive");
  const [tab, setTab] = useState("Preview");

  return (
    <div>
      <PageHeader icon={BookOpen} title="README Generator" subtitle="Generate professional project documentation from code." />
      <div className="grid gap-3 md:grid-cols-[1fr_260px_200px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <select className="input-dark h-10 px-3" onChange={(event) => setTemplate(event.target.value)} value={template}>
          {["Comprehensive", "Quick Start", "API Docs"].map((option) => (
            <option key={option}>{option}</option>
          ))}
        </select>
        <button className="primary-button h-10 px-4" type="button">Generate README</button>
      </div>

      <div className="mt-5 grid gap-4 md:grid-cols-3">
        <StatCard label="Template" value={template} icon={BookOpen} color="#F0F0F0" />
        <StatCard label="Sections" value="9" icon={BookOpen} color="#60A5FA" />
        <StatCard label="Cache" value="Fresh" icon={BookOpen} color="#22C55E" />
      </div>

      <div className="mt-5 overflow-hidden rounded-lg border border-app-border">
        <TabBar active={tab} onChange={setTab} tabs={["Preview", "Raw", "Sections"]} />
        <div className="bg-app-card p-4">
          {tab === "Preview" ? (
            <article className="prose prose-invert max-w-none text-app-secondary">
              <h1 className="text-2xl font-bold text-app-text">Codebase Intelligence Assistant</h1>
              <p>AI-powered repository analysis with semantic search, cited chat, architecture summaries, and setup guidance.</p>
              <h2 className="text-lg font-semibold text-app-text">Features</h2>
              <ul className="list-disc pl-5">
                <li>Import GitHub repositories</li>
                <li>Index files into searchable chunks</li>
                <li>Generate documentation from code</li>
              </ul>
              <CodeBlock code="npm install\nnpm run dev" language="bash" />
            </article>
          ) : tab === "Raw" ? (
            <CodeBlock code={readmeMarkdown} language="Markdown" />
          ) : (
            <ul className="space-y-2 text-sm text-app-secondary">
              {["Overview", "Features", "Tech Stack", "Installation", "Configuration", "API", "Architecture"].map((section) => (
                <li key={section}># {section}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        <button className="secondary-button px-3 py-2 text-sm" type="button"><Download size={15} className="inline" /> Download .md</button>
        <button className="secondary-button px-3 py-2 text-sm" type="button"><Download size={15} className="inline" /> Download .html</button>
      </div>
    </div>
  );
}
