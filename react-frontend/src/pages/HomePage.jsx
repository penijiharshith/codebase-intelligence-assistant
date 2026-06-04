import { useEffect, useState } from "react";
import { CheckCircle2, Clock, GitBranch, Layers3, SearchCode } from "lucide-react";
import { GlassCard, StatCard } from "../components/Cards.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { ParticleCanvas } from "../components/ParticleCanvas.jsx";
import { ProgressBar } from "../components/ProgressBar.jsx";

const steps = [
  { label: "Connecting", value: 100 },
  { label: "Indexing", value: 72 },
  { label: "Building Index", value: 48 },
];

export function HomePage() {
  const [repoUrl, setRepoUrl] = useState("");
  const [imported, setImported] = useState(false);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (!imported) return undefined;
    setProgress(0);
    const timer = setInterval(() => {
      setProgress((current) => Math.min(current + 12, 100));
    }, 180);
    return () => clearInterval(timer);
  }, [imported]);

  return (
    <div>
      <PageHeader
        icon={GitBranch}
        title="Home"
        subtitle="Import a repository and build an AI-searchable code index."
      />

      <section className="relative overflow-hidden rounded-lg border border-app-border bg-app-card p-5">
        <ParticleCanvas />
        <div className="relative z-10">
          <div className="grid gap-4 lg:grid-cols-[1fr_180px]">
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-app-text">GitHub repository URL</span>
              <input
                className="input-dark h-11 w-full px-4"
                onChange={(event) => setRepoUrl(event.target.value)}
                placeholder="https://github.com/user/repo"
                value={repoUrl}
              />
            </label>
            <button className="primary-button mt-7 h-11 px-4" onClick={() => setImported(true)} type="button">
              Import Repository
            </button>
          </div>

          <div className="mt-6 grid gap-3 md:grid-cols-3">
            {steps.map((step, index) => (
              <GlassCard key={step.label}>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm font-semibold text-app-text">
                    {progress >= step.value ? <CheckCircle2 size={16} className="text-[#22C55E]" /> : <Clock size={16} />}
                    {step.label}
                  </div>
                  <span className="text-xs text-app-muted">{imported ? `${Math.min(progress, step.value)}%` : "Idle"}</span>
                </div>
                <ProgressBar value={imported ? Math.min(progress, step.value) : 0} tone="neutral" />
              </GlassCard>
            ))}
          </div>
        </div>
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        <StatCard label="Repository" value={imported ? "acme/backend-api" : "Not imported"} icon={GitBranch} color="#60A5FA" />
        <StatCard label="Files" value={imported ? "156" : "0"} icon={Layers3} color="#22C55E" />
        <StatCard label="Chunks" value={imported ? "1,250" : "0"} icon={SearchCode} color="#F0F0F0" />
      </div>

      <GlassCard className="mt-4 border-l-2 border-l-[#60A5FA]">
        <p className="font-semibold text-app-text">Ready for Analysis</p>
        <p className="mt-1 text-sm text-app-secondary">
          Once indexed, the repository is available for semantic search, cited chat, architecture summaries, bug scans, and setup documentation.
        </p>
      </GlassCard>
    </div>
  );
}
