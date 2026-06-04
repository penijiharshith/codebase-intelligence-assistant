export function PageHeader({ icon: Icon, title, subtitle }) {
  return (
    <header className="mb-6 border-b border-app-divider pb-4">
      <div className="flex items-center gap-3">
        {Icon ? <Icon size={20} className="text-app-text" /> : null}
        <div>
          <h1 className="text-xl font-semibold text-app-text">{title}</h1>
          <p className="mt-1 text-sm text-app-secondary">{subtitle}</p>
        </div>
      </div>
    </header>
  );
}
