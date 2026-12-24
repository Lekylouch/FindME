# AVERTISSEMENT : code de la VERSION 2 (données GTFS).
# Notre projet est la VERSION 1 : ce travail n'est ni demandé ni noté. Inutile d'y passer du temps.
# Il n'est pas utilisé par l'application (app/main.py ne l'importe pas).
"""Version 2 : prétraitement des fichiers GTFS d'Île-de-France Mobilités (IDFM).

Entrée  : dossier GTFS (routes.txt, trips.txt, stops.txt, stop_times.txt, transfers.txt).
Sortie  : un petit fichier texte `graph_v2.txt` (quelques centaines de Ko) que le serveur charge
          instantanément. Le correcteur n'a donc PAS besoin des 675 Mo de stop_times.txt.

Méthode (cf. README du sujet) :
  * on ne garde que les lignes de métro (route_type == 1) ;
  * un sommet = (nom de l'arrêt, ligne). Le nom est celui de l'arrêt lui-même et NON celui de son
    `parent_station` : dans les données IDFM le parent est un « pôle d'échange » qui peut regrouper
    plusieurs stations de noms différents (ex. Châtelet et Les Halles), ce qui fusionnerait à tort deux
    stations consécutives d'une même ligne (option --noms parent pour l'essayer quand même) ;
  * toutes les courses de métro sont lues, y compris les parcours partiels (ex. Porte de la Villette ->
    La Courneuve) ; les branches (ligne 7 : Villejuif / Mairie d'Ivry) sont des courses distinctes ;
    une même station a un stop_id différent selon le sens : on fusionne donc par (nom, ligne) ;
  * poids d'une arête = arrivée(station suivante) - départ(station courante) + 10 s d'arrêt ;
  * correspondances : arêtes entre les sommets de même nom, durée tirée de transfers.txt
    (sinon 180 s par défaut).
"""
from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

from .lines import LINE_COLORS, LINE_ORDER, line_rank
from .models import TRANSFER
from .structures import merge_sort

DWELL_SECONDS = 10         # temps d'arrêt compté à chaque station (suggestion du sujet)
DEFAULT_TRANSFER = 180     # correspondance sans entrée dans transfers.txt
# Toutes les courses de métro sont lues (≈ 150 000 lignes de stop_times.txt : négligeable) car certaines sont des
# PARCOURS PARTIELS (ex. Porte de la Villette -> La Courneuve, 4 arrêts) : n'en lire que quelques-unes ferait
# perdre des stations. La durée d'un tronçon retenue est la plus fréquente parmi toutes les courses.
LINE_ALIASES = {"3B": "3bis", "7B": "7bis"}


def parse_time(text: str) -> int:
    """'25:06:00' -> secondes (les heures peuvent dépasser 24 : service après minuit)."""
    h, m, s = text.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


class GtfsSource:
    """Un jeu de fichiers GTFS : dossier (même avec sous-dossiers) ou archive .zip, lus en flux."""

    def __init__(self, path):
        self.path = Path(path)
        self.zip = None
        if self.path.is_file() and zipfile.is_zipfile(self.path):
            self.zip = zipfile.ZipFile(self.path)
            self.names = {Path(n).name.lower(): n for n in self.zip.namelist() if not n.endswith("/")}
        elif self.path.is_dir():
            self.names = {f.name.lower(): f for f in self.path.rglob("*.txt") if f.is_file()}
        else:
            raise FileNotFoundError(f"Introuvable : {self.path}")

    def has(self, *names):
        return next((n for n in names if n in self.names), None)

    def require(self, *names):
        found = self.has(*names)
        if not found:
            raise FileNotFoundError(f"Fichier GTFS manquant : {' ou '.join(names)} (présents : {', '.join(merge_sort(list(self.names))[:12])})")
        return found

    def open_text(self, name):
        ref = self.names[name]
        if self.zip:
            return io.TextIOWrapper(self.zip.open(ref), encoding="utf-8-sig", newline="")
        return open(ref, encoding="utf-8-sig", newline="")

    def rows(self, name):
        with self.open_text(name) as fh:
            yield from csv.DictReader(fh)


def find_gtfs(root):
    """Cherche sous `root` une archive .zip GTFS ou un dossier contenant routes.txt."""
    root = Path(root)
    for z in merge_sort(list(root.rglob("*.zip")), key=str):
        try:
            if zipfile.is_zipfile(z) and any(Path(n).name == "routes.txt" for n in zipfile.ZipFile(z).namelist()):
                return z
        except OSError:
            pass
    for r in merge_sort(list(root.rglob("routes.txt")), key=str):
        return r.parent
    return None


def prepare_graph(gtfs, out_file, log=print, demo=False, noms="arret"):
    """`gtfs` : dossier GTFS ou archive .zip. `noms` : "arret" (défaut, nom de l'arrêt) ou "parent" (nom du pôle d'échange)."""
    src, out_file = GtfsSource(gtfs), Path(out_file)
    f_routes, f_trips = src.require("routes.txt"), src.require("trips.txt")
    f_stops, f_times = src.require("stops.txt", "stop.txt"), src.require("stop_times.txt")
    log("Fichiers GTFS trouvés : " + ", ".join(f"{n}" for n in (f_routes, f_trips, f_stops, f_times, src.has("transfers.txt")) if n))
    info = {"collapsed": {}, "unknown_stops": set(), "blank_rows": 0}

    # 1. lignes de métro -------------------------------------------------------------
    routes = {}
    for r in src.rows(f_routes):
        if r["route_type"].strip() == "1":
            short = r["route_short_name"].strip()
            line = LINE_ALIASES.get(short, short)
            color = (r.get("route_color") or "").strip().lstrip("#")
            if len(color) != 6 or color.upper() == "000000":      # couleur absente : couleur officielle de la ligne
                color = LINE_COLORS.get(line, "888888").lstrip("#")
            routes[r["route_id"]] = (line, color)
    if not routes:
        raise ValueError("Aucune ligne de métro (route_type = 1) dans routes.txt")
    log(f"{len(routes)} lignes de métro")

    # 2. courses de ces lignes ---------------------------------------------------------
    trips = {}
    for t in src.rows(f_trips):
        if t["route_id"] in routes:
            trips[t["trip_id"]] = (t["route_id"], t.get("direction_id", ""), t.get("trip_headsign", ""))
    log(f"{len(trips)} courses de métro")

    # 3. arrêts ---------------------------------------------------------------------
    stops = {s["stop_id"]: s for s in src.rows(f_stops)}

    # 4. stop_times.txt en flux (fichier énorme : on ne garde que les courses retenues)
    accepted, rows = set(), {}
    with src.open_text(f_times) as fh:
        header = fh.readline().strip().split(",")
        i_trip, i_arr, i_dep, i_stop, i_seq = (header.index(c) for c in
                                               ("trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"))
        fast = i_trip == 0                       # trip_id en 1re colonne : on évite de tout découper
        for n, line in enumerate(fh, 1):
            tid = line.partition(",")[0] if fast else line.split(",")[i_trip]
            if tid not in trips:
                continue
            if tid not in accepted:
                accepted.add(tid)
                rows[tid] = []
            p = line.rstrip("\r\n").split(",")
            arr, dep = p[i_arr].strip(), p[i_dep].strip()
            if not arr and not dep:              # horaire absent : arrêt inutilisable pour une durée
                info["blank_rows"] += 1
                continue
            rows[tid].append((int(p[i_seq]), p[i_stop], parse_time(arr or dep), parse_time(dep or arr)))
            if n % 2_000_000 == 0:
                log(f"  … {n // 1_000_000} M lignes lues")
    log(f"{len(accepted)} courses de métro lues")

    # 5. sommets et arêtes de ligne --------------------------------------------------------
    stop_vertex = {}            # stop_id -> (nom, ligne)
    coords = {}                 # (nom, ligne) -> [lat, lon, n]
    stop_ids_of = {}            # (nom, ligne) -> set(stop_id)

    def vkey(stop_id, line):
        s = stops.get(stop_id)
        if s is None:
            info["unknown_stops"].add(stop_id)
            return None
        parent = stops.get(s.get("parent_station", "") or "")
        name = (s.get("stop_name") or "").strip()
        if noms == "parent" and parent and (parent.get("stop_name") or "").strip():
            name = parent["stop_name"].strip()          # option : nom du pôle d'échange
        if not name:                                  # arrêt sans nom : on emprunte celui de son parent
            name = ((parent or {}).get("stop_name") or stop_id).strip()
        key = (name, line)
        c = coords.setdefault(key, [0.0, 0.0, 0])
        try:
            c[0] += float(s["stop_lat"]); c[1] += float(s["stop_lon"]); c[2] += 1
        except (KeyError, ValueError):
            pass
        stop_ids_of.setdefault(key, set()).add(stop_id)
        stop_vertex.setdefault(stop_id, set()).add(key)
        return key

    votes = {}                  # (clé_a, clé_b) triées -> {durée : nombre de courses}
    for tid in merge_sort(list(accepted)):
        line = routes[trips[tid][0]][0]
        seq = merge_sort(rows[tid], key=lambda r: r[0])
        keys = [(vkey(r[1], line), r) for r in seq]
        for (ka, ra), (kb, rb) in zip(keys, keys[1:]):
            if ka is None or kb is None:
                continue
            if ka == kb:                      # deux arrêts consécutifs de même nom sur la même ligne
                info["collapsed"][line] = info["collapsed"].get(line, 0) + 1
                continue
            pair = (ka, kb) if ka < kb else (kb, ka)
            w = max(0, rb[2] - ra[3]) + DWELL_SECONDS
            votes.setdefault(pair, {})[w] = votes.setdefault(pair, {}).get(w, 0) + 1

    ride = {}                   # durée retenue = la plus fréquente (à égalité : la plus courte)
    for pair, counts in votes.items():
        best_w, best_n = None, 0
        for w, n in counts.items():
            if n > best_n or (n == best_n and w < best_w):
                best_w, best_n = w, n
        ride[pair] = best_w
    vertices = merge_sort(list(coords), key=lambda k: (line_rank(k[1]), k[1], k[0]))
    vid = {k: i for i, k in enumerate(vertices)}

    # 6. correspondances -------------------------------------------------------------------
    pair_time = {}
    f_transfers = src.has("transfers.txt")
    if f_transfers:
        for t in src.rows(f_transfers):
            ta, tb = stop_vertex.get(t["from_stop_id"]), stop_vertex.get(t["to_stop_id"])
            if not ta or not tb or not t.get("min_transfer_time", "").strip():
                continue
            secs = int(float(t["min_transfer_time"]))
            for a in ta:
                for b in tb:
                    if a != b and a[0] == b[0]:
                        pair = (a, b) if a < b else (b, a)
                        pair_time[pair] = min(secs, pair_time.get(pair, secs))
    by_name = {}
    for k in vertices:
        by_name.setdefault(k[0], []).append(k)
    transfers = {}
    for ks in by_name.values():
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                pair = (a, b) if a < b else (b, a)
                transfers[pair] = pair_time.get(pair, DEFAULT_TRANSFER)

    # 7. écriture ------------------------------------------------------------------------
    colors = {}
    for line, color in routes.values():
        colors.setdefault(line, color)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8", newline="\n") as f:
        f.write("# DEMO – mini réseau fictif (prepare_v2.py --demo)\n" if demo else "# Graphe V2 (IDFM GTFS) – généré par prepare_v2.py\n")
        for line in merge_sort(list(colors), key=lambda l: (line_rank(l), l)):
            f.write(f"L\t{line}\t{colors[line]}\n")
        for k in vertices:
            lat, lon, n = coords[k]
            f.write(f"V\t{vid[k]}\t{k[0]}\t{k[1]}\t{lat / max(n, 1):.6f}\t{lon / max(n, 1):.6f}\n")
        for (a, b), w in ride.items():
            f.write(f"E\t{vid[a]}\t{vid[b]}\t{w}\tride\n")
        for (a, b), w in transfers.items():
            f.write(f"E\t{vid[a]}\t{vid[b]}\t{w}\ttransfer\n")
    log(f"{len(vertices)} sommets, {len(ride)} arêtes de ligne, {len(transfers)} correspondances -> {out_file}")
    diagnose(out_file, info, log)
    return out_file


def diagnose(out_file, info, log=print):
    """Contrôle le graphe généré et imprime un résumé : à lire, et à reporter dans le rapport."""
    from .connectivity import check_connectivity
    from .loader_v2 import load_graph_v2
    from .mst import kruskal

    g = load_graph_v2(out_file)
    ride = [e for e in g.edges if e.kind != TRANSFER]
    deg = {v: 0 for v in g.vertices}
    for e in ride:
        deg[e.a] += 1
        deg[e.b] += 1
    rep = check_connectivity(g)
    ks = kruskal(g)
    warn = []
    log("")
    log("=" * 64)
    log("RÉSUMÉ V2 (à reporter dans le rapport)")
    log("=" * 64)
    log(f"Sommets : {len(g)}   Arêtes : {len(g.edges)} (tronçons {len(ride)}, correspondances {len(g.edges) - len(ride)})")
    log(f"Stations distinctes : {len(g.station_names())}   Lignes : {len(g.lines())} ({', '.join(g.lines())})")
    if ride:
        w = [e.weight for e in ride]
        log(f"Durée d'un tronçon : min {min(w)} s, moyenne {sum(w) / len(w):.0f} s, max {max(w)} s")
        long_ = [e for e in ride if e.weight > 900]
        if long_:
            warn.append(f"{len(long_)} tronçon(s) de plus de 15 min (anormal pour un métro) : vérifier les données.")
    log(f"Connexité : {'CONNEXE' if rep['connected'] else 'NON connexe, ' + str(len(rep['components'])) + ' composantes'}"
        f"   ACPM : {ks['total']} s ({len(ks['edges'])} arêtes)")
    log("")
    log("Ligne   sommets  tronçons  terminus (extrémités du graphe)")
    for line in g.lines():
        vs = [v for v in g.vertices.values() if v.line == line]
        ends = [v.name for v in vs if deg[v.id] == 1]
        nr = sum(1 for e in ride if g.vertex(e.a).line == line)
        log(f"{line:>5}   {len(vs):>6}   {nr:>7}  {' / '.join(ends[:4])}{' …' if len(ends) > 4 else ''}")
    most = sorted_by_lines(g)
    log("")
    log("Stations les plus desservies : " + ", ".join(f"{n} ({k} lignes)" for n, k in most[:5]))
    unknown_lines = [l for l in g.lines() if l not in LINE_ORDER]
    if unknown_lines:
        warn.append(f"Ligne(s) inattendue(s) classées « métro » : {', '.join(unknown_lines)} (navette automatique ?). Elles peuvent former une composante séparée.")
    expected = [l for l in LINE_ORDER if l not in g.lines()]
    if expected:
        warn.append(f"Ligne(s) du métro parisien absente(s) : {', '.join(expected)}.")
    if info["collapsed"]:
        detail = ", ".join(f"ligne {l} : {n}" for l, n in info["collapsed"].items())
        warn.append(f"Arrêts consécutifs de même nom sur une même ligne, fusionnés ({detail}) : deux stations distinctes portent-elles le même nom ?")
    if info["unknown_stops"]:
        warn.append(f"{len(info['unknown_stops'])} stop_id de stop_times.txt absents de stops.txt (ignorés).")
    if info["blank_rows"]:
        warn.append(f"{info['blank_rows']} ligne(s) de stop_times.txt sans horaire (ignorées).")
    if not rep["connected"]:
        for comp in rep["components"][1:6]:
            warn.append(f"Composante isolée de {comp['size']} sommet(s) : {', '.join(comp['stations'][:5])}")
    log("")
    if warn:
        log("AVERTISSEMENTS (à me transmettre avec ce résumé s'il y en a) :")
        for m in warn:
            log(" - " + m)
    else:
        log("Aucun avertissement : le graphe est cohérent.")
    log("=" * 64)
    return {"vertices": len(g), "edges": len(g.edges), "connected": rep["connected"], "warnings": warn}


def sorted_by_lines(g):
    """[(station, nombre de lignes)] décroissant."""
    pairs = [(n, len(g.lines_of_station(n))) for n in g.station_names()]
    return merge_sort(pairs, key=lambda p: -p[1])
