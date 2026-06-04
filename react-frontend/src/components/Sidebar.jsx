import {
  BookOpen,
  Bot,
  Bug,
  Code2,
  Database,
  FileCode2,
  Files,
  Home,
  MessageSquareText,
  Network,
  Search,
  ShieldCheck,
  TerminalSquare,
} from "lucide-react";

const navItems = [
  { id: "home", label: "Home", icon: Home },
  { id: "repositories", label: "Repositories", icon: Database },
  { id: "files", label: "File Browser", icon: Files },
  { id: "chat", label: "Chat", icon: MessageSquareText },
  { id: "search", label: "Search", icon: Search },
  { id: "citations", label: "Citations", icon: FileCode2 },
  { id: "architecture", label: "Architecture", icon: Network },
  { id: "readme", label: "README", icon: BookOpen },
  { id: "bugs", label: "Bug Finder", icon: Bug },
  { id: "security", label: "Security", icon: ShieldCheck },
  { id: "setup", label: "Setup Guide", icon: Code2 },
];

export function Sidebar({ activePage, onNavigate, backendOnline }) {
  return (
    <aside className="flex h-screen w-[280px] shrink-0 flex-col border-r border-app-divider bg-app-sidebar p-4">
      <div className="rounded-lg border border-app-border bg-app-elevated p-4">
        <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-md bg-app-button text-app-text">
          <TerminalSquare size={22} />
        </div>
        <h1 className="text-base font-bold text-app-text">Codebase Intelligence</h1>
        <p className="mt-1 text-sm text-app-secondary">AI-Powered Code Analysis</p>
      </div>

      <div className="mt-4 flex items-center gap-2 rounded-md border border-app-border bg-app-card px-3 py-2 text-sm text-app-secondary">
        <span className={`h-2 w-2 rounded-full ${backendOnline ? "bg-[#22C55E]" : "bg-[#EF4444]"}`} />
        {backendOnline ? "Backend Online" : "Backend Offline"}
      </div>

      <nav className="mt-6 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = item.id === activePage;
          return (
            <button
              className={`flex w-full items-center gap-3 rounded-md border-l-2 px-3 py-2 text-left text-sm transition-colors ${
                active
                  ? "border-l-app-text bg-app-button text-app-text"
                  : "border-l-transparent text-app-secondary hover:bg-app-elevated hover:text-app-text"
              }`}
              key={item.id}
              onClick={() => onNavigate(item.id)}
              type="button"
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="mt-auto rounded-lg border border-app-border bg-app-card p-3 text-xs text-app-muted">
        <div className="mb-2 flex items-center gap-2 text-app-secondary">
          <Bot size={14} />
          Local analysis workspace
        </div>
        Mock dashboard data only
      </div>
    </aside>
  );
}
