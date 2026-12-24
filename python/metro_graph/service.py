# AVERTISSEMENT : ancienne couche API, qui gère aussi la VERSION 2.
# Notre projet est la VERSION 1 : ce travail n'est ni demandé ni noté. Inutile d'y passer du temps.
# L'application utilise app/main.py (FastAPI) à la place ; seuls des tests s'en servent encore.
"""Couche « API » indépendante de HTTP (donc testable directement) : (méthode, chemin, corps) -> (statut, JSON)."""
from __future__ import annotations

from pathlib import Path

from .connectivity import check_connectivity
from .itinerary import build_itinerary
from .loader_v1 import load_graph_v1
from .loader_v2 import load_graph_v2
from .mst import kruskal, mst_to_dict
from .shortest_path import dijkstra, real_weight, zero_transfer_weight

VERSIONS = {
    "v1": {"label": "Version 1", "subtitle": "Données 1998 – 2002", "year": "1998-2002"},
    "v2": {"label": "Version 2", "subtitle": "Île-de-France Mobilités · GTFS", "year": "2024"},
}


class VersionError(Exception):
    """Version demandée inexistante ou non générée."""


class Networks:
    """Charge les versions disponibles et met en cache les résultats lourds (ACPM)."""

    def __init__(self, root: Path):
        self.graphs = {"v1": load_graph_v1(root / "data" / "v1")}
        self.errors = {}
        v2 = root / "data" / "v2" / "graph_v2.txt"
        if v2.exists():
            try:
                self.graphs["v2"] = load_graph_v2(v2)
            except Exception as exc:  # fichier corrompu : on le signale sans planter
                self.errors["v2"] = str(exc)
        self._mst = {}

    def versions(self):
        out = []
        for key, meta in VERSIONS.items():
            g = self.graphs.get(key)
            meta = dict(meta, subtitle="DÉMO · mini réseau fictif") if g is not None and g.demo else meta
            out.append({"id": key, **meta, "available": g is not None, "demo": bool(g and g.demo),
                        "stations": len(g.station_names()) if g else 0,
                        "error": self.errors.get(key)})
        return out

    def get(self, key):
        g = self.graphs.get(key) if isinstance(key, str) else None
        if g is None:
            raise VersionError(f"Version « {key} » indisponible.")
        return g

    def mst(self, key):
        g = self.get(key)  # valide d'abord le type et l'existence de la version
        if key not in self._mst:
            self._mst[key] = mst_to_dict(kruskal(g))
        return self._mst[key]


def graph_payload(g):
    return {
        "colors": g.line_colors,
        "lines": g.lines(),
        "image": {"width": g.size[0], "height": g.size[1], "url": g.background},
        "vertices": [{"id": v.id, "name": v.name, "line": v.line, "x": v.x, "y": v.y}
                     for v in map(g.vertex, g.vertex_ids())],
        "edges": [{"a": e.a, "b": e.b, "w": e.weight, "kind": e.kind} for e in g.edges],
        "stations": [{"name": n, "lines": g.lines_of_station(n)} for n in g.station_names()],
    }


def handle(net: Networks, method: str, path: str, query: dict, body: dict):
    """Retourne (code HTTP, objet JSON)."""
    version = (body.get("version") if method == "POST" else query.get("version", "v1")) or "v1"
    try:
        if path == "/api/versions" and method == "GET":
            return 200, net.versions()
        if path == "/api/graph" and method == "GET":
            return 200, graph_payload(net.get(version))
        if path == "/api/mst" and method == "POST":
            return 200, net.mst(version)
        if path == "/api/connectivity" and method == "POST":
            return 200, check_connectivity(net.get(version), _str_list(body, "closed_lines"),
                                           _str_list(body, "closed_stations"), _opt_str(body, "start"))
        if path == "/api/path" and method == "POST":
            return _path(net.get(version), body)
    except VersionError as exc:
        return 404, {"error": str(exc)}
    except ValueError as exc:
        return 400, {"error": str(exc)}
    return 404, {"error": "Route inconnue."}


def _str_list(body, key):
    """Liste de chaînes (absente ou null = liste vide) ; tout autre type -> ValueError (HTTP 400)."""
    value = body.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise ValueError(f"« {key} » doit être une liste de chaînes.")
    return value


def _opt_str(body, key):
    value = body.get(key)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"« {key} » doit être une chaîne.")
    return value


def _path(g, body):
    src, dst, mode = body.get("from"), body.get("to"), body.get("transfers", "real")
    for name in (src, dst):
        if not isinstance(name, str) or not name or not g.has_station(name):
            return 400, {"error": f"Station inconnue : {name!r}"}
    if src == dst:
        return 400, {"error": "Le départ et l'arrivée sont identiques."}
    if mode not in ("real", "zero"):
        return 400, {"error": "Mode de correspondance invalide."}
    weight = real_weight if mode == "real" else zero_transfer_weight
    res = dijkstra(g, g.vertices_of_station(src), g.vertices_of_station(dst), weight)
    if res is None:
        return 200, {"found": False, "from": src, "to": dst}
    dist, path = res
    segs = build_itinerary(g, path, count_transfers=(mode == "real"))
    return 200, {
        "found": True, "from": src, "to": dst, "transfers_mode": mode,
        "total_seconds": dist, "path": path, "segments": segs,
        "stats": {"stops": sum(len(s["stations"]) - 1 for s in segs if s["type"] == "ride"),
                  "transfers": sum(1 for s in segs if s["type"] == "transfer")},
    }
