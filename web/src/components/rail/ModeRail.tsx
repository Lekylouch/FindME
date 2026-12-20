import type { ReactNode } from "react";
import { useStore, type Mode } from "../../store/AppStore";

// Les trois fonctions du projet, chacune avec son icône.
const MODES: { id: Mode; label: string; icon: ReactNode }[] = [
  {
    id: "route",
    label: "Itinéraire",
    icon: (<><circle cx="6" cy="19" r="2.2" /><circle cx="18" cy="5" r="2.2" /><path d="M8.2 19H15a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h6.8" /></>),
  },
  {
    id: "connectivity",
    label: "Connexité",
    icon: (<><circle cx="12" cy="12" r="1.5" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="9" /></>),
  },
  {
    id: "mst",
    label: "ACPM",
    icon: (<><circle cx="12" cy="5" r="2.2" /><circle cx="5" cy="13" r="2.2" /><circle cx="19" cy="13" r="2.2" /><circle cx="8" cy="20" r="2.2" /><path d="M10.5 6.7l-4 4.6M13.5 6.7l4 4.6M5.8 15l1.5 3" /></>),
  },
];

// Boutons verticaux qui changent de mode.
export function ModeRail() {
  const { state, dispatch } = useStore();

  return (
    <nav className="card mode-rail" aria-label="Fonctions">
      {MODES.map((m) => (
        <button key={m.id} type="button" title={m.label} aria-label={m.label} aria-pressed={state.mode === m.id} onClick={() => dispatch({ type: "mode", mode: m.id })}>
          <svg viewBox="0 0 24 24" aria-hidden="true">{m.icon}</svg>
        </button>
      ))}
    </nav>
  );
}
