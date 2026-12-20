import type { Path, Station } from "../../api/types";

// Trajet : un trait par ligne empruntée, dessiné l'un après l'autre.
export function RouteLayer({ path, byId, colors }: { path: Path; byId: Station[]; colors: Map<string, string> }) {
  return (
    <g className="route">
      {path.segments.map((segment, i) => (
        <polyline
          key={`${segment.line}-${segment.from}-${segment.to}`}
          points={segment.stops.map((id) => `${byId[id].x},${byId[id].y}`).join(" ")}
          stroke={colors.get(segment.line)}
          pathLength={1}
          style={{ animationDelay: `${i * 0.6}s` }}
        />
      ))}
    </g>
  );
}
