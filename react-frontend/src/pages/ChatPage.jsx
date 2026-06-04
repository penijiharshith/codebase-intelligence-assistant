import { useState } from "react";
import { MessageSquareText, Send } from "lucide-react";
import { LanguageBadge } from "../components/Badges.jsx";
import { CodeBlock } from "../components/CodeBlock.jsx";
import { PageHeader } from "../components/PageHeader.jsx";
import { chatTurns, repos } from "../data/mockData.js";

export function ChatPage() {
  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(3);

  return (
    <div className="flex h-full flex-col">
      <PageHeader icon={MessageSquareText} title="Chat" subtitle="Ask repository-aware questions and review cited evidence." />
      <div className="mb-4 grid gap-3 md:grid-cols-[1fr_140px]">
        <select className="input-dark h-10 px-3">
          {repos.map((repo) => (
            <option key={repo.id}>{repo.name}</option>
          ))}
        </select>
        <select className="input-dark h-10 px-3" onChange={(event) => setTopK(Number(event.target.value))} value={topK}>
          {[3, 5, 8, 10].map((value) => (
            <option key={value}>Top-K {value}</option>
          ))}
        </select>
      </div>

      <div className="min-h-[480px] flex-1 space-y-5 overflow-auto rounded-lg border border-app-border bg-app-sidebar p-4">
        {chatTurns.map((turn, index) => (
          <div className={`flex ${turn.role === "user" ? "justify-end" : "justify-start"}`} key={`${turn.role}-${index}`}>
            <div className={turn.role === "user" ? "max-w-[70%] rounded-lg border border-app-text bg-app-button p-4 text-app-text" : "max-w-[78%] rounded-lg border border-app-border bg-app-card p-4 text-app-text"}>
              <p className="text-sm leading-6">{turn.text}</p>
              {turn.citations?.length ? (
                <div className="mt-4 space-y-3">
                  {turn.citations.map((citation) => (
                    <div className="rounded-md border border-app-border bg-app-elevated p-3" key={`${citation.file}-${citation.lines}`}>
                      <div className="mb-2 flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs text-app-text">{citation.file}</span>
                        <LanguageBadge language={citation.language} />
                        <span className="text-xs text-app-secondary">lines {citation.lines}</span>
                      </div>
                      <CodeBlock code={citation.snippet} language={citation.language} lines={citation.lines} />
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-[1fr_140px_160px]">
        <input className="input-dark h-11 px-4" onChange={(event) => setQuestion(event.target.value)} placeholder="Ask a question about your codebase..." value={question} />
        <select className="input-dark h-11 px-3" onChange={(event) => setTopK(Number(event.target.value))} value={topK}>
          {[3, 5, 8, 10].map((value) => (
            <option key={value}>{value} sources</option>
          ))}
        </select>
        <button className="primary-button flex h-11 items-center justify-center gap-2 px-4" type="button">
          Ask Question <Send size={16} />
        </button>
      </div>
    </div>
  );
}
