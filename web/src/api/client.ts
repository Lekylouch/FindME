// Seul fichier qui parle au serveur. Les composants n'appellent jamais fetch.
import type { Connectivity, Criterion, Mst, MstAlgo, Network, Path, StationGroup } from "./types";

// --- Données de démonstration, désactivées : le back Python est branché. Conservées pour trace. ---
// export const IS_MOCK = import.meta.env.VITE_MOCK !== "0";
//
// // Démo : renvoie un fichier JSON après un petit délai, comme un vrai serveur.
// async function fake<T>(load: () => Promise<{ default: unknown }>): Promise<T> {
//   await new Promise((resolve) => setTimeout(resolve, 150));
//   return (await load()).default as T;
// }

// Vraie API : appel HTTP, le message d'erreur du serveur est conservé.
async function get<T>(url: string, params: Record<string, string> = {}): Promise<T> {
  const query = new URLSearchParams(params).toString();
  const response = await fetch(query ? `${url}?${query}` : url);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `erreur ${response.status}`);
  }
  return response.json();
}

// Une fonction par route de l'API.
// Démo : fake<Network>(() => import("./mocks/network.json"))
export const getNetwork = () => get<Network>("/api/network");

// Démo : fake<StationGroup[]>(() => import("./mocks/stations.json"))
export const getStations = () => get<StationGroup[]>("/api/stations");

// Démo : fake<Path>(() => import("./mocks/path.json"))
export const getPath = (from: string, to: string, criterion: Criterion) => get<Path>("/api/path", { from, to, criterion });

// Démo : fake<Mst>(() => import("./mocks/mst.json"))
export const getMst = (algo: MstAlgo) => get<Mst>("/api/mst", { algo });

// Démo : fake<Connectivity>(() => import("./mocks/connectivity.json"))
export const getConnectivity = () => get<Connectivity>("/api/connectivity");
