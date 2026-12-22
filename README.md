# FindME

Projet académique « Métro, Efrei, Dodo » visant à concevoir un moteur de calcul d’itinéraires et d’analyse du réseau de métro parisien, accompagné d’une interface Web développée avec Flask.

Les documents de référence, exemples et données du sujet sont conservés dans le dossier `ressources/`.

## Récupérer le projet

Clonez le dépôt puis placez-vous dans son dossier :

```bash
git clone https://github.com/Lekylouch/FindME.git
cd FindME
```

## Préparer l’environnement Python

Sous Windows, dans PowerShell :

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Sous Linux ou macOS :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Organisation du travail

La branche `main` est la branche commune du projet et doit rester stable. Ne faites pas directement vos modifications sur `main`. Chacun crée une branche distincte pour chaque fonctionnalité ou correction, toujours à partir de la dernière version de `main`.

Avant de commencer une tâche, mettez `main` à jour puis créez votre branche :

```bash
git switch main
git pull --ff-only
git switch -c feature/nom-de-la-fonctionnalite
```

Exemples de noms de branches :

- `feature/recherche-itineraire`
- `feature/verification-connexite`
- `test/algorithme-dijkstra`
- `feature/python-graph-algo`

Travaillez et enregistrez vos changements sur votre branche. Avant de les proposer, vérifiez les fichiers modifiés et lancez les tests :

```bash
git status
python -m pytest
```

Ajoutez uniquement les fichiers liés à votre tâche, puis vérifiez ce qui sera inclus dans le commit :

```bash
git add chemin/du/fichier
git status
git diff --cached
```

Si les changements préparés sont corrects, créez le commit et envoyez votre branche sur GitHub :

```bash
git commit -m "Décrit brièvement la modification"
git push -u origin feature/nom-de-la-fonctionnalite
```

## Intégrer une fonctionnalité à `main`

Après avoir envoyé votre branche, ouvrez une pull request (PR) sur GitHub et demandez son intégration dans `main`. Un autre membre du groupe doit relire la PR et l’approuver. La fusion ne doit avoir lieu qu’après cette validation et la réussite des tests. Ne fusionnez pas une PR qui n’a pas été relue ou dont les tests échouent.

Après la fusion de la PR, mettez votre branche locale `main` à jour, puis supprimez la branche locale terminée :

```bash
git switch main
git pull --ff-only
git branch -d feature/nom-de-la-fonctionnalite
```

Si Git refuse de supprimer la branche parce que la PR a été fusionnée avec **Squash and merge**, vérifiez d’abord sur GitHub que la PR est bien fusionnée. Vous pourrez alors supprimer la branche locale avec `git branch -D feature/nom-de-la-fonctionnalite`.

GitHub peut également supprimer automatiquement la branche distante après la fusion. Pour activer cette option, un administrateur du dépôt ouvre **Settings > General > Pull Requests**, coche **Automatically delete head branches**, puis enregistre le réglage. Cette option ne supprime que la branche sur GitHub ; chaque membre supprime toujours sa branche locale avec la commande ci-dessus.

Moteur algorithmique & backend Python (python/)
La partie algorithmique (issue du prototype local et apportée sur la branche dédiée feat/python-graph-algo) est placée dans python/ à la racine du dépôt, au même niveau que ressources/ et web/.

### Architecture du dépôt

```text
FindME/
├── .github/workflows/deploy.yml
├── python/
│   ├── metro_graph/            # structures, graphe, chargeurs V1/V2, algorithmes, service
│   └── tests/                  # tests unitaires (unittest)
├── ressources/
│   ├── Examples/
│   ├── Version1/               # metro.txt, pospoints.txt (données V1 de référence)
│   └── Version2_Version3/
└── web/                        # interface React / TypeScript / Vite                       # interface React / TypeScript / Vite
```

### Modules et algorithmes 

| Sujet | Réalisation | Fichier |
|---|---|---|
| Graphe valué | Liste d’adjacence + liste d’arêtes ; sommet = (station, ligne) | `python/metro_graph/graph.py` |
| Connexité | BFS O(V+E) + simulation de fermetures de lignes/stations | `python/metro_graph/connectivity.py` |
| ACPM | Kruskal + Union-Find, propagation, poids total | `python/metro_graph/mst.py` |
| PCC | Dijkstra (tas maison), multi-sources/cibles, correspondances | `python/metro_graph/shortest_path.py` |
| Chargement V1 | Nettoyage et parsing metro.txt / pospoints.txt | `python/metro_graph/loader_v1.py` |
| Pipeline V2 (GTFS) | Prétraitement GTFS IDFM → graphe | `python/metro_graph/gtfs.py`, `python/metro_graph/loader_v2.py` |
| Orchestration | Préparation des graphes et requêtes métier | `python/metro_graph/service.py` |
| Tests | unittest (algorithmes, GTFS, API/conformité) | `python/tests/` |

### Données V1 / V2 et choix de PR

- **Données V1** : `metro.txt` et `pospoints.txt` restent dans `ressources/Version1/` (non dupliqués dans `python/data/v1/` pour éviter les doublons dans la PR).
- **Fichiers exclus de la PR** : les fichiers autonomes de l’ancien prototype (`server.py`, `lancer.bat`, `lancer.sh`, `lancer.command`, `docs/`, `venv/`) n’ont pas été poussés afin de ne pas créer de doublon avec Flask / `web/`.

### Lancer les tests Python & état de l’intégration
Lancer les tests Python & état de l’intégration
`python -m unittest discover -s python/tests`

Les algorithmes et structures de metro_graph/ sont prêts côté Python.

Limites temporaires avant branchement complet : tant que loader_v1.py / service.py et les tests n’utilisent pas explicitement ressources/Version1/ et que l’API Flask (port 8000) n’est pas reliée à web/, les suites V1Test, ApiTest, ConformityTest et PortabilityTest peuvent remonter des erreurs de chemins ou d’imports (data/v1/, server.py, web/).

## Le front (interface Web « Tracé »)

Cette partie explique l'interface à quelqu'un qui ne connaît pas les technologies utilisées. Son code est dans le dossier `web/`.

### Ce que fait le site

Il affiche le plan du métro et propose trois fonctions, choisies avec les boutons de gauche :

| Fonction | Ce que l'on voit |
|---|---|
| Itinéraire | Le trajet entre deux stations, sa durée et les correspondances |
| Connexité | Une onde de couleurs qui parcourt le réseau pour montrer que tout est relié |
| ACPM (arbre couvrant de poids minimal) | L'arbre construit arête par arête, comme une vidéo |

**Le site ne fait aucun calcul sur le graphe.** Les algorithmes appartiennent au serveur Python ; le site leur pose une question et dessine la réponse.

**État actuel :** le serveur n'existe pas encore. Le site utilise des **données de démonstration** (des fichiers enregistrés à l'avance). Un seul trajet est disponible (Pont de Neuilly → Villejuif, Louis Aragon), et l'arbre affiché est celui de Prim, même si l'on choisit Kruskal.

### Lancer le site (en local)

Il faut [Node.js](https://nodejs.org) 22.20 ou plus.

```bash
cd web
npm install      # une seule fois : télécharge les bibliothèques
npm run dev      # lance le site
```

Ouvrir ensuite http://localhost:5173. Pour l'arrêter : `Ctrl + C` dans le terminal.

### Les technologies et pourquoi

| Outil | Rôle | Pourquoi ce choix |
|---|---|---|
| **React** | Construit la page à partir de petits blocs réutilisables, les *composants* | Chaque zone de l'écran se travaille séparément, et l'affichage se met à jour tout seul quand une donnée change |
| **TypeScript** | JavaScript avec des types (on précise que la durée est un nombre, etc.) | Les erreurs sont signalées avant de lancer le site |
| **Vite** | Lance le site pendant le développement et prépare la version finale | Rapide et simple à configurer |
| **SVG** | Format de dessin vectoriel intégré au navigateur, utilisé pour le plan | Reste net quand on zoome, sans bibliothèque de cartographie : chaque trait est le nôtre |
| **CSS** | Apparence (couleurs, tailles, disposition) | Suffisant ici, sans bibliothèque supplémentaire |

### Organisation des dossiers

```text
web/src/
├── main.tsx        point d'entrée : démarre l'application
├── App.tsx         assemble l'écran et charge les données
├── api/            seul endroit qui parle au serveur, et les données de démo (mocks/)
├── store/          les choix de l'utilisateur, partagés par tous les composants
├── hooks/          les comportements : chargement, zoom, animations
├── components/     les morceaux de l'écran, un dossier par zone
├── styles/         les couleurs (tokens.css) et la mise en page
└── utils/          petites fonctions (afficher une durée, choisir une couleur)
```

### Les composants

Un *composant* est un morceau d'écran avec son propre code.

| Composant | Ce qu'il affiche | Utilisation |
|---|---|---|
| `Brand` | Le logo et le titre | En haut à gauche |
| `CommandBar` | La barre de recherche | Choisir le départ, l'arrivée et le critère, ou les inverser |
| `StationSelect` | Une liste déroulante de stations | Utilisé deux fois par `CommandBar` ; taper le début d'un nom permet de le trouver |
| `ModeRail` | Les trois boutons de gauche | Changer de fonction |
| `MetroMap` | Le plan et les boutons de zoom | Zoomer à la molette, glisser pour se déplacer, cliquer deux stations |
| `EdgesLayer` | Les tronçons, à la couleur de leur ligne | Posés sur le plan officiel, qui sert de fond |
| `RouteLayer` | Le trajet en couleur | Mode itinéraire |
| `MstLayer` | Les arêtes de l'arbre | Mode ACPM, la dernière ajoutée en jaune |
| `RouteTicket` | La durée et le détail du trajet | Panneau du bas, mode itinéraire |
| `ConnectivityPanel` | Le bouton de vérification et son résultat | Panneau du bas, mode connexité |
| `MstPlayer` | Les boutons lecture, pause, avancer, reculer | Panneau du bas, mode ACPM |
| `LineBadge` | La pastille ronde d'une ligne | Utilisé par `RouteTicket` |

### Comment les informations circulent

1. L'utilisateur fait un choix (par exemple une station de départ).
2. Le choix est enregistré dans le **store**, la mémoire commune du site.
3. `App` demande la nouvelle réponse à `api/client.ts`.
4. Le plan et le panneau du bas se redessinent avec cette réponse.

### Les choix importants

- **Un seul fichier parle au serveur** (`api/client.ts`) : passer des données de démo à la vraie API ne change rien d'autre. Il suffit de créer un fichier `web/.env` contenant `VITE_MOCK=0` et de lancer le serveur sur le port 8000.
- **Une station n'est dessinée qu'une fois**, même si plusieurs lignes la desservent (dans le graphe, elle compte un sommet par ligne).
- **Le plan officiel sert de fond** (`ressources/Version1/metrof_r.png`) : les coordonnées des stations ont été mesurées sur cette image, donc nos stations et nos lignes colorées se superposent exactement. Quand on cherche un trajet, le reste du réseau s'estompe pour le faire ressortir.
- **Accessibilité** : utilisable au clavier, et les animations sont coupées si le système demande à les réduire.
