# AVERTISSEMENT : code de la VERSION 2 (chargement du graphe GTFS).
# Notre projet est la VERSION 1 : ce travail n'est ni demandé ni noté. Inutile d'y passer du temps.
# Il n'est pas utilisé par l'application (seul service.py l'importe).
"""Chargement du graphe V2 depuis graph_v2.txt (produit par gtfs.prepare_graph)."""
from __future__ import annotations

import math
from pathlib import Path

from .graph import Graph
from .models import Edge, Vertex

PLAN_WIDTH = 1100  # largeur du plan en unités de dessin


def load_graph_v2(path) -> Graph:
    lines_colors, raw_vertices, raw_edges = {}, [], []
    text = Path(path).read_text(encoding="utf-8-sig")
    demo = text.startswith("# DEMO")
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        p = line.split("\t")
        if p[0] == "L":
            lines_colors[p[1]] = "#" + p[2].lstrip("#")
        elif p[0] == "V":
            raw_vertices.append((int(p[1]), p[2], p[3], float(p[4]), float(p[5])))
        elif p[0] == "E":
            raw_edges.append((int(p[1]), int(p[2]), int(p[3]), p[4]))
    if not raw_vertices:
        raise ValueError("graph_v2.txt vide")

    # projection équirectangulaire corrigée de la latitude -> plan en pixels
    lats = [v[3] for v in raw_vertices]
    lons = [v[4] for v in raw_vertices]
    kx = math.cos(math.radians(sum(lats) / len(lats)))
    span_x = max((max(lons) - min(lons)) * kx, 1e-9)
    scale = (PLAN_WIDTH - 80) / span_x
    height = (max(lats) - min(lats)) * scale + 80

    ride_deg = {}
    for a, b, _, kind in raw_edges:
        if kind == "ride":
            ride_deg[a] = ride_deg.get(a, 0) + 1
            ride_deg[b] = ride_deg.get(b, 0) + 1
    g = Graph(line_colors=lines_colors, size=(PLAN_WIDTH, round(height)), background=None)
    g.demo = demo
    for vid, name, line, lat, lon in raw_vertices:
        x = 40 + (lon - min(lons)) * kx * scale
        y = 40 + (max(lats) - lat) * scale
        g.add_vertex(Vertex(vid, name, line, ride_deg.get(vid, 0) == 1, 0, round(x, 1), round(y, 1)))
    for a, b, w, kind in raw_edges:
        g.add_edge(Edge(a, b, w, kind))
    return g
