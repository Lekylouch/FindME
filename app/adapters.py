from python.metro_graph.graph import Graph
from python.metro_graph.itinerary import build_itinerary
from python.metro_graph.connectivity import check_connectivity


def network_to_json(graph: Graph) -> dict:
    stations = []

    for vertex in graph.vertices.values():
        if vertex.x is None or vertex.y is None:
            raise ValueError(f"Coordonnées absentes pour le sommet {vertex.id}")

        stations.append({
            "id": vertex.id,
            "name": vertex.name,
            "line": vertex.line,
            "terminus": vertex.is_terminus,
            "branch": vertex.branch,
            "x": vertex.x,
            "y": vertex.y,
        })

    edges = []
    for edge in graph.edges:
        edges.append({
            "u": edge.a,
            "v": edge.b,
            "w": edge.weight,
            "kind": edge.kind,
        })

    lines = []
    for line in graph.lines():
        lines.append({
            "id": line,
            "color": graph.line_colors[line],
        })

    return {
        "stations": stations,
        "edges": edges,
        "lines": lines,
    }


def path_to_json(graph: Graph, path: list[int]) -> dict:
    itinerary = build_itinerary(graph, path)
    segments = []
    transfers = []

    for part in itinerary:
        if part["type"] == "transfer":
            transfers.append(part["station"])
            continue

        directions = part["direction"]
        if not directions:
            raise ValueError(f"Aucune direction trouvée pour la ligne {part['line']}")

        segments.append({
            "line": part["line"],
            # CORRECTION : avant une fourche (lignes 7, 10, 13, 7bis), il y a deux terminus possibles.
            # Ancien code, qui n'en affichait qu'un et pouvait tromper le voyageur :
            # "direction": directions[0],
            "direction": " ou ".join(directions),
            "from": part["stations"][0],
            "to": part["stations"][-1],
            "stops": part["vertices"],
            "duration_s": part["duration"],
        })

    total_s = sum(
        graph.edge_between(a, b).weight
        for a, b in zip(path, path[1:])
    )

    return {
        "total_s": total_s,
        "path": path,
        "segments": segments,
        "transfers": transfers,
    }


def connectivity_to_json(graph: Graph) -> dict:
    result = check_connectivity(graph)
    # Niveau BFS de chaque sommet, rangé par numéro de sommet (-1 = non atteint).
    level_of = dict(zip(result["bfs"]["order"], result["bfs"]["levels"]))
    return {
        "connected": result["connected"],
        "components": len(result["components"]),
        "visited_order": result["bfs"]["order"],
        # CORRECTION : le contrat d'API demande levels[numéro du sommet].
        # Ancien code, qui rangeait les niveaux dans l'ordre de visite (onde de couleurs fausse) :
        # "levels": result["bfs"]["levels"],
        "levels": [level_of.get(vertex_id, -1) for vertex_id in graph.vertex_ids()],
        "sizes": [component["size"] for component in result["components"]],
    }


def mst_to_json(result: dict, algo: str) -> dict:
    tree = result["edges"]
    return {
        "algo": algo,
        "total_w": result["total"],
        "edges": [
            {"u": edge.a, "v": edge.b, "w": edge.weight, "kind": edge.kind}
            for edge, _ in tree
        ],
        "steps": [
            {
                "i": index,
                "edge": {"u": edge.a, "v": edge.b, "w": edge.weight},
                "cumul_w": cumulative,
            }
            for index, (edge, cumulative) in enumerate(tree, start=1)
        ],
    }