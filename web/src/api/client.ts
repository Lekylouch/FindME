// Seul fichier qui parle au serveur. Les composants n'appellent jamais fetch.
import type { Connectivity, Criterion, Mst, MstAlgo, Network, Path, StationGroup } from "./types";

export const IS_MOCK = import.meta.env.VITE_MOCK !== "0";

// Démo : renvoie un fichier JSON après un petit délai, comme un vrai serveur.
async function fake<T>(load: () => Promise<{ default: unknown }>): Promise<T> {
  await new Promise((resolve) => setTimeout(resolve, 150));
  return (await load()).default as T;
}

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
export const getNetwork = () =>
  IS_MOCK ? fake<Network>(() => import("./mocks/network.json")) : get<Network>("/api/network");

export const getStations = () =>
  IS_MOCK ? fake<StationGroup[]>(() => import("./mocks/stations.json")) : get<StationGroup[]>("/api/stations");

export const getPath = (from: string, to: string, criterion: Criterion) =>
  IS_MOCK ? fake<Path>(() => import("./mocks/path.json")) : get<Path>("/api/path", { from, to, criterion });

export const getMst = (algo: MstAlgo) =>
  IS_MOCK ? fake<Mst>(() => import("./mocks/mst.json")) : get<Mst>("/api/mst", { algo });

export const getConnectivity = () =>
  IS_MOCK ? fake<Connectivity>(() => import("./mocks/connectivity.json")) : get<Connectivity>("/api/connectivity");
