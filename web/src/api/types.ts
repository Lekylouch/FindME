// Types du contrat d'API (voir CLAUDE.md). Ne pas modifier sans le responsable back.
export type Station = { id: number; name: string; line: string; terminus: boolean; branch: number; x: number; y: number };
export type Edge = { u: number; v: number; w: number; kind: "ride" | "transfer" };
export type Line = { id: string; color: string };
export type Network = { stations: Station[]; edges: Edge[]; lines: Line[] };
export type StationGroup = { name: string; ids: number[]; lines: string[] };

export type Criterion = "time" | "transfers";
export type Segment = { line: string; direction: string; from: string; to: string; stops: number[]; duration_s: number };
export type Path = { total_s: number; path: number[]; segments: Segment[]; transfers: string[] };

export type MstAlgo = "prim" | "kruskal";
export type MstStep = { i: number; edge: { u: number; v: number; w: number }; cumul_w: number };
export type Mst = { algo: MstAlgo; total_w: number; edges: Edge[]; steps: MstStep[] };

export type Connectivity = { connected: boolean; components: number; visited_order: number[]; levels: number[]; sizes: number[] };
