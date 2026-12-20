// Lignes dont la couleur est foncée : numéro écrit en blanc.
const WHITE_TEXT = new Set(["2", "3", "4", "11", "12", "14"]);

export function LineBadge({ line, color }: { line: string; color: string }) {
  return (
    <span className="line-badge" style={{ background: color, color: WHITE_TEXT.has(line) ? "#fff" : "var(--ink)" }}>
      <span className="visually-hidden">Ligne </span>
      {line}
    </span>
  );
}
