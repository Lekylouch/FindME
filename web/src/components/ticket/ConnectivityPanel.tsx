import type { Connectivity } from "../../api/types";
import { plural } from "../../utils/format";
import { LEVEL_COLORS } from "../../utils/levels";

type Props = { result: Connectivity | null; error: string | null; started: boolean; onCheck: () => void };

// Connexité : bouton de vérification, résultat et légende des couleurs.
export function ConnectivityPanel({ result, error, started, onCheck }: Props) {
  return (
    <>
      <div className="summary">
        <h2>Connexité</h2>
        <button type="button" className="primary" onClick={onCheck}>Vérifier la connexité</button>
      </div>
      <div className="ticket-body" aria-live="polite">
        {error && <p>Vérification impossible : {error}</p>}
        {!started && <p>Une onde part d’une station et colore le réseau, un niveau à la fois.</p>}
        {started && !result && !error && <p>Parcours du réseau…</p>}
        {result && (
          <>
            <p className="result">{result.connected ? "Réseau connexe" : "Réseau non connexe"} · {plural(result.components, "composante")}</p>
            <div className="legend">
              <span>Départ</span>
              {LEVEL_COLORS.map((c) => <i key={c} style={{ background: c }} />)}
              <span>Plus loin</span>
            </div>
          </>
        )}
      </div>
    </>
  );
}
