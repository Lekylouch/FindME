"""Plus court chemin : Dijkstra avec tas binaire maison, O((V + E) log V)."""
from .models import TRANSFER
from .structures import MinHeap, merge_sort


def real_weight(e):
    return e.weight


def zero_transfer_weight(e):
    """Correspondances négligées (hypothèse du sujet pour V1/V2)."""
    return 0 if e.kind == TRANSFER else e.weight


def dijkstra(graph, sources, targets, weight=real_weight):
    """Multi-sources / multi-cibles : une station = plusieurs sommets (un par ligne).

    Tous les sommets de la station de départ démarrent à 0 ; on s'arrête dès qu'un sommet de
    la station d'arrivée sort du tas (optimal). Retourne (distance, chemin) ou None.
    """
    targets = set(targets)
    dist = {s: 0 for s in sources}
    prev = {}
    heap = MinHeap()
    for s in merge_sort(list(dist)):
        heap.push(0, s)
    done = set()
    while len(heap):
        d, u = heap.pop()
        if u in done:
            continue
        done.add(u)
        if u in targets:
            path = [u]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            path.reverse()
            return d, path
        for v, e in graph.neighbors(u):
            nd = d + weight(e)
            if v not in dist or nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heap.push(nd, v)
    return None
