import { Fragment } from "react";
// Démo désactivée : import { IS_MOCK } from "../../api/client";
import type { Network, Path } from "../../api/types";
import { useStore } from "../../store/AppStore";
import { formatDuration, plural } from "../../utils/format";
import { LineBadge } from "../ui/LineBadge";

// Résumé du trajet : durée, puis une carte par ligne empruntée.
export function RouteTicket({ path, error, network }: { path: Path | null; error: string | null; network: Network }) {
  const { state } = useStore();

  if (state.from === state.to) return <p className="message">Choisissez deux stations différentes.</p>;
  if (error) return <p className="message" role="alert">Itinéraire indisponible : {error}. Vérifiez les stations choisies.</p>;
  if (!path) return <p className="message">Calcul de l’itinéraire…</p>;

  const color = (line: string) => network.lines.find((l) => l.id === line)?.color ?? "var(--idle)";
  const stops = path.segments.reduce((sum, s) => sum + s.stops.length - 1, 0);
  // const first = path.segments[0];
  // const last = path.segments[path.segments.length - 1];
  // En démo, prévenir si le trajet affiché n'est pas celui demandé.
  // Démo désactivée :
  // const isOtherTrip = IS_MOCK && (first.from !== state.from || last.to !== state.to);

  return (
    <>
      <div className="summary">
        <h2>Durée estimée</h2>
        <p className="total">{formatDuration(path.total_s)}</p>
        <p>{plural(path.transfers.length, "correspondance")} · {plural(stops, "arrêt")}</p>
      </div>
      <div className="ticket-body">
        {/* Démo désactivée :
        {isOtherTrip && <p className="demo-note">Mode démo : seul le trajet {first.from} → {last.to} est disponible.</p>}
        */}
        <ol className="segments">
          {path.segments.map((s, i) => (
            <Fragment key={`${s.line}-${s.from}`}>
              {i > 0 && <li className="arrow" aria-hidden="true">→</li>}
              <li className="segment">
                <LineBadge line={s.line} color={color(s.line)} />
                <div>
                  <h3>Direction {s.direction}</h3>
                  <p>{s.from} → {s.to}</p>
                  <p className="mono">{plural(s.stops.length - 1, "arrêt")} · {formatDuration(s.duration_s)}</p>
                </div>
              </li>
            </Fragment>
          ))}
        </ol>
      </div>
    </>
  );
}
