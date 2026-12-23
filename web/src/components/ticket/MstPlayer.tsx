// Démo désactivée : import { IS_MOCK } from "../../api/client";
import type { Mst, MstAlgo, Station } from "../../api/types";
import { useStore } from "../../store/AppStore";

type Props = {
  mst: Mst | null;
  error: string | null;
  stations: Station[];
  step: number;
  playing: boolean;
  onStep: (step: number) => void;
  onTogglePlay: () => void;
};

const ALGOS: { id: MstAlgo; label: string }[] = [
  { id: "prim", label: "Prim" },
  { id: "kruskal", label: "Kruskal" },
];

// Lecteur de l'arbre couvrant (ACPM) : avancer, reculer, lire pas à pas.
export function MstPlayer({ mst, error, stations, step, playing, onStep, onTogglePlay }: Props) {
  const { state, dispatch } = useStore();
  const total = mst?.steps.length ?? 0;
  const last = step > 0 ? mst?.steps[step - 1] : undefined;
  const name = (id: number) => stations.find((s) => s.id === id)?.name;

  return (
    <>
      <div className="summary">
        <h2>Poids cumulé</h2>
        <p className="total">{last?.cumul_w ?? 0} s</p>
        <div className="segmented" role="group" aria-label="Algorithme">
          {ALGOS.map((a) => (
            <button key={a.id} type="button" aria-pressed={state.algo === a.id} onClick={() => dispatch({ type: "algo", algo: a.id })}>{a.label}</button>
          ))}
        </div>
      </div>
      <div className="ticket-body">
        {error && <p role="alert">Arbre indisponible : {error}</p>}
        {/* Démo désactivée :
        {IS_MOCK && state.algo === "kruskal" && <p className="demo-note">Mode démo : ce sont les étapes de Prim qui s’affichent.</p>}
        */}
        <div className="player">
          <button type="button" aria-label="Début" onClick={() => onStep(0)}>⏮</button>
          <button type="button" aria-label="Étape précédente" onClick={() => onStep(step - 1)}>◀</button>
          <button type="button" className="play" aria-label={playing ? "Pause" : "Lecture"} onClick={onTogglePlay}>{playing ? "⏸" : "▶"}</button>
          <button type="button" aria-label="Étape suivante" onClick={() => onStep(step + 1)}>▶</button>
          <button type="button" aria-label="Fin" onClick={() => onStep(total)}>⏭</button>
          <input type="range" min={0} max={total} value={step} aria-label="Étape" onChange={(e) => onStep(Number(e.target.value))} />
          <span className="mono">Étape {step} / {total}</span>
        </div>
        <p>{last ? `Dernière arête : ${name(last.edge.u)} – ${name(last.edge.v)} (${last.edge.w} s)` : "Lancez la lecture pour construire l’arbre arête par arête."}</p>
      </div>
    </>
  );
}
