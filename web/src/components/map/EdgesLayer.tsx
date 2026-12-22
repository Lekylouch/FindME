import { memo } from "react";
import type { Network, Station } from "../../api/types";

type Props = { network: Network; byId: Station[]; colors: Map<string, string>; dimmed: boolean };

/** Réseau au repos : chaque tronçon a la couleur de sa ligne. `memo` évite de le redessiner à chaque image d'une animation. */
export const EdgesLayer = memo(function EdgesLayer({ network, byId, colors, dimmed }: Props) {
  return (
    <g className={dimmed ? "edges dimmed" : "edges"}>
      {network.edges
        .filter((e) => e.kind === "ride")
        .map((e) => (
          <line
            key={`${e.u}-${e.v}`}
            x1={byId[e.u].x}
            y1={byId[e.u].y}
            x2={byId[e.v].x}
            y2={byId[e.v].y}
            style={{ stroke: colors.get(byId[e.u].line) }}
          />
        ))}
    </g>
  );
});
