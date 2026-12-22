"""Arbre couvrant de poids minimum : Kruskal (principal) + Prim (vérification croisée)."""
from .models import TRANSFER
from .structures import MinHeap, UnionFind, merge_sort


def kruskal(graph, excluded=frozenset()):
    """Kruskal : arêtes triées par poids ; on garde celles qui ne ferment pas de cycle. O(E log E)."""
    ids = [v for v in graph.vertex_ids() if v not in excluded]
    uf = UnionFind(ids)
    candidates = merge_sort(
        [e for e in graph.edges if e.a not in excluded and e.b not in excluded],
        key=lambda e: (e.weight, min(e.a, e.b), max(e.a, e.b)),
    )
    tree, total, examined = [], 0, 0
    for e in candidates:
        examined += 1
        if uf.union(e.a, e.b):
            total += e.weight
            tree.append((e, total))
            if uf.count == 1:
                break
    return {"edges": tree, "total": total, "examined": examined, "spanning": uf.count == 1}


def mst_to_dict(res):
    return {
        "algorithm": "Kruskal",
        "total_weight": res["total"],
        "edge_count": len(res["edges"]),
        "examined": res["examined"],
        "is_spanning_tree": res["spanning"],
        "transfer_edges": sum(1 for e, _ in res["edges"] if e.kind == TRANSFER),
        "edges": [{"a": e.a, "b": e.b, "w": e.weight, "kind": e.kind, "order": i + 1, "cumulative": c}
                  for i, (e, c) in enumerate(res["edges"])],
    }


def prim(graph, start=None):
    """Prim avec tas binaire ; renvoie aussi les arêtes dans l'ordre de sélection."""
    ids = graph.vertex_ids()
    start = ids[0] if start is None else start
    in_tree, total, tree = {start}, 0, []
    heap = MinHeap()
    for v, e in graph.neighbors(start):
        heap.push(e.weight, (v, e.a, e.b))
    while len(heap) and len(in_tree) < len(ids):
        w, (v, a, b) = heap.pop()
        if v in in_tree:
            continue
        in_tree.add(v)
        total += w
        tree.append((graph.edge_between(a, b), total))
        for nv, ne in graph.neighbors(v):
            if nv not in in_tree:
                heap.push(ne.weight, (nv, ne.a, ne.b))
    return {"edges": tree, "total": total, "spanning": len(in_tree) == len(ids)}
