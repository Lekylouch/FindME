# FindME

Projet académique **« Métro, Efrei, Dodo »** consacré à la conception d'un moteur de calcul d'itinéraires et d'analyse du réseau de métro parisien. FindME réunit trois parties : un **moteur Python**, une **API FastAPI** et une **interface Web React/TypeScript**.


## 1. Présentation

### Objectifs et fonctionnalités

FindME vise à représenter le métro sous forme de graphe et à exploiter des algorithmes pour :

- **Rechercher un itinéraire** entre deux stations, avec la durée et les correspondances.
- **Étudier la connexité** du réseau et visualiser un parcours en largeur (BFS).
- **Construire un arbre couvrant de poids minimal (ACPM)** et visualiser ses étapes.

L'interface présente les résultats, tandis que les calculs sur le graphe sont effectués en Python côté serveur.

### Technologies principales

- **Moteur** : Python.
- **Backend HTTP** : FastAPI.
- **Frontend** : React, TypeScript, Vite, SVG et CSS.

## 2. Récupérer le projet

Cloner le dépôt, puis entrer dans son répertoire :

```bash
git clone https://github.com/Lekylouch/FindME.git
cd FindME
```

Les commandes suivantes sont à exécuter depuis la racine `FindME/`

## 3. Lancer l'application (un seul script)

Il suffit d'avoir **Python 3.10 ou supérieur**. Node.js n'est pas nécessaire : le site est déjà construit dans `app/static/`.

Sous Windows, double-cliquer sur `lancer.bat`, ou :

```powershell
py lancer.py
```

Sous Linux / macOS :

```bash
python3 lancer.py
```

Au premier lancement, le script crée l'environnement `.venv` et installe `requirements.txt` (connexion Internet nécessaire). Il ouvre ensuite le navigateur sur <http://localhost:8000> (ou le port libre suivant). `Ctrl + C` arrête le serveur.

## 4. Développer le projet

Prérequis en plus : Git, et Node.js **22.20 ou supérieur** avec npm. Lancer `lancer.py` une première fois pour créer `.venv`, puis ouvrir deux terminaux.

**Terminal 1 : API FastAPI**, à la racine du dépôt (Linux / macOS : `./.venv/bin/python`).

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

**Terminal 2 : interface Web**

```bash
cd web
npm ci
npm run dev
```

L'interface est alors sur <http://localhost:5173> et la documentation de l'API sur <http://localhost:8000/docs>.

### Lancer les tests

À la racine du dépôt (Linux / macOS : `./.venv/bin/python`) :

```powershell
.\.venv\Scripts\python.exe -m pytest
```

### Reconstruire le site

Après **toute modification dans `web/`**, reconstruire le site servi par `lancer.py`, puis commiter `app/static/` :

```bash
cd web
npm run build:local
```

Le site publié sur GitHub Pages ne peut pas exécuter Python : sans serveur, il ne fonctionne pas.

## 5. Organisation du travail et Pull Requests

### Principes

- `main` est la branche commune et doit rester stable.
- Ne pas travailler directement sur `main`.
- Créer une branche par fonctionnalité ou correction, à partir de la dernière version de `main`.
- Faire relire et approuver chaque pull request (PR) par un autre membre avant la fusion.

### Créer une branche

```bash
git switch main
git pull --ff-only
git switch -c feature/nom-de-la-fonctionnalite
```

Exemples :

- `feature/recherche-itineraire`
- `feature/verification-connexite`
- `feature/python-graph-algo`

### Vérifier, commiter et pousser

```bash
git status
git add chemin/du/fichier
git status
git diff --cached
git commit -m "Décrit brièvement la modification"
git push -u origin feature/nom-de-la-fonctionnalite
```

Adapter le nom de branche et les fichiers ajoutés à sa tâche.

### Ouvrir et fusionner une PR

1. Ouvrir une pull request depuis sa branche vers `main` sur GitHub.
2. Demander la relecture d'un autre membre.
3. Corriger les remarques de la relecture.
4. Fusionner la PR après approbation.

Après la fusion, supprimez la branche locale terminée avec `git branch -d`.

## 6. Structure du code

```text
FindME/
├── lancer.py, lancer.bat           # lancement en un seul script
├── requirements.txt                # bibliothèques Python
├── RAPPORT.md                      # rapport du projet
├── docs/captures/                  # captures d'écran du rapport
├── .github/workflows/deploy.yml    # publication GitHub Pages, désactivée (lancement manuel seulement)
├── app/
│   ├── main.py                     # application FastAPI et routes HTTP
│   ├── adapters.py                 # adaptation des résultats en JSON
│   └── static/                     # site déjà construit, servi par le serveur
├── python/
│   ├── metro_graph/                # graphe, chargement des données, algorithmes
│   └── tests/                      # tests automatiques
├── ressources/
│   ├── Examples/
│   ├── Version1/                   # metro.txt, pospoints.txt, image du plan
│   └── Version2_Version3/          # non utilisé
└── web/                            # code source du site (React / TypeScript / Vite)
```

### Répartition des responsabilités

1. **Moteur Python** (`python/metro_graph/`) : charge les données, modélise le réseau et exécute les algorithmes.
2. **API** (`app/`) : reçoit les requêtes HTTP, appelle le moteur et transforme les résultats en JSON.
3. **Web** (`web/`) : recueille les choix de l'utilisateur et affiche les résultats renvoyés par l'API.

## 7. Moteur Python

Le moteur algorithmique est regroupé dans `python/metro_graph/`. Dans le graphe, un sommet représente un couple **(station, ligne)** : une station desservie par plusieurs lignes peut donc correspondre à plusieurs sommets, reliés par des correspondances.

### Modules

| Sujet | Principe | Fichier |
|---|---|---|
| Graphe valué | Liste d'adjacence et liste d'arêtes | `python/metro_graph/graph.py` |
| Connexité | Parcours en largeur (BFS) | `python/metro_graph/connectivity.py` |
| ACPM | Kruskal (Union-Find) et Prim, étapes et poids total | `python/metro_graph/mst.py` |
| Plus court chemin | Dijkstra, plusieurs sources/cibles, correspondances | `python/metro_graph/shortest_path.py` |
| Chargement V1 | Lecture, nettoyage et parsing des fichiers V1 | `python/metro_graph/loader_v1.py` |
| Itinéraire | Découpage du chemin en lignes, directions et correspondances | `python/metro_graph/itinerary.py` |
| Structures | Tas binaire, file, Union-Find et tri fusion écrits à la main | `python/metro_graph/structures.py` |

Les fichiers `gtfs.py`, `loader_v2.py` et `service.py` concernent la version 2 ou une ancienne API. L'application ne les utilise pas.

### Données

Le projet est la **version 1** : il lit `ressources/Version1/metro.txt` et `ressources/Version1/pospoints.txt`. Les temps de correspondance sont comptés à 0 s, comme le demande le sujet (réglage `NEGLECT_TRANSFERS` dans `app/main.py`).


## 8. Web (frontend)

L'interface, appelée **« FindME »**, se trouve dans `web/`. Elle affiche le plan du métro et permet de sélectionner trois modes :

- **Itinéraire** : affiche un trajet, sa durée et les correspondances.
- **Connexité** : anime le parcours du réseau.
- **ACPM** : montre la construction de l'arbre, arête par arête, avec des commandes de lecture.

Le frontend **ne calcule pas les algorithmes du graphe** : il affiche les résultats du moteur transmis par l'API. Il faut donc que le serveur Python soit lancé.

### Technologies

- **React** : interface découpée en composants réutilisables.
- **TypeScript** : typage des données de l'interface.
- **Vite** : serveur de développement et construction de la version distribuable.
- **SVG** : dessin vectoriel des lignes et parcours.
- **CSS** : mise en forme et styles.

### Organisation de `web/src/`

```text
web/src/
├── main.tsx       # point d'entrée
├── App.tsx        # assemblage de l'interface, chargement des données
├── api/           # client HTTP (mocks/ : anciennes données de démonstration, désactivées)
├── store/         # état partagé et choix de l'utilisateur
├── hooks/         # chargement, zoom, animations
├── components/    # composants visuels
├── styles/        # couleurs et mise en page
└── utils/         # fonctions utilitaires
```

### Composants principaux

| Composant | Rôle |
|---|---|
| `Brand` | Logo et titre |
| `CommandBar` | Choix des stations et du critère |
| `StationSelect` | Recherche et sélection d'une station |
| `ModeRail` | Sélection du mode |
| `MetroMap` | Plan interactif, zoom et déplacement |
| `EdgesLayer` | Tronçons du réseau |
| `RouteLayer` | Tracé de l'itinéraire |
| `MstLayer` | Arêtes de l'ACPM |
| `RouteTicket` | Détails du trajet |
| `ConnectivityPanel` | Contrôle et résultats de connexité |
| `MstPlayer` | Lecture et navigation dans les étapes de l'ACPM |
| `LineBadge` | Pastille identifiant une ligne |

### Circulation des données et choix d'interface

1. L'utilisateur choisit un mode ou une station.
2. Le choix est enregistré dans le `store`.
3. `App` passe par `api/client.ts` pour demander le résultat.
4. La carte et le panneau de résultats sont actualisés.

Le fichier `api/client.ts` centralise les échanges avec l'API. Les données de démonstration y sont gardées en commentaire, pour trace. Une station géographique n'est dessinée qu'une fois même si elle correspond à plusieurs sommets dans le graphe. Le fond de carte provient de `ressources/Version1/metrof_r.png`, sur lequel les éléments du réseau sont superposés. L'interface prévoit aussi l'utilisation au clavier et la réduction des animations décoratives lorsque l'utilisateur le demande via son système (l'onde de connexité, qui montre le parcours, se joue toujours).

## 9. API (backend FastAPI)

L'API HTTP se trouve dans `app/` :

- `app/main.py` initialise FastAPI, charge le graphe V1 au démarrage et déclare les routes.
- `app/adapters.py` convertit les données du moteur en réponses JSON adaptées au frontend.
- Les traitements algorithmiques restent dans `python/metro_graph/`.


## 10. Références et ressources

Les supports du sujet et les jeux de données sont regroupés dans `ressources/` :

- `ressources/Examples/` : exemples fournis avec le sujet.
- `ressources/Version1/` : données textuelles V1, positions et plan de référence.
- `ressources/Version2_Version3/` : ressources des versions suivantes, non utilisées.

Liens utiles :

- [Dépôt GitHub FindME](https://github.com/Lekylouch/FindME)
- [Node.js](https://nodejs.org/)
- [Documentation interactive de l'API locale](http://localhost:8000/docs) (serveur lancé sur le port 8000 ; `lancer.py` indique le port choisi s'il est différent)

---
