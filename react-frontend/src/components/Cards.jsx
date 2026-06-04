export function GlassCard({ children, className = "", style }) {
  return <div className={`glass-card p-4 ${className}`} style={style}>{children}</div>;
}

export function StatCard({ label, value, icon: Icon, color = "#F0F0F0" }) {
  return (
    <GlassCard className="relative overflow-hidden border-l-2" style={{ borderLeftColor: color }}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-[13px] text-app-secondary">{label}</p>
          <p className="mt-1 text-2xl font-bold text-app-text">{value}</p>
        </div>
        {Icon ? <Icon size={19} className="text-app-muted" /> : null}
      </div>
    </GlassCard>
  );
}

export function EmptyState({ title, message }) {
  return (
    <GlassCard className="border-dashed">
      <p className="font-semibold text-app-text">{title}</p>
      <p className="mt-1 text-sm text-app-secondary">{message}</p>
    </GlassCard>
  );
}
