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

## 3. Préparer l'environnement

### Prérequis
- Git.
- Python **3.10 ou supérieur**.
- Node.js **22.20 ou supérieur**, avec npm, pour le frontend.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Dépendances du frontend

Depuis la racine du dépôt :

```bash
cd web
npm ci
cd ..
```

### Configuration locale du frontend

Si le fichier `web/.env` n'existe pas, créer une copie de son modèle **depuis la racine du dépôt** :

Sous Windows (PowerShell) :

```powershell
Copy-Item web\.env.example web\.env
```

Sous Linux / macOS :

```bash
cp web/.env.example web/.env
```

Pour appeler l'API FastAPI locale plutôt que les données de démonstration, renseigner dans `web/.env` :

```dotenv
VITE_MOCK=0
```

## 4. Lancement et déploiement des applications

### Exécution en local

Deux terminaux sont nécessaires : un pour l'API, l'autre pour l'interface.

**Terminal 1 : API FastAPI**, à la racine du dépôt.

Windows :

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Linux / macOS :

```bash
./.venv/bin/python -m uvicorn app.main:app --reload
```

**Terminal 2 : interface Web**, depuis la racine du dépôt :

```bash
cd web
npm run dev
```

Adresses locales :

- Interface Web : <http://localhost:5173>
- API : <http://localhost:8000>
- Documentation interactive FastAPI : <http://localhost:8000/docs>

Le proxy Vite transmet les requêtes `/api` à l'API locale. Arrêter chaque serveur avec `Ctrl + C`.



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
├── .github/workflows/deploy.yml    # workflow de déploiement du frontend
├── app/
│   ├── main.py                     # application FastAPI et routes HTTP
│   └── adapters.py                 # adaptation des résultats en JSON
├── python/
│   ├── metro_graph/                # graphe, traitements, algorithmes, services
├── ressources/
│   ├── Examples/
│   ├── Version1/                   # metro.txt, pospoints.txt, image du plan
│   └── Version2_Version3/
└── web/                            # application React / TypeScript / Vite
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
| Connexité | BFS et simulation de fermeture de stations/lignes | `python/metro_graph/connectivity.py` |
| ACPM | Kruskal, Union-Find, étapes et poids total | `python/metro_graph/mst.py` |
| Plus court chemin | Dijkstra, plusieurs sources/cibles, correspondances | `python/metro_graph/shortest_path.py` |
| Chargement V1 | Lecture, nettoyage et parsing des fichiers V1 | `python/metro_graph/loader_v1.py` |
| Pipeline V2 | Prétraitement GTFS Île-de-France Mobilités et chargement du graphe | `python/metro_graph/gtfs.py`, `python/metro_graph/loader_v2.py` |
| Service | Préparation des graphes et requêtes métier | `python/metro_graph/service.py` |

### Données

- **V1** : `ressources/Version1/metro.txt` et `ressources/Version1/pospoints.txt` sont conservés à leur emplacement d'origine pour éviter les doublons.
- **V2 / V3** : les ressources fournies sont dans `ressources/Version2_Version3/`. Le pipeline V2 s'appuie sur les données GTFS.


## 8. Web (frontend)

L'interface, appelée **« FindME »**, se trouve dans `web/`. Elle affiche le plan du métro et permet de sélectionner trois modes :

- **Itinéraire** : affiche un trajet, sa durée et les correspondances.
- **Connexité** : anime le parcours du réseau.
- **ACPM** : montre la construction de l'arbre, arête par arête, avec des commandes de lecture.

Le frontend **ne calcule pas les algorithmes du graphe** : il affiche les résultats du moteur transmis par l'API ou, en mode démonstration, des données simulées.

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
├── api/           # client HTTP et données de démonstration (mocks/)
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

Le fichier `api/client.ts` centralise les échanges avec l'API et le basculement entre données simulées et backend (`VITE_MOCK=0`). Une station géographique n'est dessinée qu'une fois même si elle correspond à plusieurs sommets dans le graphe. Le fond de carte provient de `ressources/Version1/metrof_r.png`, sur lequel les éléments du réseau sont superposés. L'interface prévoit aussi l'utilisation au clavier et la réduction des animations lorsque l'utilisateur le demande via son système.

## 9. API (backend FastAPI)

L'API HTTP se trouve dans `app/` :

- `app/main.py` initialise FastAPI, charge le graphe V1 au démarrage et déclare les routes.
- `app/adapters.py` convertit les données du moteur en réponses JSON adaptées au frontend.
- Les traitements algorithmiques restent dans `python/metro_graph/`.


## 10. Références et ressources

Les supports du sujet et les jeux de données sont regroupés dans `ressources/` :

- `ressources/Examples/` : exemples fournis avec le sujet.
- `ressources/Version1/` : données textuelles V1, positions et plan de référence.
- `ressources/Version2_Version3/` : ressources des versions suivantes.

Liens utiles :

- [Dépôt GitHub FindME](https://github.com/Lekylouch/FindME)
- [Node.js](https://nodejs.org/)
- [Documentation interactive de l'API locale](http://localhost:8000/docs) (accessible uniquement lorsque le serveur démarre)

---
