export function CodeBlock({ code, language = "text", lines }) {
  const lineItems = String(code || "").split("\n");

  return (
    <div className="code-block overflow-hidden">
      <div className="flex items-center justify-between border-b border-app-divider px-4 py-2 text-xs text-app-secondary">
        <span>{language}</span>
        {lines ? <span>Lines {lines}</span> : null}
      </div>
      <pre className="max-h-72 overflow-auto px-4 py-3">
        {lineItems.map((line, index) => (
          <span key={`${line}-${index}`} className="block">
            <span className="mr-4 select-none text-app-muted">{String(index + 1).padStart(2, "0")}</span>
            <code>{line}</code>
          </span>
        ))}
      </pre>
    </div>
  );
}
