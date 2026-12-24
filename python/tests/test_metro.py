import json
import random
import re
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
REPO = ROOT.parent
sys.path.insert(0, str(REPO))  # pour importer app/ et lancer.py

# CORRECTION : les tests visaient une ancienne organisation du projet (python/data/v1, server.py, python/web).
# Les données sont dans ressources/Version1 et le serveur est app/main.py.
# Ancien chemin : ROOT / "data" / "v1"
DATA = REPO / "ressources" / "Version1"

import gtfs_fixture  # noqa: E402
from metro_graph.connectivity import bfs, check_connectivity, connected_components  # noqa: E402
from metro_graph.graph import Graph  # noqa: E402
from metro_graph.gtfs import parse_time, prepare_graph  # noqa: E402
from metro_graph.itinerary import build_itinerary  # noqa: E402
from metro_graph.loader_v1 import load_graph_v1  # noqa: E402
from metro_graph.loader_v2 import load_graph_v2  # noqa: E402
from metro_graph.models import TRANSFER, Edge, Vertex  # noqa: E402
from metro_graph.mst import kruskal, prim  # noqa: E402
from metro_graph.service import Networks, handle  # noqa: E402
from metro_graph.shortest_path import dijkstra, real_weight, zero_transfer_weight  # noqa: E402
from metro_graph.structures import MinHeap, Queue, UnionFind, merge_sort  # noqa: E402


# ---- références « force brute » volontairement différentes des algorithmes testés -----------
def bellman_ford(g, sources, weight):
    INF = float("inf")
    dist = {v: INF for v in g.vertices}
    for s in sources:
        dist[s] = 0
    for _ in range(len(g)):
        changed = False
        for e in g.edges:
            w = weight(e)
            if dist[e.a] + w < dist[e.b]:
                dist[e.b] = dist[e.a] + w; changed = True
            if dist[e.b] + w < dist[e.a]:
                dist[e.a] = dist[e.b] + w; changed = True
        if not changed:
            break
    return dist


class StructuresTest(unittest.TestCase):
    def test_heap_sorts(self):
        rng = random.Random(1)
        data = [rng.randint(0, 1000) for _ in range(500)]
        h = MinHeap()
        for x in data:
            h.push(x, x)
        self.assertEqual([h.pop()[0] for _ in data], sorted(data))

    def test_queue_fifo(self):
        q = Queue()
        for i in range(5):
            q.push(i)
        self.assertEqual([q.pop() for _ in range(5)], [0, 1, 2, 3, 4])

    def test_merge_sort_stable_and_correct(self):
        rng = random.Random(2)
        data = [(rng.randint(0, 20), i) for i in range(300)]
        self.assertEqual(merge_sort(data, key=lambda t: t[0]), sorted(data, key=lambda t: t[0]))

    def test_union_find(self):
        uf = UnionFind(range(5))
        self.assertTrue(uf.union(0, 1) and uf.union(1, 2))
        self.assertFalse(uf.union(0, 2))
        self.assertEqual(uf.count, 3)


class V1Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = load_graph_v1(DATA)

    def test_loading(self):
        g = self.g
        self.assertEqual((len(g), len(g.edges)), (376, 473))
        self.assertEqual(sum(e.kind == TRANSFER for e in g.edges), 110)
        self.assertTrue(all(0 <= v.x <= 987 and 0 <= v.y <= 952 for v in g.vertices.values()))

    def test_connectivity_and_bfs(self):
        rep = check_connectivity(self.g)
        self.assertTrue(rep["connected"])
        self.assertEqual(len(rep["bfs"]["order"]), 376)
        bf = bellman_ford(self.g, [rep["bfs"]["start"]], lambda e: 1)
        _, level = bfs(self.g, rep["bfs"]["start"])
        self.assertTrue(all(level[v] == bf[v] for v in level))

    def test_closing_a_station_disconnects_exactly(self):
        """Valeurs relevées sur le plan : fermer Alésia isole Porte d'Orléans ; fermer Argentine coupe 5 sommets."""
        rep = check_connectivity(self.g, closed_stations=["Alésia"])
        self.assertFalse(rep["connected"])
        self.assertEqual([c["size"] for c in rep["components"]], [374, 1])
        self.assertEqual(rep["components"][1]["stations"], ["Porte d'Orléans"])
        rep = check_connectivity(self.g, closed_stations=["Argentine"])
        self.assertEqual([c["size"] for c in rep["components"]], [370, 5])
        self.assertIn("Grande Arche de la Défense", rep["components"][1]["stations"])
        self.assertTrue(check_connectivity(self.g, closed_lines=["4"])["connected"])

    def test_kruskal_equals_prim(self):
        k, p = kruskal(self.g), prim(self.g)
        self.assertTrue(k["spanning"] and p["spanning"])
        self.assertEqual(len(k["edges"]), len(self.g) - 1)
        self.assertEqual(k["total"], p["total"])
        weights = [e.weight for e, _ in k["edges"]]
        self.assertEqual(weights, sorted(weights))

    def test_dijkstra_equals_bellman_ford(self):
        g, rng = self.g, random.Random(7)
        names = g.station_names()
        for weight in (real_weight, zero_transfer_weight):
            for _ in range(25):
                s, t = rng.sample(names, 2)
                S, T = g.vertices_of_station(s), g.vertices_of_station(t)
                bf = bellman_ford(g, S, weight)
                self.assertEqual(dijkstra(g, S, T, weight)[0], min(bf[v] for v in T))

    def test_reference_trip(self):
        g = self.g
        d, path = dijkstra(g, g.vertices_of_station("Saint-Denis-Université"), g.vertices_of_station("Villejuif, Louis Aragon"))
        self.assertEqual(d, 33 * 60 + 13)  # valeur de la capture du sujet
        segs = build_itinerary(g, path)
        self.assertEqual(sum(s["duration"] for s in segs), d)
        self.assertEqual([s["line"] for s in segs if s["type"] == "ride"], ["13", "1", "7"])
        d2, _ = dijkstra(g, g.vertices_of_station("Pont de Neuilly"), g.vertices_of_station("Villejuif, P. Vaillant Couturier"))
        self.assertEqual(d2, 22 * 60 + 51)  # 2e capture du sujet (00:22:51)

    def test_terminus_flags_match_graph_ends(self):
        """Terminus déclarés = extrémités du graphe pour 15 lignes sur 16 ; seule la 7bis (boucle) fait exception."""
        deg = {v: 0 for v in self.g.vertices}
        for e in self.g.edges:
            if e.kind != TRANSFER:
                deg[e.a] += 1; deg[e.b] += 1
        for line in self.g.lines():
            flagged = {v.id for v in self.g.vertices.values() if v.line == line and v.is_terminus}
            leaves = {v for v, d in deg.items() if self.g.vertex(v).line == line and d == 1}
            if line == "7bis":
                self.assertEqual({self.g.vertex(i).name for i in flagged}, {"Louis Blanc", "Pré-Saint-Gervais"})
            else:
                self.assertEqual(flagged, leaves, f"ligne {line}")

    def test_directions_branches_loops_and_terminus(self):
        def directions(a, b):
            _, path = dijkstra(self.g, self.g.vertices_of_station(a), self.g.vertices_of_station(b))
            return [s["direction"] for s in build_itinerary(self.g, path) if s["type"] == "ride"]
        # branche de la ligne 7 : avant Maison Blanche les deux terminus sont possibles, après un seul
        self.assertEqual(directions("Place d'Italie", "Maison Blanche"), [["Mairie d'Ivry", "Villejuif, Louis Aragon"]])
        self.assertEqual(directions("Place d'Italie", "Mairie d'Ivry"), [["Mairie d'Ivry"]])
        self.assertEqual(directions("Place d'Italie", "Villejuif, Louis Aragon"), [["Villejuif, Louis Aragon"]])
        # boucle de la 7bis : le terminus est Pré-Saint-Gervais, on ne tourne pas indéfiniment
        self.assertEqual(directions("Louis Blanc", "Place des Fêtes"), [["Pré-Saint-Gervais"]])
        self.assertEqual(directions("Botzaris", "Pré-Saint-Gervais"), [["Pré-Saint-Gervais"]])
        # arriver au terminus = direction du terminus
        self.assertEqual(directions("Gare du Nord", "Porte de Clignancourt"), [["Porte de Clignancourt"]])

    def test_disconnected_detected(self):
        h = Graph()
        for i in range(4):
            h.add_vertex(Vertex(i, f"S{i}", "1"))
        h.add_edge(Edge(0, 1, 5)); h.add_edge(Edge(2, 3, 5))
        self.assertFalse(check_connectivity(h)["connected"])
        self.assertIsNone(dijkstra(h, [0], [3]))


class V2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        gtfs = gtfs_fixture.build(Path(cls.tmp.name) / "gtfs")
        out = Path(cls.tmp.name) / "graph_v2.txt"
        prepare_graph(gtfs, out, log=lambda *_: None)
        cls.g = load_graph_v2(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def edge(self, a, la, b, lb):
        g = self.g
        va = next(v for v in g.vertices.values() if (v.name, v.line) == (a, la))
        vb = next(v for v in g.vertices.values() if (v.name, v.line) == (b, lb))
        return g.edge_between(va.id, vb.id)

    def test_parse_time_after_midnight(self):
        self.assertEqual(parse_time("25:06:00"), 25 * 3600 + 6 * 60)

    def test_only_metro_lines(self):
        self.assertEqual(set(self.g.lines()), {"1", "2", "7"})
        self.assertFalse(self.g.has_station("BusStop"))
        self.assertEqual(self.g.line_colors["1"], "#FFCD00")

    def test_ride_weights(self):
        self.assertEqual(self.edge("Alpha", "1", "Bravo", "1").weight, 120 + 10)
        self.assertEqual(self.edge("Bravo", "1", "Hub", "1").weight, 180 + 10)
        self.assertEqual(self.edge("Hub", "2", "Foxtrot", "2").weight, 300 + 10)

    def test_branches_both_present(self):
        self.assertEqual(self.edge("Hotel", "7", "India", "7").kind, "ride")
        self.assertEqual(self.edge("Hotel", "7", "Juliet", "7").kind, "ride")

    def test_transfer_uses_transfers_txt(self):
        e = self.edge("Hub", "1", "Hub", "2")
        self.assertEqual((e.kind, e.weight), (TRANSFER, 95))

    def test_graph_connected_components(self):
        comps = connected_components(self.g)
        self.assertEqual(len(comps), 2)  # lignes 1+2 reliées par Hub ; ligne 7 isolée

    def test_dijkstra_across_transfer(self):
        g = self.g
        d, path = dijkstra(g, g.vertices_of_station("Alpha"), g.vertices_of_station("Foxtrot"))
        self.assertEqual(d, 130 + 190 + 95 + 310)
        self.assertEqual([s["type"] for s in build_itinerary(g, path)], ["ride", "transfer", "ride"])
        self.assertEqual(dijkstra(g, g.vertices_of_station("Alpha"), g.vertices_of_station("Foxtrot"), zero_transfer_weight)[0], 130 + 190 + 310)

    def test_zip_and_nested_folder_give_same_graph(self):
        import shutil
        base = Path(self.tmp.name)
        shutil.make_archive(str(base / "idfm"), "zip", base / "gtfs")
        nested = base / "download" / "sous" / "dossier"
        shutil.copytree(base / "gtfs", nested)
        ref = (base / "graph_v2.txt").read_text(encoding="utf-8")
        from metro_graph.gtfs import find_gtfs
        self.assertEqual(find_gtfs(base / "download"), nested)
        for src in (base / "idfm.zip", nested):
            out = base / f"out_{src.suffix or 'dir'}.txt"
            prepare_graph(src, out, log=lambda *_: None)
            self.assertEqual(out.read_text(encoding="utf-8"), ref)
        with self.assertRaises(FileNotFoundError):
            prepare_graph(base / "nope", base / "x.txt", log=lambda *_: None)

    def test_blank_times_are_tolerated(self):
        """Horaire d'arrivée vide (arrêt non horodaté) : on utilise le départ ; les deux vides : arrêt ignoré."""
        import csv
        import shutil
        base = Path(self.tmp.name) / "blank"
        shutil.copytree(Path(self.tmp.name) / "gtfs", base)
        rows = list(csv.reader(open(base / "stop_times.txt", encoding="utf-8", newline="")))
        head = rows[0]
        for r in rows[1:]:
            if r[head.index("trip_id")] == "t1a" and r[head.index("stop_id")] == "PB":
                r[head.index("arrival_time")] = ""
            if r[head.index("trip_id")] == "t2a" and r[head.index("stop_id")] == "PF":
                r[head.index("arrival_time")] = ""; r[head.index("departure_time")] = ""
        csv.writer(open(base / "stop_times.txt", "w", encoding="utf-8", newline="")).writerows(rows)
        out = Path(self.tmp.name) / "blank_graph.txt"
        prepare_graph(base, out, log=lambda *_: None)
        g = load_graph_v2(out)
        self.assertFalse(g.has_station("Foxtrot") and any(v.line == "2" and v.name == "Foxtrot" for v in g.vertices.values()))
        va = next(v for v in g.vertices.values() if (v.name, v.line) == ("Alpha", "1"))
        vb = next(v for v in g.vertices.values() if (v.name, v.line) == ("Bravo", "1"))
        self.assertEqual(g.edge_between(va.id, vb.id).weight, 120 + 10)

    def test_v2_terminus_are_line_ends(self):
        ends = {(v.name, v.line) for v in self.g.vertices.values() if v.is_terminus}
        self.assertEqual(ends, {("Alpha", "1"), ("Delta", "1"), ("Echo", "2"), ("Foxtrot", "2"), ("Golf", "7"), ("India", "7"), ("Juliet", "7")})

    def test_demo_flag_roundtrip(self):
        out = Path(self.tmp.name) / "demo_graph.txt"
        prepare_graph(Path(self.tmp.name) / "gtfs", out, log=lambda *_: None, demo=True)
        self.assertTrue(out.read_text(encoding="utf-8").startswith("# DEMO"))
        self.assertTrue(load_graph_v2(out).demo)
        self.assertFalse(self.g.demo)

    def test_projection_inside_plan(self):
        w, h = self.g.size
        self.assertTrue(all(0 <= v.x <= w and 0 <= v.y <= h for v in self.g.vertices.values()))


class RealDataTrapsTest(unittest.TestCase):
    """Pièges attendus dans les vrais fichiers IDFM (le parent_station est un pôle d'échange multi-noms)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name) / "gtfs"
        d.mkdir()
        w = gtfs_fixture._write
        w(d / "routes.txt", ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color"],
          [["R4", "A", "4", "Ligne 4", "1", ""], ["R9", "A", "9", "Ligne 9", "1", "000000"]])
        w(d / "trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"],
          [["R4", "S", "t4", "X", "0"], ["R9", "S", "t9", "Y", "0"]])
        w(d / "stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"], [
            ["HUB1", "Chatelet - Les Halles", 48.860, 2.346, 1, ""], ["HUB2", "Autre pole", 48.870, 2.360, 1, ""],
            ["PA", "Etienne Marcel", 48.864, 2.351, 0, "HUB1"], ["PB", "Les Halles", 48.862, 2.346, 0, "HUB1"],
            ["PC", "Chatelet", 48.860, 2.346, 0, "HUB1"], ["PD", "Chatelet", 48.8601, 2.3461, 0, "HUB1"],
            ["PE", "Autre", 48.870, 2.360, 0, "HUB2"]])
        rows = [["t4", "08:00:00", "08:00:00", "PA", 0], ["t4", "08:01:00", "08:01:00", "PB", 1], ["t4", "08:03:00", "08:03:00", "PC", 2],
                ["t4", "08:04:00", "08:04:00", "GHOST", 3], ["t9", "09:00:00", "09:00:00", "PD", 0], ["t9", "09:02:00", "09:02:00", "PE", 1]]
        w(d / "stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], rows)
        cls.log = []
        out = Path(cls.tmp.name) / "g.txt"
        prepare_graph(d, out, log=cls.log.append)
        cls.g = load_graph_v2(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_station_name_is_the_stop_name_not_the_hub_name(self):
        names = {v.name for v in self.g.vertices.values()}
        self.assertEqual(names, {"Etienne Marcel", "Les Halles", "Chatelet", "Autre"})
        self.assertNotIn("Chatelet - Les Halles", names)

    def test_two_stations_of_the_same_hub_are_not_merged(self):
        def vid(name, line):
            return next(v.id for v in self.g.vertices.values() if (v.name, v.line) == (name, line))
        self.assertEqual(self.g.edge_between(vid("Etienne Marcel", "4"), vid("Les Halles", "4")).weight, 60 + 10)
        self.assertEqual(self.g.edge_between(vid("Les Halles", "4"), vid("Chatelet", "4")).weight, 120 + 10)

    def test_transfer_between_lines_of_same_station_default_duration(self):
        e = next(e for e in self.g.edges if e.kind == TRANSFER)
        self.assertEqual(e.weight, 180)

    def test_official_colors_when_route_color_missing_or_black(self):
        self.assertEqual(self.g.line_colors["4"], "#C04191")
        self.assertEqual(self.g.line_colors["9"], "#D5C900")

    def test_parent_naming_option_is_available_and_flags_merges(self):
        log = []
        out = Path(self.tmp.name) / "gp.txt"
        prepare_graph(Path(self.tmp.name) / "gtfs", out, log=log.append, noms="parent")
        names = {v.name for v in load_graph_v2(out).vertices.values()}
        self.assertIn("Chatelet - Les Halles", names)
        self.assertIn("fusionnés", "\n".join(log))       # le diagnostic signale la fusion de stations consécutives

    def test_diagnostics_report_problems(self):
        text = "\n".join(self.log)
        self.assertIn("RÉSUMÉ V2", text)
        self.assertIn("absents de stops.txt", text)          # stop_id GHOST
        self.assertIn("Ligne(s) du métro parisien absente(s)", text)


class RealLine7Test(unittest.TestCase):
    """Mini GTFS bâti avec de VRAIES lignes de stop_times.txt de la ligne 7 (extrait fourni par l'enseignant,
    tests/data/LIGNE_M7.md) : parcours partiel listé en premier, stop_id différents selon le sens, branche de Villejuif."""

    @classmethod
    def setUpClass(cls):
        import re
        txt = (ROOT / "tests" / "data" / "LIGNE_M7.md").read_text(encoding="utf-8")
        pat = re.compile(r"(IDFM:RATP:[^,\s]+),(\d+:\d+:\d+),(\d+:\d+:\d+),(IDFM:\d+),(\d+),(\d),(\d),,,(\d)")
        cls.trips = {}
        for tid, arr, dep, stop, seq, pk, dr, tp in pat.findall(txt):
            cls.trips.setdefault(tid, []).append((tid, arr, dep, stop, int(seq), pk, dr, "", "", tp))
        by_first = {rows[0][3]: tid for tid, rows in cls.trips.items()}
        partial, ivry_out, ivry_in, villejuif = (by_first[k] for k in ("IDFM:22374", "IDFM:22396", "IDFM:463200", "IDFM:22400"))
        names = {}
        for k, r in enumerate(cls.trips[ivry_out]):
            names[r[3]] = f"S{k:02d}"                      # 34 stations, de Mairie d'Ivry à La Courneuve
        for j, r in enumerate(cls.trips[ivry_in]):
            names[r[3]] = f"S{33 - j:02d}"                  # sens inverse : AUTRES stop_id, mêmes stations
        for r in cls.trips[villejuif]:
            names.setdefault(r[3], "V" + r[3][5:])          # branche de Villejuif : stations nouvelles
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        w = gtfs_fixture._write
        w(d / "routes.txt", ["route_id", "route_short_name", "route_type", "route_color"], [["IDFM:C01377", "7", "1", "FA9ABA"]])
        w(d / "trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"], [["IDFM:C01377", "S", t, "x", "0"] for t in cls.trips])
        w(d / "stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"],
          [[sid, nm, 48.80 + 0.001 * i, 2.30 + 0.001 * i, 0, ""] for i, (sid, nm) in enumerate(names.items())])
        order = [partial, ivry_out, ivry_in, villejuif]       # le parcours PARTIEL est lu en premier
        rows = [r for t in order for r in cls.trips[t]]
        w(d / "stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type",
                                 "local_zone_id", "stop_headsign", "timepoint"], rows)
        cls.log = []
        prepare_graph(d, d / "g.txt", log=cls.log.append)
        cls.g = load_graph_v2(d / "g.txt")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_four_real_trips_found(self):
        self.assertEqual(sorted(len(r) for r in self.trips.values()), [4, 33, 34, 34])

    def test_line_7_is_a_tree_with_all_stations(self):
        """34 stations (Ivry -> La Courneuve) + 4 de la branche de Villejuif = 38 sommets, 37 tronçons (arbre)."""
        self.assertEqual((len(self.g), len(self.g.edges)), (38, 37))
        self.assertEqual({v.line for v in self.g.vertices.values()}, {"7"})

    def test_direction_specific_stop_ids_are_merged_by_name(self):
        self.assertEqual(sum(1 for v in self.g.vertices.values() if v.name.startswith("S")), 34)   # pas 68

    def test_fork_at_maison_blanche_and_three_terminus(self):
        deg = {v.id: len(self.g.neighbors(v.id)) for v in self.g.vertices.values()}
        self.assertEqual(sorted(deg.values()).count(3), 1)                     # une seule bifurcation (Maison Blanche)
        ends = {v.name for v in self.g.vertices.values() if v.is_terminus}
        self.assertEqual(len(ends), 3)                                          # Mairie d'Ivry, La Courneuve, Villejuif

    def test_partial_trip_did_not_hide_the_rest(self):
        self.assertTrue(self.g.has_station("S00") and self.g.has_station("S33"))

    def test_weight_of_a_segment_seen_in_several_trips(self):
        a = next(v.id for v in self.g.vertices.values() if v.name == "S30")    # Porte de la Villette
        b = next(v.id for v in self.g.vertices.values() if v.name == "S31")    # Aubervilliers-Pantin
        self.assertEqual(self.g.edge_between(a, b).weight, 120 + 10)

    def test_after_midnight_times_are_read(self):
        """Le trip de Villejuif passe 24:00:00, 24:02:00… (service après minuit) : aucun tronçon aberrant."""
        self.assertTrue(all(0 < e.weight <= 400 for e in self.g.edges))
        self.assertFalse(self.log == [])                        # le diagnostic a bien été produit


class DurationVoteTest(unittest.TestCase):
    def build(self, durations):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        w = gtfs_fixture._write
        w(d / "routes.txt", ["route_id", "route_short_name", "route_type", "route_color"], [["R", "1", "1", "FFCD00"]])
        w(d / "trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"], [["R", "S", f"t{i}", "x", "0"] for i in range(len(durations))])
        w(d / "stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"],
          [["A", "Alpha", 48.80, 2.30, 0, ""], ["B", "Bravo", 48.81, 2.31, 0, ""], ["C", "Charlie", 48.82, 2.32, 0, ""]])
        rows = []
        for i, dur in enumerate(durations):
            rows += [[f"t{i}", "10:00:00", "10:00:00", "A", 0], [f"t{i}", "10:01:00", "10:01:00", "B", 1],
                     [f"t{i}", f"10:0{1 + dur // 60}:00", f"10:0{1 + dur // 60}:00", "C", 2]]
        w(d / "stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], rows)
        prepare_graph(d, d / "g.txt", log=lambda *_: None)
        g = load_graph_v2(d / "g.txt")
        b = next(v.id for v in g.vertices.values() if v.name == "Bravo")
        c = next(v.id for v in g.vertices.values() if v.name == "Charlie")
        return g.edge_between(b, c).weight

    def test_most_frequent_duration_wins(self):
        self.assertEqual(self.build([120, 120, 120, 240]), 120 + 10)

    def test_tie_takes_the_shorter(self):
        self.assertEqual(self.build([240, 120, 240, 120]), 120 + 10)


# ANCIEN CODE, désactivé : tests de l'ancienne API (service.py, qui lit python/data/v1) et de server.py.
# Remplacés par AppTest, plus bas, qui teste le serveur réellement utilisé.
# class ApiTest(unittest.TestCase):
#     @classmethod
#     def setUpClass(cls):
#         cls.net = Networks(ROOT)
#
#     def test_malformed_requests_never_crash(self):
#         post = lambda path, body: handle(self.net, "POST", path, {}, body)[0]  # noqa: E731
#         self.assertEqual(post("/api/mst", {"version": ["v1"]}), 404)
#         self.assertEqual(post("/api/path", {"from": ["Nation"], "to": "Châtelet"}), 400)
#         self.assertEqual(post("/api/path", {"from": "Nation", "to": 5}), 400)
#         self.assertEqual(post("/api/connectivity", {"closed_lines": "4"}), 400)
#         self.assertEqual(post("/api/connectivity", {"closed_stations": [1, 2]}), 400)
#         self.assertEqual(post("/api/connectivity", {"closed_lines": None}), 200)
#         self.assertEqual(post("/api/connectivity", {"start": 3}), 400)
#
#     def test_errors(self):
#         self.assertEqual(handle(self.net, "POST", "/api/path", {}, {"from": "X", "to": "Nation"})[0], 400)
#         self.assertEqual(handle(self.net, "POST", "/api/path", {}, {"from": "Nation", "to": "Nation"})[0], 400)
#         self.assertEqual(handle(self.net, "GET", "/api/nope", {}, {})[0], 404)
#         self.assertEqual(handle(self.net, "GET", "/api/graph", {"version": "zzz"}, {})[0], 404)
#         self.assertEqual(handle(self.net, "POST", "/api/connectivity", {}, {"closed_lines": ["99"]})[0], 400)
#
#     def test_http_server(self):
#         import server
#         httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
#         threading.Thread(target=httpd.serve_forever, daemon=True).start()
#         base = f"http://127.0.0.1:{httpd.server_address[1]}"
#         try:
#             self.assertIn(b"<!doctype html>", urllib.request.urlopen(base + "/").read().lower())
#             self.assertEqual(len(json.load(urllib.request.urlopen(base + "/api/graph?version=v1"))["vertices"]), 376)
#             req = urllib.request.Request(base + "/api/mst", data=b'{"version":"v1"}', headers={"Content-Type": "application/json"})
#             self.assertEqual(json.load(urllib.request.urlopen(req))["edge_count"], 375)
#             with self.assertRaises(urllib.error.HTTPError) as cm:
#                 urllib.request.urlopen(base + "/..%2f..%2fetc/passwd")
#             self.assertIn(cm.exception.code, (403, 404))
#         finally:
#             httpd.shutdown()
#             httpd.server_close()


class ConformityTest(unittest.TestCase):
    """Preuves automatiques du respect des consignes du sujet."""
    # Ancien code : FILES = ... + [ROOT / "server.py", ROOT / "prepare_v2.py"]  (fichiers disparus)
    FILES = sorted((ROOT / "metro_graph").glob("*.py"))  # le moteur : graphe et algorithmes
    OUTSIDE = sorted((REPO / "app").glob("*.py")) + [REPO / "lancer.py"]  # serveur web et lancement
    FORBIDDEN = {"heapq", "bisect", "collections", "itertools", "queue", "statistics", "functools",
                 "networkx", "numpy", "scipy", "pandas", "flask", "django", "fastapi", "requests"}

    def imports(self, path):
        import ast
        mods = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                mods.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods.add(node.module.split(".")[0])
        return mods

    def test_no_forbidden_library(self):
        for f in self.FILES:
            self.assertFalse(self.imports(f) & self.FORBIDDEN, f"{f.name} importe {self.imports(f) & self.FORBIDDEN}")

    def test_only_standard_library(self):
        std = getattr(sys, "stdlib_module_names", None)
        if std is None:
            self.skipTest("Python < 3.10 : liste des modules standard indisponible")
        local = {"metro_graph", "gtfs_fixture"}  # modules du projet lui-même
        for f in self.FILES:
            extra = {m for m in self.imports(f) if m not in std and m not in local}
            self.assertFalse(extra, f"{f.name} dépend de modules non standard : {extra}")

    def test_no_builtin_sort_anywhere(self):
        """Aucun sorted() / .sort() dans le code du projet : tout passe par notre merge_sort."""
        import ast
        for f in self.FILES + self.OUTSIDE:
            for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call):
                    fn = node.func
                    name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
                    self.assertNotIn(name, ("sorted", "sort"), f"{f.name} ligne {node.lineno}")

    def test_syntax_compatible_python_38(self):
        import ast
        for f in self.FILES + sorted((ROOT / "tests").glob("*.py")):
            ast.parse(f.read_text(encoding="utf-8"), feature_version=(3, 8))


class PortabilityTest(unittest.TestCase):
    def test_windows_files_crlf_and_bom(self):
        """Données enregistrées sous Windows (fins de ligne CRLF, BOM UTF-8) : même graphe."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("metro.txt", "pospoints.txt"):
                raw = (DATA / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                (Path(tmp) / name).write_bytes(b"\xef\xbb\xbf" + raw)
            g = load_graph_v1(tmp)
            ref = load_graph_v1(DATA)
            self.assertEqual((len(g), len(g.edges)), (len(ref), len(ref.edges)))
            self.assertEqual([(v.x, v.y) for v in g.vertices.values()], [(v.x, v.y) for v in ref.vertices.values()])

    # ANCIEN CODE, désactivé : tests de server.py et de l'ancien site (python/web), qui n'existent plus.
    # Le type MIME, le site hors ligne et le repli de port sont testés par AppTest et LauncherTest.
#     def test_server_mime_head_and_port_fallback(self):
#         import os
#         from unittest import mock
#         import server
#         with mock.patch.dict(os.environ):
#             os.environ.pop("PORT", None)
#             a = server.bind("127.0.0.1", 18765)
#             b = server.bind("127.0.0.1", a.server_address[1])   # port déjà pris -> le suivant
#             try:
#                 self.assertNotEqual(a.server_address[1], b.server_address[1])
#             finally:
#                 a.server_close(); b.server_close()
#         httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
#         threading.Thread(target=httpd.serve_forever, daemon=True).start()
#         base = f"http://127.0.0.1:{httpd.server_address[1]}"
#         try:
#             for path, mime in (("/js/app.js", "text/javascript"), ("/css/style.css", "text/css"),
#                                ("/assets/metro_v1.png", "image/png"), ("/", "text/html")):
#                 r = urllib.request.urlopen(base + path)
#                 self.assertTrue(r.headers["Content-Type"].startswith(mime), (path, r.headers["Content-Type"]))
#             head = urllib.request.urlopen(urllib.request.Request(base + "/", method="HEAD"))
#             self.assertEqual((head.status, head.read()), (200, b""))
#         finally:
#             httpd.shutdown(); httpd.server_close()
#
#     def test_raw_http_abuse_gets_clean_errors(self):
#         """Octet nul dans l'URL, Content-Length négatif, JSON invalide : réponse 4xx propre, serveur toujours vivant."""
#         import socket
#         import server
#         httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
#         threading.Thread(target=httpd.serve_forever, daemon=True).start()
#         port = httpd.server_address[1]
#
#         def raw(data):
#             with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
#                 s.sendall(data)
#                 return s.recv(300).split(b"\r\n")[0]
#         try:
#             self.assertIn(b" 400 ", raw(b"GET /%00 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"))
#             self.assertIn(b" 400 ", raw(b"POST /api/mst HTTP/1.1\r\nHost: x\r\nContent-Length: -5\r\nConnection: close\r\n\r\n{}"))
#             self.assertIn(b" 400 ", raw(b"POST /api/mst HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\nConnection: close\r\n\r\n{{{"))
#             self.assertIn(b" 200 ", raw(b"GET /api/versions HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"))  # toujours vivant
#         finally:
#             httpd.shutdown(); httpd.server_close()
#
#     def test_lan_ip_is_text_or_none(self):
#         import server
#         ip = server.lan_ip()
#         self.assertTrue(ip is None or ip.count(".") == 3)
#
#     def test_frontend_files_exist_and_no_external_resources(self):
#         web = ROOT / "web"
#         html = (web / "index.html").read_text(encoding="utf-8")
#         for needed in ("css/style.css", "js/app.js"):
#             self.assertTrue((web / needed).exists())
#         self.assertNotIn("http://", html.replace("http://www.w3.org", ""))
#         self.assertNotIn("https://", html)   # aucun CDN : fonctionne hors-ligne
#         for js in (web / "js").glob("*.js"):
#             self.assertNotIn("http", js.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", ""), js.name)


# ---------- Application actuelle : serveur FastAPI (app/main.py) et site construit (app/static) ----------
class AppTest(unittest.TestCase):
    """Démarre le vrai serveur sur un port libre et l'interroge en HTTP, comme le fait le navigateur."""

    @classmethod
    def setUpClass(cls):
        import uvicorn
        from app.main import app
        cls.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="critical"))
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        limit = time.time() + 20
        while not cls.server.started:
            if time.time() > limit or not cls.thread.is_alive():
                raise RuntimeError("Le serveur n'a pas démarré.")
            time.sleep(0.05)
        cls.base = f"http://127.0.0.1:{cls.server.servers[0].sockets[0].getsockname()[1]}"
        cls.g = app.state.graph

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(10)

    def get(self, path, **params):
        url = self.base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        try:
            with urllib.request.urlopen(url) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as err:
            return err.code, json.load(err)

    def transfers_on(self, path):
        return sum(self.g.edge_between(a, b).kind == TRANSFER for a, b in zip(path, path[1:]))

    def test_network_and_stations(self):
        net = self.get("/api/network")[1]
        self.assertEqual((len(net["stations"]), len(net["edges"]), len(net["lines"])), (376, 473, 16))
        self.assertEqual({e["w"] for e in net["edges"] if e["kind"] == "transfer"}, {0})  # version 1
        self.assertEqual(len(self.get("/api/stations")[1]), 296)

    def test_path_is_optimal_for_both_criteria(self):
        """Comparé à Bellman-Ford : critère principal d'abord, l'autre pour départager."""
        keys = {"time": lambda e: e.weight * 1000 + (e.kind == TRANSFER),
                "transfers": lambda e: e.weight + 10**9 * (e.kind == TRANSFER)}
        names, rnd = self.g.station_names(), random.Random(7)
        for _ in range(40):
            a, b = rnd.sample(names, 2)
            for criterion, key in keys.items():
                status, res = self.get("/api/path", **{"from": a, "to": b, "criterion": criterion})
                self.assertEqual(status, 200)
                dist = bellman_ford(self.g, self.g.vertices_of_station(a), key)
                best = min(dist[v] for v in self.g.vertices_of_station(b))
                n = self.transfers_on(res["path"])
                got = res["total_s"] * 1000 + n if criterion == "time" else res["total_s"] + 10**9 * n
                self.assertEqual(got, best, (a, b, criterion))

    def test_reference_trip_through_api(self):
        trip = {"from": "Pont de Neuilly", "to": "Villejuif, Louis Aragon"}
        fast = self.get("/api/path", **trip)[1]
        few = self.get("/api/path", criterion="transfers", **trip)[1]
        self.assertEqual((fast["total_s"], len(fast["transfers"])), (1160, 5))
        self.assertEqual((few["total_s"], len(few["transfers"])), (1214, 1))
        self.assertEqual([s["line"] for s in few["segments"]], ["1", "7"])

    def test_direction_before_a_fork_names_both_termini(self):
        res = self.get("/api/path", **{"from": "Châtelet", "to": "Place Monge"})[1]
        self.assertEqual(res["segments"][-1]["direction"], "Mairie d'Ivry ou Villejuif, Louis Aragon")

    def test_connectivity_levels_are_indexed_by_vertex(self):
        res = self.get("/api/connectivity")[1]
        self.assertEqual((res["connected"], res["components"], res["sizes"]), (True, 1, [376]))
        levels = res["levels"]
        self.assertEqual(levels[res["visited_order"][0]], 0)
        for e in self.g.edges:  # propriété d'un parcours en largeur : voisins à un niveau d'écart au plus
            self.assertLessEqual(abs(levels[e.a] - levels[e.b]), 1)

    def test_mst_prim_and_kruskal(self):
        for algo in ("prim", "kruskal"):
            res = self.get("/api/mst", algo=algo)[1]
            self.assertEqual((res["total_w"], len(res["edges"]), res["steps"][-1]["cumul_w"]), (12856, 375, 12856))

    def test_errors(self):
        self.assertEqual(self.get("/api/path", **{"from": "Zzz", "to": "Nation"})[0], 404)
        self.assertEqual(self.get("/api/path", **{"from": "Nation", "to": "Nation"})[0], 400)
        self.assertEqual(self.get("/api/path", **{"from": "Nation", "to": "Bastille", "criterion": "x"})[0], 422)
        self.assertEqual(self.get("/api/nope")[0], 404)

    def test_site_is_served_without_external_resources(self):
        with urllib.request.urlopen(self.base + "/") as r:
            html = r.read().decode("utf-8")
        self.assertIn("<!doctype html>", html.lower())
        self.assertNotIn('src="http', html)
        self.assertNotIn('href="http', html)  # aucun CDN : fonctionne hors ligne
        script = re.search(r'src="\./(assets/[^"]+\.js)"', html).group(1)
        with urllib.request.urlopen(f"{self.base}/{script}") as r:
            self.assertTrue(r.headers["Content-Type"].startswith("text/javascript"))


class LauncherTest(unittest.TestCase):
    def test_port_fallback(self):
        import socket
        import lancer
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            port = busy.getsockname()[1]
            self.assertNotEqual(lancer.free_port(port), port)


if __name__ == "__main__":
    unittest.main()
