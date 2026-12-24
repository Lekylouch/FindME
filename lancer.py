"""Lance FindME en une seule commande :  py lancer.py  (Windows)  ou  python3 lancer.py  (Linux, macOS).

Au premier lancement : crée un environnement isolé (.venv) et y installe requirements.txt.
Ensuite : démarre le serveur Python, qui calcule les algorithmes et affiche aussi le site.
Il suffit d'avoir Python 3.10 ou plus. Node.js n'est pas nécessaire : le site est déjà construit (app/static).
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def install():
    """Installe les bibliothèques une seule fois (et à nouveau si requirements.txt change)."""
    wanted = (ROOT / "requirements.txt").read_bytes()
    marker = VENV / "requirements.installed"
    if PYTHON.exists() and marker.exists() and marker.read_bytes() == wanted:
        return
    print("Première installation (une à deux minutes, connexion Internet nécessaire)...", flush=True)
    if not PYTHON.exists():
        subprocess.check_call([sys.executable, "-m", "venv", "--clear", str(VENV)])
    subprocess.check_call([str(PYTHON), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                           "-r", str(ROOT / "requirements.txt")])
    marker.write_bytes(wanted)


def free_port(first=8000):
    for port in range(first, first + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                pass
    sys.exit("Aucun port libre entre 8000 et 8019.")


def open_browser(port):
    """Attend que le serveur réponde, puis ouvre la page."""
    for _ in range(100):
        time.sleep(0.2)
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                webbrowser.open(f"http://localhost:{port}")
                return


def main():
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 ou plus est nécessaire : https://www.python.org/downloads/")
    if not (ROOT / "app" / "static" / "index.html").exists():
        sys.exit("Le site n'est pas construit (app/static). Voir le README, partie « Reconstruire le site ».")
    try:
        install()
    except subprocess.CalledProcessError:
        sys.exit("L'installation a échoué. Vérifiez la connexion Internet, puis relancez.")
    port = free_port()
    print(f"FindME : http://localhost:{port}   (Ctrl+C pour arrêter)", flush=True)
    if "--sans-navigateur" not in sys.argv:
        threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    try:
        subprocess.run([str(PYTHON), "-m", "uvicorn", "app.main:app", "--port", str(port)], cwd=ROOT)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
