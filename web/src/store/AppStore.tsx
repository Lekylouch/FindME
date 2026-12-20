// Mémoire partagée : ce que la carte et les panneaux doivent connaître ensemble.
import { createContext, useContext, useReducer, type Dispatch, type ReactNode } from "react";
import type { Criterion, MstAlgo } from "../api/types";

export type Mode = "route" | "connectivity" | "mst";

export type State = {
  mode: Mode;
  from: string;
  to: string;
  criterion: Criterion;
  nextPick: "from" | "to";
  algo: MstAlgo;
};

export type Action =
  | { type: "mode"; mode: Mode }
  | { type: "from"; name: string }
  | { type: "to"; name: string }
  | { type: "swap" }
  | { type: "pick"; name: string }
  | { type: "criterion"; criterion: Criterion }
  | { type: "algo"; algo: MstAlgo };

// Valeurs au démarrage (le trajet de démonstration).
const initialState: State = {
  mode: "route",
  from: "Pont de Neuilly",
  to: "Villejuif, Louis Aragon",
  criterion: "time",
  nextPick: "from",
  algo: "prim",
};

// Seul endroit qui modifie l'état : une action entre, un nouvel état sort.
function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "mode":
      return { ...state, mode: action.mode };
    case "from":
      return { ...state, from: action.name };
    case "to":
      return { ...state, to: action.name };
    case "swap":
      return { ...state, from: state.to, to: state.from };
    case "pick": // clic sur la carte : départ, puis arrivée
      return state.nextPick === "from"
        ? { ...state, from: action.name, nextPick: "to" }
        : { ...state, to: action.name, nextPick: "from" };
    case "criterion":
      return { ...state, criterion: action.criterion };
    case "algo":
      return { ...state, algo: action.algo };
  }
}

const StoreContext = createContext<{ state: State; dispatch: Dispatch<Action> } | null>(null);

// Rend l'état accessible à tous les composants placés à l'intérieur.
export function StoreProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  return <StoreContext.Provider value={{ state, dispatch }}>{children}</StoreContext.Provider>;
}

export function useStore() {
  const store = useContext(StoreContext);
  if (!store) throw new Error("useStore doit être utilisé dans StoreProvider");
  return store;
}
