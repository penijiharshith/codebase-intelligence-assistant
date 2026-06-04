import { FileJson, ShieldCheck } from "lucide-react";
import { SeverityBadge } from "../components/Badges.jsx";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { repos, vulnerabilities } from "../data/mockData.js";

export function SecurityPage() {
  return (
    <div>
      <PageHeader icon={ShieldCheck} title="Security" subtitle="Review vulnerabilities, risky patterns, and remediation guidance." />
      <div className="grid gap-3 md:grid-cols-[1fr_200px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <button className="primary-button h-10 px-4" type="button">Run Security Scan</button>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-4">
        <StatCard label="Critical" value="1" icon={ShieldCheck} color="#EF4444" />
        <StatCard label="High" value="1" icon={ShieldCheck} color="#F97316" />
        <StatCard label="Medium" value="1" icon={ShieldCheck} color="#EAB308" />
        <StatCard label="Low" value="0" icon={ShieldCheck} color="#22C55E" />
      </div>
      <div className="mt-5 space-y-3">
        {vulnerabilities.map((item) => (
          <GlassCard key={item.title}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-semibold text-app-text">{item.title}</p>
                <p className="mt-1 font-mono text-xs text-app-secondary">{item.file}</p>
              </div>
              <SeverityBadge severity={item.severity} />
            </div>
            <p className="mt-3 text-sm text-app-secondary">{item.explanation}</p>
            <p className="mt-3 text-sm text-app-text">Recommendation: {item.recommendation}</p>
          </GlassCard>
        ))}
      </div>
      <div className="mt-5 flex gap-2">
        <button className="secondary-button px-3 py-2 text-sm" type="button"><FileJson size={15} className="inline" /> Export JSON</button>
        <button className="secondary-button px-3 py-2 text-sm" type="button"><FileJson size={15} className="inline" /> Export PDF</button>
      </div>
    </div>
  );
}
