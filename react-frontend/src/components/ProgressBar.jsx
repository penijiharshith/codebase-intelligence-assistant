export function ProgressBar({ value, tone = "neutral" }) {
  const color = tone === "success" ? "#22C55E" : tone === "warning" ? "#EAB308" : tone === "danger" ? "#EF4444" : "#F0F0F0";

  return (
    <div className="h-2 overflow-hidden rounded-full bg-[#2A2A2A]">
      <div
        className="h-full rounded-full transition-all duration-700"
        style={{ width: `${value}%`, background: color }}
      />
    </div>
  );
}
