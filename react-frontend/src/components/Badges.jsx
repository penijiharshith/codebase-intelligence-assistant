const languageStyles = {
  Python: "bg-[#1D4ED8] text-white",
  JavaScript: "bg-[#854D0E] text-[#FEF08A]",
  TypeScript: "bg-[#1E3A5F] text-[#93C5FD]",
  PHP: "bg-[#1F1F1F] text-[#E0E0E0]",
  HTML: "bg-[#7C2D12] text-[#FED7AA]",
  CSS: "bg-[#164E63] text-[#A5F3FC]",
  SQL: "bg-[#14532D] text-[#86EFAC]",
  Markdown: "bg-[#1F1F1F] text-[#A0A0A0]",
  JSON: "bg-[#78350F] text-[#FDE68A]",
};

const severityStyles = {
  Critical: "bg-[#450A0A] text-[#FCA5A5]",
  High: "bg-[#431407] text-[#FDBA74]",
  Medium: "bg-[#422006] text-[#FDE68A]",
  Low: "bg-[#052E16] text-[#86EFAC]",
};

export function LanguageBadge({ language }) {
  return (
    <span className={`rounded px-2 py-1 font-mono text-[11px] ${languageStyles[language] || "bg-[#1F1F1F] text-[#A0A0A0]"}`}>
      {language}
    </span>
  );
}

export function SeverityBadge({ severity }) {
  return (
    <span className={`rounded px-2 py-1 text-xs font-semibold ${severityStyles[severity] || severityStyles.Medium}`}>
      {severity}
    </span>
  );
}

export function StatusBadge({ children, tone = "success" }) {
  const tones = {
    success: "bg-[#052E16] text-[#86EFAC]",
    warning: "bg-[#422006] text-[#FDE68A]",
    danger: "bg-[#450A0A] text-[#FCA5A5]",
    info: "bg-[#172554] text-[#BFDBFE]",
    neutral: "bg-[#1F1F1F] text-[#A0A0A0]",
  };

  return <span className={`rounded px-2 py-1 text-xs font-semibold ${tones[tone]}`}>{children}</span>;
}
