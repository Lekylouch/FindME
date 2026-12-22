import type { Mst, Station } from "../../api/types";

type Props = { mst: Mst; step: number; byId: Station[]; colors: Map<string, string> };

/** Les `step` premières arêtes de l'arbre, à la couleur de leur ligne ; la dernière ajoutée est en jaune. */
export function MstLayer({ mst, step, byId, colors }: Props) {
  return (
    <g className="mst">
      {mst.steps.slice(0, step).map(({ i, edge }) => (
        <line
          key={i}
          className={i === step ? "latest" : undefined}
          x1={byId[edge.u].x}
          y1={byId[edge.u].y}
          x2={byId[edge.v].x}
          y2={byId[edge.v].y}
          style={i === step ? undefined : { stroke: colors.get(byId[edge.u].line) }}
        />
      ))}
    </g>
  );
}
