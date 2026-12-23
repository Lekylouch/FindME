"""Chargement de la Version 1 : metro.txt (sommets/arêtes) + pospoints.txt (pixels).

Les données ont quelques défauts, corrigés ici de façon explicite :
  * espaces doubles dans 4 lignes « V » de metro.txt ;
  * un point parasite « Nice » (69;69) et une coquille « Place d'Itali » dans pospoints.txt ;
  * pospoints.txt contient plusieurs points par station et par ligne (une station de
    correspondance est dessinée plusieurs fois) et n'a pas d'identifiant de sommet.
    On le range donc ligne par ligne (l'ordre du fichier suit LINE_ORDER), puis on
    moyenne les points d'une même station sur une même ligne.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .graph import Graph
from .lines import LINE_COLORS, LINE_ORDER
from .models import RIDE, TRANSFER, Edge, Vertex
from .structures import merge_sort

_V_RE = re.compile(r"^V\s+(\d+)\s+(.+?)\s*;\s*(\S+)\s*;\s*(True|False)\s+(\d+)\s*$")
_E_RE = re.compile(r"^E\s+(\d+)\s+(\d+)\s+(\d+)\s*$")

NAME_FIXES = {"Place d'Itali": "Place d'Italie"}
IGNORED_POINTS = {"Nice"}


@dataclass(frozen=True)
class _Point:
    x: int
    y: int
    name: str


def _parse_metro(path: Path):
    raw_vertices: dict[int, tuple[str, str, bool, int]] = {}
    raw_edges: list[tuple[int, int, int]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if m := _V_RE.match(line.strip()):
            raw_vertices[int(m[1])] = (m[2].strip(), m[3], m[4] == "True", int(m[5]))
        elif m := _E_RE.match(line.strip()):
            raw_edges.append((int(m[1]), int(m[2]), int(m[3])))
    return raw_vertices, raw_edges


def _parse_points(path: Path) -> list[_Point]:
    points: list[_Point] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        x, y, name = line.split(";", 2)
        name = NAME_FIXES.get(name.replace("@", " ").strip(), name.replace("@", " ").strip())
        if name in IGNORED_POINTS:
            continue
        points.append(_Point(int(x), int(y), name))
    return points


def _segment_by_line(points: list[_Point], names_by_line: dict[str, set[str]]):
    """Découpe la liste de points en blocs consécutifs, un par ligne."""
    segments: dict[str, list[_Point]] = {}
    i = 0
    for line in LINE_ORDER:
        names = names_by_line.get(line, set())
        j = i
        while j < len(points) and points[j].name in names:
            j += 1
        segments[line] = points[i:j]
        i = j
    return segments


def _centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def assign_positions(raw_vertices, raw_edges, points):
    """Associe à chaque sommet (station, ligne) un pixel. Retourne (positions, nb_replis)."""
    names_by_line: dict[str, set[str]] = {}
    for name, line, *_ in raw_vertices.values():
        names_by_line.setdefault(line, set()).add(name)
    segments = _segment_by_line(points, names_by_line)

    pos: dict[int, tuple[float, float]] = {}
    for vid, (name, line, *_) in raw_vertices.items():
        pts = [(p.x, p.y) for p in segments.get(line, []) if p.name == name]
        if pts:
            pos[vid] = _centroid(pts)

    # Repli : le bloc de la ligne a "avalé" ou omis le point (frontières ambiguës entre
    # lignes voisines, ligne 14 quasi absente). On prend, parmi tous les points portant
    # ce nom, celui le plus proche des voisins déjà placés sur la même ligne.
    by_name: dict[str, list[_Point]] = {}
    for p in points:
        by_name.setdefault(p.name, []).append(p)
    ride_nb: dict[int, list[int]] = {v: [] for v in raw_vertices}
    for a, b, _ in raw_edges:
        if raw_vertices[a][1] == raw_vertices[b][1]:
            ride_nb[a].append(b)
            ride_nb[b].append(a)

    missing = [v for v in raw_vertices if v not in pos]
    fallback = len(missing)
    for _ in range(5):
        for vid in list(missing):
            cands = by_name.get(raw_vertices[vid][0], [])
            if not cands:
                raise ValueError(f"Aucune position pour {raw_vertices[vid][0]!r}")
            refs = [pos[n] for n in ride_nb[vid] if n in pos]
            if refs:
                c = _centroid(refs)
                best = min(cands, key=lambda p: (p.x - c[0]) ** 2 + (p.y - c[1]) ** 2)
                pos[vid] = (best.x, best.y)
                missing.remove(vid)
    for vid in missing:  # derniers recours : barycentre de tous les points du nom
        pos[vid] = _centroid([(p.x, p.y) for p in by_name[raw_vertices[vid][0]]])
    return pos, fallback


def load_graph_v1(data_dir: str | Path, neglect_transfers: bool = False) -> Graph:
    """neglect_transfers=True : correspondances à 0 s, comme le demande le sujet en version 1."""
    data_dir = Path(data_dir)
    raw_vertices, raw_edges = _parse_metro(data_dir / "metro.txt")
    points = _parse_points(data_dir / "pospoints.txt")
    positions, _ = assign_positions(raw_vertices, raw_edges, points)

    g = Graph(line_colors=LINE_COLORS, size=(987, 952), background="/assets/metro_v1.png")
    for vid, (name, line, terminus, branch) in merge_sort(list(raw_vertices.items()), key=lambda kv: kv[0]):
        x, y = positions[vid]
        g.add_vertex(Vertex(vid, name, line, terminus, branch, round(x, 1), round(y, 1)))
    for a, b, w in raw_edges:
        va, vb = g.vertex(a), g.vertex(b)
        kind = TRANSFER if (va.name == vb.name and va.line != vb.line) else RIDE
        if neglect_transfers and kind == TRANSFER:
            w = 0  # metro.txt donne 180 à 300 s, que le sujet demande de négliger
        g.add_edge(Edge(a, b, w, kind))
    return g
