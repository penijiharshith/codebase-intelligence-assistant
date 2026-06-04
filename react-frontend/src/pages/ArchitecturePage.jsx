import { useState } from "react";
import { Bot, Database, FileJson, Network, Server, ShieldCheck } from "lucide-react";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { TabBar } from "../components/TabBar.jsx";
import { repos } from "../data/mockData.js";

const tabs = ["Frontend", "Backend", "Database", "Auth", "API Design", "Data Flow", "Patterns", "Key Files"];

export function ArchitecturePage() {
  const [activeTab, setActiveTab] = useState(tabs[0]);

  return (
    <div>
      <PageHeader icon={Network} title="Architecture" subtitle="Generate a system overview with stack, flow, and key files." />
      <div className="grid gap-3 md:grid-cols-[1fr_260px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <button className="primary-button h-10 px-4" type="button">Generate Architecture Summary</button>
      </div>

      <div className="mt-5 grid gap-4 md:grid-cols-4">
        <StatCard label="Frontend" value="React" icon={FileJson} color="#60A5FA" />
        <StatCard label="Backend" value="FastAPI" icon={Server} color="#F0F0F0" />
        <StatCard label="Database" value="Vector DB" icon={Database} color="#22C55E" />
        <StatCard label="Auth" value="JWT" icon={ShieldCheck} color="#EAB308" />
      </div>

      <GlassCard className="mt-5">
        <svg className="h-72 w-full" viewBox="0 0 920 260" role="img" aria-label="Architecture diagram">
          <defs>
            <marker id="arrow" markerHeight="8" markerWidth="8" orient="auto" refX="7" refY="4">
              <path d="M0,0 L8,4 L0,8 Z" fill="#A0A0A0" />
            </marker>
          </defs>
          {[
            ["Frontend", "React UI", 40, 88],
            ["API", "FastAPI", 265, 88],
            ["Vector DB", "Chroma", 490, 88],
            ["LLM", "Answering", 715, 88],
          ].map(([title, subtitle, x, y]) => (
            <g key={title}>
              <rect fill="#1C1C1C" height="84" rx="8" stroke="#2A2A2A" width="165" x={x} y={y} />
              <text fill="#F0F0F0" fontSize="16" fontWeight="700" x={x + 20} y={y + 34}>{title}</text>
              <text fill="#A0A0A0" fontSize="13" x={x + 20} y={y + 58}>{subtitle}</text>
            </g>
          ))}
          {[205, 430, 655].map((x) => (
            <line className="animate-dash" key={x} markerEnd="url(#arrow)" stroke="#A0A0A0" strokeDasharray="8 8" strokeWidth="2" x1={x} x2={x + 58} y1="130" y2="130" />
          ))}
        </svg>
      </GlassCard>

      <div className="mt-5 overflow-hidden rounded-lg border border-app-border">
        <TabBar active={activeTab} onChange={setActiveTab} tabs={tabs} />
        <div className="bg-app-card p-4">
          <ul className="list-disc space-y-2 pl-5 text-sm text-app-secondary">
            <li>{activeTab} responsibilities are separated into focused modules.</li>
            <li>Routes call services, services prepare indexed chunks, and data is persisted in vector storage.</li>
            <li>Generated documentation and setup flows reuse the same indexed context.</li>
          </ul>
          <div className="mt-4">
            <CodeBlock code={`// ${activeTab} notes\nexport const pattern = "client-server + RAG";`} language="TypeScript" />
          </div>
        </div>
      </div>

      <div className="mt-5 flex gap-2">
        <button className="secondary-button px-3 py-2 text-sm" type="button"><FileJson size={15} className="inline" /> Export Markdown</button>
        <button className="secondary-button px-3 py-2 text-sm" type="button"><Bot size={15} className="inline" /> Export PDF</button>
      </div>
    </div>
  );
}
