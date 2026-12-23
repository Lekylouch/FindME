import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from app.adapters import connectivity_to_json, mst_to_json, network_to_json, path_to_json
from python.metro_graph.loader_v1 import load_graph_v1
from python.metro_graph.mst import kruskal, prim
from python.metro_graph.shortest_path import dijkstra
# Ancien import : from python.metro_graph.shortest_path import dijkstra, real_weight

# Sujet, version 1 : « les temps d'attente et de correspondance sont supposés négligeables ».
# Mettre False pour recompter les durées de correspondance de metro.txt.
NEGLECT_TRANSFERS = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    root = Path(__file__).resolve().parents[1]
    data_directory = root / "ressources" / "Version1"
    # Ancien code : app.state.graph = load_graph_v1(data_directory)
    app.state.graph = load_graph_v1(data_directory, neglect_transfers=NEGLECT_TRANSFERS)
    yield


app = FastAPI(title="FindME API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/network")
def get_network(request: Request):
    graph = request.app.state.graph
    return network_to_json(graph)


@app.get("/api/stations")
def get_stations(request: Request):
    graph = request.app.state.graph
    return [
        {
            "name": name,
            "ids": graph.vertices_of_station(name),
            "lines": graph.lines_of_station(name),
        }
        for name in graph.station_names()
    ]


@app.get("/api/path")
def get_path(
    request: Request,
    from_station: str = Query(..., alias="from"),
    to_station: str = Query(..., alias="to"),
    criterion: Literal["time", "transfers"] = "time",
):
    graph = request.app.state.graph

    for name in (from_station, to_station):
        if not graph.has_station(name):
            raise HTTPException(status_code=404, detail=f"Station inconnue : {name}")

    if from_station == to_station:
        raise HTTPException(status_code=400, detail="Le départ et l'arrivée doivent être différents.")

    sources = graph.vertices_of_station(from_station)
    targets = graph.vertices_of_station(to_station)
    # CORRECTION : à durée égale, « Plus rapide » pouvait ajouter des changements de ligne inutiles.
    # On classe désormais les chemins sur deux critères, en les combinant dans un seul poids entier :
    # le critère choisi d'abord, l'autre seulement pour départager les ex aequo.
    edges = graph.edges
    if criterion == "time":
        scale = len(edges) + 1  # plus grand que le nombre de correspondances d'un chemin

        def weight(edge):
            return edge.weight * scale + (edge.kind == "transfer")
    else:
        penalty = sum(edge.weight for edge in edges) + 1  # plus grand que la durée d'un chemin

        def weight(edge):
            return edge.weight + (penalty if edge.kind == "transfer" else 0)

    # Ancien code :
    # if criterion == "transfers":
    #     # La pénalité dépasse le coût de tout chemin simple : priorité aux correspondances.
    #     transfer_penalty = sum(edge.weight for edge in graph.edges) + 1
    #
    #     def transfer_weight(edge):
    #         return edge.weight + (transfer_penalty if edge.kind == "transfer" else 0)
    #
    #     weight = transfer_weight
    # else:
    #     weight = real_weight

    result = dijkstra(graph, sources, targets, weight=weight)
    if result is None:
        raise HTTPException(status_code=404, detail="Aucun itinéraire trouvé.")

    _, path = result
    return path_to_json(graph, path)


@app.get("/api/connectivity")
def get_connectivity(request: Request):
    graph = request.app.state.graph
    return connectivity_to_json(graph)


@app.get("/api/mst")
def get_mst(
    request: Request,
    algo: Literal["prim", "kruskal"] = "prim",
):
    graph = request.app.state.graph
    result = prim(graph) if algo == "prim" else kruskal(graph)
    if not result["spanning"]:
        raise HTTPException(status_code=409, detail="Le réseau n'est pas connexe : aucun arbre couvrant.")
    return mst_to_json(result, algo)

# Site construit (npm run build:local) servi par le même serveur, pour le lancement en un seul script.
# Placé après les routes /api pour ne pas les masquer.
STATIC = Path(__file__).resolve().parent / "static"
if STATIC.is_dir():
    mimetypes.add_type("text/javascript", ".js")  # certains Windows annoncent le JavaScript comme du texte
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="site")
