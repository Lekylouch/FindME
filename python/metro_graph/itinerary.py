"""Transforme une liste de sommets en itinéraire lisible (tronçons, directions)."""
from __future__ import annotations


from .models import RIDE, TRANSFER
from .structures import merge_sort


def forward_termini(graph, line: str, prev: "int | None", last: int) -> list:
    """Direction : terminus de la ligne atteints en continuant après ``last`` (sans revenir sur ``prev``).

    On parcourt la ligne vers l'avant. Les terminus **déclarés dans les données** (champ « terminus »)
    sont prioritaires : ils gèrent les branches (ligne 7 à Maison Blanche, ligne 13 à La Fourche) et les
    boucles (7bis, Auteuil sur la 10) où « extrémité du graphe » ne veut rien dire. À défaut de terminus
    déclaré, on retient les sommets sans suite (impasses). Si ``last`` est lui-même le terminus, c'est la direction.
    """
    if graph.vertex(last).is_terminus:      # on arrive au terminus : c'est la direction
        return [graph.vertex(last).name]
    seen = {last} | ({prev} if prev is not None else set())
    stack, declared, dead_ends = [last], [], []
    while stack:
        u = stack.pop()
        nxt = [v for v, e in graph.neighbors(u)
               if e.kind == RIDE and graph.vertex(v).line == line and v not in seen]
        if not nxt:
            dead_ends.append(u)
        if graph.vertex(u).is_terminus and u != last:
            declared.append(u)
        for v in nxt:
            seen.add(v)
            stack.append(v)
    chosen = declared or dead_ends
    return merge_sort(list({graph.vertex(v).name for v in chosen}))


def build_itinerary(graph, path: list, count_transfers: bool = True) -> list:
    segments: list[dict] = []
    ride = [path[0]]

    def flush():
        if len(ride) >= 2:
            v0 = graph.vertex(ride[0])
            dur = sum(graph.edge_between(a, b).weight for a, b in zip(ride, ride[1:]))
            segments.append({
                "type": "ride", "line": v0.line, "vertices": list(ride),
                "stations": [graph.vertex(i).name for i in ride],
                "duration": dur,
                "direction": forward_termini(graph, v0.line, ride[-2], ride[-1]),
            })

    for a, b in zip(path, path[1:]):
        e = graph.edge_between(a, b)
        if e.kind == TRANSFER:
            flush()
            segments.append({
                "type": "transfer", "station": graph.vertex(a).name,
                "from_line": graph.vertex(a).line, "to_line": graph.vertex(b).line,
                "vertices": [a, b], "duration": e.weight if count_transfers else 0,
            })
            ride = [b]
        else:
            ride.append(b)
    flush()
    return segments
