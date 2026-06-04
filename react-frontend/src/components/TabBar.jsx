export function TabBar({ tabs, active, onChange }) {
  return (
    <div className="flex overflow-x-auto border-b border-app-divider bg-app-sidebar">
      {tabs.map((tab) => (
        <button
          key={tab}
          className={`px-4 py-3 text-sm transition-colors hover:bg-app-elevated ${active === tab ? "tab-active" : "text-app-secondary"}`}
          onClick={() => onChange(tab)}
          type="button"
        >
          {tab}
        </button>
      ))}
    </div>
  );
}
