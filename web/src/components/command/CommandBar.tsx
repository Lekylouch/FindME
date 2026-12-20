import type { Criterion, StationGroup } from "../../api/types";
import { useStore } from "../../store/AppStore";
import { StationSelect } from "./StationSelect";

const CRITERIA: { id: Criterion; label: string }[] = [
  { id: "time", label: "Plus rapide" },
  { id: "transfers", label: "Moins de correspondances" },
];

// Barre de recherche : départ, arrivée, inversion et critère.
export function CommandBar({ stations }: { stations: StationGroup[] }) {
  const { state, dispatch } = useStore();

  return (
    <div className="card command-bar" role="search" aria-label="Choisir un itinéraire">
      <StationSelect label="Départ" kind="from" value={state.from} stations={stations} onChange={(name) => dispatch({ type: "from", name })} />
      <button type="button" className="swap" aria-label="Inverser départ et arrivée" onClick={() => dispatch({ type: "swap" })}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M8 19V5M4 9l4-4 4 4M16 5v14M12 15l4 4 4-4" />
        </svg>
      </button>
      <StationSelect label="Arrivée" kind="to" value={state.to} stations={stations} onChange={(name) => dispatch({ type: "to", name })} />
      <div className="segmented" role="group" aria-label="Critère">
        {CRITERIA.map((c) => (
          <button key={c.id} type="button" aria-pressed={state.criterion === c.id} onClick={() => dispatch({ type: "criterion", criterion: c.id })}>
            {c.label}
          </button>
        ))}
      </div>
    </div>
  );
}
