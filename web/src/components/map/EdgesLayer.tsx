import { memo } from "react";
import type { Network, Station } from "../../api/types";

/** Réseau au repos, en gris. `memo` évite de le redessiner à chaque image d'une animation. */
export const EdgesLayer = memo(function EdgesLayer({ network, byId }: { network: Network; byId: Station[] }) {
  return (
    <g className="edges">
      {network.edges
        .filter((e) => e.kind === "ride")
        .map((e) => (
          <line key={`${e.u}-${e.v}`} x1={byId[e.u].x} y1={byId[e.u].y} x2={byId[e.v].x} y2={byId[e.v].y} />
        ))}
    </g>
  );
});
