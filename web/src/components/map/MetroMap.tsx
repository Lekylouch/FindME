import { useMemo } from "react";
import type { Connectivity, Mst, Network, Path, Station } from "../../api/types";
import { usePanZoom } from "../../hooks/usePanZoom";
import { useStore } from "../../store/AppStore";
import { levelColor } from "../../utils/levels";
import planUrl from "../../../../ressources/Version1/metrof_r.png";
import { EdgesLayer } from "./EdgesLayer";
import { MstLayer } from "./MstLayer";
import { RouteLayer } from "./RouteLayer";

type Props = {
  network: Network;
  path: Path | null;
  mst: Mst | null;
  mstStep: number;
  connectivity: Connectivity | null;
  wave: number;
};

// Le plan : des couches SVG superposées (lignes, résultat, stations, noms).
const PLAN = { w: 987, h: 952 };

export function MetroMap({ network, path, mst, mstStep, connectivity, wave }: Props) {
  const { state, dispatch } = useStore();
  const panZoom = usePanZoom();

  // Accès direct à une station par son numéro.
  const byId = useMemo(() => network.stations.reduce<Station[]>((list, s) => ((list[s.id] = s), list), []), [network]);
  const colors = useMemo(() => new Map(network.lines.map((l) => [l.id, l.color])), [network]);
  // Une station desservie par plusieurs lignes = plusieurs sommets : on ne la dessine qu'une fois.
  const places = useMemo(() => {
    const map = new Map<string, { station: Station; count: number }>();
    for (const s of network.stations) {
      const place = map.get(s.name);
      if (place) place.count++;
      else map.set(s.name, { station: s, count: 1 });
    }
    return map;
  }, [network]);

  // Ce qu'il faut mettre en évidence selon le mode.
  const isRouteMode = state.mode === "route";
  const route = isRouteMode && state.from !== state.to ? path : null;
  const onRoute = new Set(route?.path.map((id) => byId[id].name));
  const start = route ? byId[route.path[0]].name : state.from;
  const end = route ? byId[route.path[route.path.length - 1]].name : state.to;
  const labels = isRouteMode ? [...new Set([start, ...(route?.transfers ?? []), end])] : [];
  const maxLevel = connectivity ? Math.max(...connectivity.levels) : 0;

  return (
    <div className="map">
      <svg ref={panZoom.ref} viewBox={panZoom.viewBox} {...panZoom.handlers} role="group" aria-label="Plan du métro. Cliquer une station pour choisir le départ puis l'arrivée ; au clavier, utiliser les listes Départ et Arrivée.">
        {/* Fond : le plan officiel. Les coordonnées des stations sont mesurées sur cette image (987 × 952), donc tout s'aligne. */}
        <defs>
          {/* Fondu sur les bords : la carte se fond dans le fond de page au lieu de former un rectangle. */}
          <filter id="plan-blur" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="22" />
          </filter>
          <mask id="plan-fade">
            <rect x={36} y={36} width={PLAN.w - 72} height={PLAN.h - 72} fill="#fff" filter="url(#plan-blur)" />
          </mask>
        </defs>
        <image className="plan" href={planUrl} x={0} y={0} width={PLAN.w} height={PLAN.h} mask="url(#plan-fade)" />
        <EdgesLayer network={network} byId={byId} colors={colors} dimmed={route !== null || state.mode !== "route"} />
        {route && <RouteLayer key={route.path.join()} path={route} byId={byId} colors={colors} />}
        {state.mode === "mst" && mst && <MstLayer mst={mst} step={mstStep} byId={byId} colors={colors} />}

        {/* Cercles des stations, cliquables en mode itinéraire */}
        <g className="stations">
          {[...places.values()].map(({ station, count }) => {
            const level = connectivity?.levels[station.id];
            const reached = state.mode === "connectivity" && level !== undefined && level <= wave;
            const isEnd = isRouteMode && (station.name === start || station.name === end);
            const kind = !isRouteMode ? "" : station.name === start ? " start" : station.name === end ? " end" : onRoute.has(station.name) ? " on-route" : "";
            return (
              <circle
                key={station.id}
                className={`station${kind}`}
                cx={station.x}
                cy={station.y}
                r={isEnd ? 9 : count > 1 ? 4.5 : 3}
                style={reached ? { fill: levelColor(level, maxLevel), stroke: levelColor(level, maxLevel) } : undefined}
                onClick={() => isRouteMode && !panZoom.wasDragged() && dispatch({ type: "pick", name: station.name })}
              >
                <title>{station.name}</title>
              </circle>
            );
          })}
        </g>

        {/* Noms : départ, correspondances et arrivée seulement */}
        <g className="labels" aria-hidden="true">
          {labels.map((name) => {
            const place = places.get(name);
            return place && <text key={name} x={place.station.x + 14} y={place.station.y - 9}>{name}</text>;
          })}
        </g>
      </svg>

      {/* Boutons de zoom, utiles sans molette */}
      <div className="card zoom" role="group" aria-label="Zoom">
        <button type="button" aria-label="Zoomer" onClick={panZoom.zoomIn}>+</button>
        <button type="button" aria-label="Dézoomer" onClick={panZoom.zoomOut}>−</button>
        <button type="button" aria-label="Recentrer le plan" onClick={panZoom.reset}>⌂</button>
      </div>
    </div>
  );
}
