"""Mini réseau GTFS synthétique (format IDFM) pour tester le pipeline V2 sans les vrais fichiers.

Ligne 1 : A - B - C - D          (aller + retour)
Ligne 2 : E - C' - F, avec C' = même station commerciale que C (« Hub ») -> correspondance
Ligne 7 : branche G - H - I  et  H - J      (deux terminus => deux parcours)
Un bus (route_type 3) qui doit être ignoré. Horaires > 24h pour tester le service après minuit.
"""
import csv
from pathlib import Path


def _write(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def build(dst):
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    _write(dst / "routes.txt", ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color"],
           [["R1", "A", "1", "Ligne 1", "1", "FFCD00"], ["R2", "A", "2", "Ligne 2", "1", "0064B0"],
            ["R7", "A", "7", "Ligne 7", "1", "FA9ABA"], ["B1", "A", "74", "Bus 74", "3", "000000"]])
    _write(dst / "trips.txt", ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"],
           [["R1", "S", "t1a", "D", "0"], ["R1", "S", "t1b", "A", "1"], ["R1", "S", "t1c", "D", "0"],
            ["R2", "S", "t2a", "F", "0"], ["R7", "S", "t7a", "I", "0"], ["R7", "S", "t7b", "J", "0"],
            ["B1", "S", "bus", "Z", "0"]])
    stops = [  # id, nom, lat, lon, location_type, parent
        ("PA", "Alpha", 48.85, 2.30, 0, "SA"), ("SA", "Alpha", 48.85, 2.30, 1, ""),
        ("PB", "Bravo", 48.86, 2.32, 0, "SB"), ("SB", "Bravo", 48.86, 2.32, 1, ""),
        ("PC1", "Hub", 48.87, 2.34, 0, "SC"), ("PC2", "Hub", 48.8702, 2.3402, 0, "SC"), ("SC", "Hub", 48.87, 2.34, 1, ""),
        ("PD", "Delta", 48.88, 2.36, 0, "SD"), ("SD", "Delta", 48.88, 2.36, 1, ""),
        ("PE", "Echo", 48.87, 2.30, 0, "SE"), ("SE", "Echo", 48.87, 2.30, 1, ""),
        ("PF", "Foxtrot", 48.89, 2.38, 0, "SF"), ("SF", "Foxtrot", 48.89, 2.38, 1, ""),
        ("PG", "Golf", 48.80, 2.30, 0, "SG"), ("SG", "Golf", 48.80, 2.30, 1, ""),
        ("PH", "Hotel", 48.81, 2.32, 0, "SH"), ("SH", "Hotel", 48.81, 2.32, 1, ""),
        ("PI", "India", 48.82, 2.34, 0, "SI"), ("SI", "India", 48.82, 2.34, 1, ""),
        ("PJ", "Juliet", 48.80, 2.34, 0, "SJ"), ("SJ", "Juliet", 48.80, 2.34, 1, ""),
        ("PZ", "BusStop", 48.9, 2.4, 0, ""),
    ]
    _write(dst / "stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"],
           [[s[0], s[1], s[2], s[3], s[4], s[5]] for s in stops])

    def trip(tid, items):  # items: (stop, "HH:MM:SS")
        return [[tid, t, t, s, i, 0, 0] for i, (s, t) in enumerate(items)]

    rows = []
    rows += trip("t1a", [("PA", "05:00:00"), ("PB", "05:02:00"), ("PC1", "05:05:00"), ("PD", "05:06:00")])
    rows += trip("t1b", [("PD", "05:10:00"), ("PC1", "05:11:00"), ("PB", "05:14:00"), ("PA", "05:16:00")])
    rows += trip("t1c", [("PA", "24:50:00"), ("PB", "24:52:00"), ("PC1", "24:55:00"), ("PD", "25:00:00")])
    rows += trip("t2a", [("PE", "06:00:00"), ("PC2", "06:03:00"), ("PF", "06:08:00")])
    rows += trip("t7a", [("PG", "07:00:00"), ("PH", "07:02:00"), ("PI", "07:04:00")])
    rows += trip("t7b", [("PG", "07:10:00"), ("PH", "07:12:00"), ("PJ", "07:15:00")])
    rows += trip("bus", [("PZ", "08:00:00"), ("PA", "08:05:00")])
    rows.reverse()  # désordre volontaire : le tri par stop_sequence doit le corriger
    _write(dst / "stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type"], rows)
    _write(dst / "transfers.txt", ["from_stop_id", "to_stop_id", "transfer_type", "min_transfer_time"],
           [["PC1", "PC2", "2", "95"], ["PC2", "PC1", "2", "95"], ["PA", "PA", "2", "0"]])
    return dst


if __name__ == "__main__":  # python tests/gtfs_fixture.py <dossier>  : écrit le mini GTFS de démonstration
    import sys
    print("Mini GTFS écrit dans", build(sys.argv[1] if len(sys.argv) > 1 else "demo_gtfs"))
