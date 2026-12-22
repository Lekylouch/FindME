from __future__ import annotations

from .lines import line_rank
from .models import Edge, Vertex
from .structures import merge_sort


class Graph:
    """Graphe non orienté valué : liste d'adjacence + liste plate d'arêtes.

    Un sommet = une station *sur une ligne*. Les sommets de même nom (correspondances)
    sont reliés par des arêtes de type "transfer".
    """

    def __init__(self, line_colors=None, size=(1000, 1000), background=None):
        self.vertices: dict[int, Vertex] = {}
        self.edges: list[Edge] = []
        self._adj: dict[int, list] = {}
        self._edge_of: dict[tuple, Edge] = {}
        self._by_name: dict[str, list] = {}
        self.line_colors = dict(line_colors or {})
        self.size = size              # (largeur, hauteur) du plan en unités de dessin
        self.demo = False             # True : mini réseau fictif de démonstration (V2)
        self.background = background  # URL de l'image de fond (V1) ou None (V2 : tracé vectoriel)

    def add_vertex(self, v: Vertex):
        if v.id in self.vertices:
            raise ValueError(f"Sommet en double : {v.id}")
        self.vertices[v.id] = v
        self._adj[v.id] = []
        self._by_name.setdefault(v.name, []).append(v.id)

    def add_edge(self, e: Edge):
        if e.a == e.b:
            raise ValueError(f"Boucle interdite sur {e.a}")
        if e.a not in self.vertices or e.b not in self.vertices:
            raise ValueError(f"Arête vers un sommet inconnu : {e.a}-{e.b}")
        if e.weight < 0:
            raise ValueError("Poids négatif interdit (Dijkstra)")
        key = (min(e.a, e.b), max(e.a, e.b))
        if key in self._edge_of:
            raise ValueError(f"Arête en double : {key}")
        self._edge_of[key] = e
        self.edges.append(e)
        self._adj[e.a].append((e.b, e))
        self._adj[e.b].append((e.a, e))

    def vertex(self, vid):
        return self.vertices[vid]

    def vertex_ids(self):
        return merge_sort(list(self.vertices))

    def neighbors(self, vid):
        return self._adj[vid]

    def edge_between(self, a, b):
        return self._edge_of[(min(a, b), max(a, b))]

    def vertices_of_station(self, name):
        return list(self._by_name.get(name, ()))

    def has_station(self, name):
        return name in self._by_name

    def station_names(self):
        return merge_sort(list(self._by_name))

    def lines_of_station(self, name):
        return merge_sort(list({self.vertices[v].line for v in self._by_name[name]}), key=lambda l: (line_rank(l), l))

    def lines(self):
        return merge_sort(list({v.line for v in self.vertices.values()}), key=lambda l: (line_rank(l), l))

    def vertices_where(self, lines=(), stations=()):
        lines, stations = set(lines), set(stations)
        return {v.id for v in self.vertices.values() if v.line in lines or v.name in stations}

    def __len__(self):
        return len(self.vertices)
