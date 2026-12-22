"""Connexité par parcours en largeur (BFS), O(V + E)."""
from .structures import Queue, merge_sort


def bfs(graph, start, excluded=frozenset()):
    """Retourne (ordre de visite, niveau de chaque sommet atteint)."""
    level = {start: 0}
    order = [start]
    queue = Queue()
    queue.push(start)
    while len(queue):
        u = queue.pop()
        for v, _ in graph.neighbors(u):
            if v in excluded or v in level:
                continue
            level[v] = level[u] + 1
            order.append(v)
            queue.push(v)
    return order, level


def connected_components(graph, excluded=frozenset()):
    """Composantes connexes, la plus grande en premier."""
    seen, comps = set(), []
    for vid in graph.vertex_ids():
        if vid in excluded or vid in seen:
            continue
        order, _ = bfs(graph, vid, excluded)
        seen.update(order)
        comps.append(order)
    return merge_sort(comps, key=lambda c: -len(c))


def check_connectivity(graph, closed_lines=(), closed_stations=(), bfs_station=None):
    """Vérifie que, depuis n'importe quelle station, on atteint toutes les autres.

    closed_lines / closed_stations : fermetures simulées (sommets retirés du graphe).
    """
    lines = graph.lines()
    for ln in closed_lines:
        if ln not in lines:
            raise ValueError(f"Ligne inconnue : {ln}")
    for st in closed_stations:
        if not graph.has_station(st):
            raise ValueError(f"Station inconnue : {st}")
    excluded = graph.vertices_where(closed_lines, closed_stations)
    comps = connected_components(graph, excluded)
    if not comps:
        raise ValueError("Plus aucun sommet : tout le réseau est fermé.")
    start = min(comps[0])
    if bfs_station and graph.has_station(bfs_station):
        cands = [v for v in graph.vertices_of_station(bfs_station) if v not in excluded]
        if cands:
            start = min(cands)
    order, level = bfs(graph, start, excluded)

    def names(ids):
        return merge_sort(list({graph.vertex(i).name for i in ids}))

    return {
        "connected": len(comps) == 1,
        "algorithm": "BFS",
        "vertex_count": len(graph) - len(excluded),
        "components": [{"size": len(c), "vertices": c, "stations": names(c)} for c in comps],
        "excluded": merge_sort(list(excluded)),
        "bfs": {"start": start, "order": order, "levels": [level[v] for v in order], "depth": max(level.values())},
    }
