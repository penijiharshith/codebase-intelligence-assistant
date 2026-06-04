import { useState } from "react";
import { CheckCircle2, Download, ListChecks, Wrench } from "lucide-react";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { ProgressBar } from "../components/ProgressBar.jsx";
import { TabBar } from "../components/TabBar.jsx";
import { repos, setupSteps } from "../data/mockData.js";

const tabs = ["Quick Start", "Full Guide", "Checklist"];

export function SetupGuidePage() {
  const [activeTab, setActiveTab] = useState(tabs[0]);
  const [checked, setChecked] = useState({ 0: true, 1: true });
  const completed = Object.values(checked).filter(Boolean).length;

  return (
    <div>
      <PageHeader icon={Wrench} title="Setup Guide" subtitle="Generate onboarding steps, commands, and verification checklist." />
      <div className="grid gap-3 md:grid-cols-[1fr_220px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <button className="primary-button h-10 px-4" type="button">Generate Setup Guide</button>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <StatCard label="Estimated Time" value="12 min" icon={Wrench} color="#60A5FA" />
        <StatCard label="Checklist Items" value={setupSteps.length} icon={ListChecks} color="#22C55E" />
      </div>

      <div className="mt-5 overflow-hidden rounded-lg border border-app-border">
        <TabBar active={activeTab} onChange={setActiveTab} tabs={tabs} />
        <div className="bg-app-card p-4">
          {activeTab === "Quick Start" ? (
            <div className="space-y-3">
              {setupSteps.slice(0, 4).map((step, index) => (
                <GlassCard key={step}>
                  <div className="flex gap-3">
                    <div className="flex h-7 w-7 items-center justify-center rounded-full border border-app-border text-sm text-app-text">{index + 1}</div>
                    <div>
                      <p className="font-semibold text-app-text">{step}</p>
                      {index === 2 ? <CodeBlock code="npm install\npip install -r requirements.txt" language="bash" /> : null}
                    </div>
                  </div>
                </GlassCard>
              ))}
            </div>
          ) : activeTab === "Full Guide" ? (
            <div className="space-y-4 text-sm text-app-secondary">
              <p className="font-semibold text-app-text">Prerequisites</p>
              <p>Node.js 18+, Python 3.11+, Git, and a terminal.</p>
              <p className="font-semibold text-app-text">Installation</p>
              <CodeBlock code="git clone https://github.com/user/codebase-intelligence.git\ncd codebase-intelligence\nnpm install" language="bash" />
              <p className="font-semibold text-app-text">Run Commands</p>
              <CodeBlock code="npm run dev\nuvicorn app.main:app --reload" language="bash" />
            </div>
          ) : (
            <div>
              <ProgressBar value={(completed / setupSteps.length) * 100} tone="success" />
              <div className="mt-4 space-y-2">
                {setupSteps.map((step, index) => (
                  <label className="flex items-center gap-3 text-sm text-app-secondary" key={step}>
                    <input checked={Boolean(checked[index])} onChange={(event) => setChecked({ ...checked, [index]: event.target.checked })} type="checkbox" />
                    {Boolean(checked[index]) ? <CheckCircle2 size={15} className="text-[#22C55E]" /> : null}
                    {step}
                  </label>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <button className="secondary-button mt-5 flex items-center gap-2 px-3 py-2 text-sm" type="button">
        <Download size={15} /> Download PDF
      </button>
    </div>
  );
}
