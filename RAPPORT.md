# Rapport du projet FindME

**Module :** Algorithmes et théorie des graphes, Efrei Paris-Bordeaux, 2026-2027

**Groupe :** Nicolas HO, Chirac MUGISHA, Sylvestre IBARA, Erinn RYANN

**Date :** 24/12/2026

**Code source :** <https://github.com/Lekylouch/FindME> (pas de site en ligne à ce jour : l'application se lance en local)

---

## 1. Introduction et version choisie

L'objectif est de développer une application qui explore le réseau du métro parisien et recherche des itinéraires, à l'aide d'algorithmes de théorie des graphes écrits par nos soins.

Nous avons choisi la **version 1** : données historiques (1998–2002), sans horaires de passage. Les données sont directement exploitables, ce qui permet de concentrer le travail sur la modélisation et les algorithmes.

| Fonction demandée | État |
|---|---|
| Vérification de la connexité | Réalisée (bouton et animation) |
| Itinéraire le plus court (lignes, directions, correspondances, durée) | Réalisé, avec un second critère « moins de correspondances » |
| Arbre couvrant de poids minimum (affichage, poids total, étapes) | Réalisé, avec Prim et Kruskal |
| Interface graphique | Réalisée : plan du métro, choix des stations, itinéraire, connexité et ACPM |

## 2. Traitement des données

Fichiers utilisés : `metro.txt` (stations et liaisons), `pospoints.txt` (positions), `metrof_r.png` (plan). La lecture est faite par `python/metro_graph/loader_v1.py`.

- Format des sommets : `V numéro nom ;ligne ;terminus branchement`
- Format des arêtes : `E sommet1 sommet2 temps_en_secondes`

**Lecture et nettoyage.** Chaque ligne est reconnue par une expression régulière, qui tolère les doubles espaces présents dans 4 lignes de sommets. Dans `pospoints.txt`, le caractère `@` est remplacé par une espace, un point parasite (« Nice ») est ignoré et la coquille « Place d'Itali » est corrigée. Une arête reliant deux sommets de même nom sur des lignes différentes est marquée comme correspondance.

**Vérifications à la construction.** Le graphe refuse les sommets ou arêtes en double, les boucles, les arêtes vers un sommet inconnu et les poids négatifs.

**Positions des stations.** `pospoints.txt` contient 481 points sans numéro de sommet, et plusieurs points pour une même station. Les points sont regroupés ligne par ligne, dans l'ordre du fichier, puis moyennés pour chaque couple (station, ligne). Pour 7 sommets sans correspondance directe, on prend le point de même nom le plus proche des voisins déjà placés.

## 3. Modélisation du réseau

Le réseau est un graphe non orienté et pondéré G = (V, E).

| Élément | Signification | Nombre |
|---|---|---|
| Sommet | Un couple (station, ligne) | 376 |
| Arête de trajet | Deux stations voisines sur une ligne | 363 |
| Arête de correspondance | Deux lignes d'une même station | 110 |
| Poids | Durée en secondes | — |

Le réseau compte 16 lignes et 296 noms de stations différents. Le degré maximal d'un sommet est 6.

**Pourquoi certaines stations apparaissent-elles plusieurs fois ?** Parce qu'un sommet représente une station *sur une ligne donnée*. Une station desservie par trois lignes a trois numéros.

**Station desservie par plusieurs lignes.** Ses sommets sont reliés entre eux par des arêtes de correspondance. On peut ainsi savoir sur quelle ligne on se trouve et compter les changements. Pour une recherche, tous les sommets de la station de départ et d'arrivée sont considérés : l'utilisateur choisit un nom, pas une ligne.

**Terminus et branchements.** Le champ « terminus » de `metro.txt` (34 sommets) sert à afficher la direction. Les fourches (lignes 7 et 13) sont des sommets à plusieurs voisins sur une même ligne ; avant une fourche, les deux terminus possibles sont affichés. Les boucles (7bis, 10) sont des cycles du graphe. Limite : le graphe est non orienté, comme le demande l'énoncé, donc les tronçons à sens unique sont parcourus dans les deux sens.

**Temps de correspondance.** Ils sont comptés à 0 s, car l'énoncé les suppose négligeables en version 1, même si `metro.txt` indique 180, 240 ou 300 s. Les captures d'exemple du dépôt du sujet comptent ces durées : le réglage `NEGLECT_TRANSFERS` de `app/main.py` permet de les rétablir.

## 4. Structures de données

Toutes les structures de calcul sont écrites à la main (`python/metro_graph/structures.py` et `graph.py`).

| Structure | Utilisation | Justification |
|---|---|---|
| Liste d'adjacence (dictionnaire) | Représenter le graphe | Le graphe est creux : 946 entrées, contre 141 376 cases pour une matrice 376 × 376. Les voisins s'obtiennent directement |
| Liste des arêtes | Kruskal, envoi du réseau à l'interface | Parcours de toutes les arêtes en O(m) |
| Dictionnaire (paire de sommets → arête) | Retrouver le poids d'un tronçon | Accès en O(1) en moyenne |
| Dictionnaire (nom → sommets) | Retrouver une station par son nom | Accès en O(1) en moyenne |
| File (tableau et indice de tête) | Parcours en largeur | Ajout et retrait en O(1) |
| Tas binaire minimum | Dijkstra et Prim | Ajout et retrait du minimum en O(log taille) |
| Union-Find (compression de chemin, union par rang) | Kruskal | Détection d'un cycle en temps quasi constant |
| Tri fusion | Tri des arêtes et des noms | Stable, O(k log k) dans tous les cas |

## 5. Algorithmes

Notation : n = |V| sommets, m = |E| arêtes.

### 5.1 Connexité

- **Algorithme :** parcours en largeur (BFS), dans `connectivity.py`.
- **Principe :** depuis un sommet, on visite tous ses voisins, puis les voisins des voisins. Le graphe est connexe si un seul parcours atteint tous les sommets ; sinon on relance un parcours pour chaque composante restante.
- **Justification :** il est linéaire, sans récursivité, et donne pour chaque sommet sa distance en nombre d'arêtes au départ, utilisée pour l'animation en onde.
- **Complexité :** parcours en O(n + m), mémoire O(n). Le tri préalable des sommets ajoute O(n log n).

```text
BFS(départ) :
    niveau[départ] = 0 ; enfiler départ
    tant que la file n'est pas vide :
        u = défiler
        pour chaque voisin v de u non visité :
            niveau[v] = niveau[u] + 1 ; enfiler v
```

### 5.2 Plus court chemin

- **Algorithme :** Dijkstra avec tas binaire, dans `shortest_path.py`.
- **Principe :** on traite toujours le sommet non traité le plus proche du départ, puis on met à jour la distance de ses voisins.
- **Justification :** tous les poids sont positifs ou nuls, condition nécessaire à Dijkstra.
- **Plusieurs lignes au départ et à l'arrivée :** tous les sommets de la station de départ démarrent à la distance 0, et la recherche s'arrête au premier sommet d'arrivée sorti du tas.
- **Deux critères dans un seul poids entier.** « Plus rapide » : poids = durée × (m + 1) + 1 si correspondance ; à durée égale, le trajet avec le moins de correspondances gagne. « Moins de correspondances » : poids = durée + P si correspondance, où P dépasse la somme de tous les poids ; la durée ne sert qu'à départager.
- **Directions et correspondances :** le chemin est découpé à chaque arête de correspondance (`itinerary.py`). Pour chaque tronçon, on suit la ligne vers l'avant jusqu'à son ou ses terminus.
- **Complexité :** temps O((n + m) log n), mémoire O(n + m).

```text
Dijkstra(sources, cibles) :
    dist[s] = 0 pour chaque source s ; les mettre dans le tas
    tant que le tas n'est pas vide :
        (d, u) = extraire le minimum
        si u déjà traité : continuer
        si u est une cible : remonter les prédécesseurs et renvoyer le chemin
        pour chaque voisin v de u :
            si d + poids(u, v) < dist[v] :
                dist[v] = d + poids(u, v) ; précédent[v] = u ; insérer v
```

### 5.3 Arbre couvrant de poids minimum

Nous avons implémenté **Kruskal** et **Prim** (`mst.py`), ce qui permet de les vérifier l'un par l'autre.

- **Kruskal :** on trie les arêtes par poids et on garde chaque arête qui ne crée pas de cycle, vérification faite par Union-Find.
- **Prim :** on part d'un sommet et on ajoute à chaque étape l'arête la moins chère qui sort de l'arbre, choisie dans un tas.
- **Justification :** le graphe est connexe et pondéré ; les deux méthodes gloutonnes donnent un arbre minimal. Les arbres peuvent différer à poids égal, mais leur poids total est identique.
- **Étapes pour l'animation :** chaque arête retenue est enregistrée dans l'ordre, avec le poids cumulé. L'interface rejoue cette liste.
- **Complexité :** Kruskal, temps O(m log m) pour le tri, quasi linéaire ensuite ; Prim, temps O(m log n). Mémoire O(n + m).

```text
Kruskal :                              Prim :
    trier les arêtes par poids             arbre = {sommet de départ}
    pour chaque arête (a, b) :             mettre ses arêtes dans le tas
        si trouver(a) ≠ trouver(b) :       tant que l'arbre est incomplet :
            unir(a, b)                         extraire l'arête minimale
            ajouter l'arête                    si elle sort de l'arbre : l'ajouter
                                               et insérer les arêtes du nouveau sommet
```

## 6. Application et interface 


### Architecture

Les calculs sont faits en Python, l'affichage dans le navigateur.

```text
Navigateur (React + TypeScript)  <-- HTTP, JSON -->  Serveur Python (FastAPI)  -->  moteur de graphes
```

- **Moteur** (`python/metro_graph/`) : lecture des données et algorithmes écrits par nos soins.
- **API** (`app/`) : une route par fonction (`/api/network`, `/api/stations`, `/api/path`, `/api/connectivity`, `/api/mst`).
- **Interface** (`web/`) : elle ne calcule ni chemin, ni arbre, ni connexité ; elle affiche les réponses de l'API. Un seul fichier, `web/src/api/client.ts`, communique avec le serveur.

Au début, l'interface a été développée avec des données de démonstration, le temps que le serveur soit écrit. Le branchement n'a demandé de changer que ce fichier et deux messages à l'écran.

### Interface

- **Plan :** le plan du métro sert de fond ; les stations et les liaisons sont dessinées par-dessus en SVG, aux couleurs des lignes. Zoom à la molette, déplacement à la souris, clic sur une station pour la choisir.
- **Itinéraire :** durée, nombre de correspondances et d'arrêts, puis une carte par ligne avec sa direction. Deux critères : « Plus rapide » ou « Moins de correspondances ».
- **Connexité :** les stations se colorent selon leur distance au point de départ du parcours.
- **ACPM :** Prim ou Kruskal, construction arête par arête (lecture, pause, pas à pas, curseur) et poids cumulé.
- **Accessibilité et mobile :** utilisation au clavier, animations décoratives réduites si le système le demande (l'onde de connexité, qui montre le parcours, se joue toujours), mise en page adaptée aux petits écrans.

**Bibliothèques utilisées (affichage et interface seulement) :** React, Vite, TypeScript, polices Fontsource, FastAPI et Uvicorn pour le serveur HTTP. Aucune ne réalise d'algorithme de graphe.

**Installation et lancement :** un seul script, `py lancer.py` (voir `README.md`).

![Itinéraire](docs/captures/itineraire.jpg)

![Connexité](docs/captures/connexite.jpg)

![Arbre couvrant de poids minimum](docs/captures/acpm.jpg)

## 7. Résultats et tests

Résultats obtenus avec nos algorithmes, correspondances à 0 s.

| Test | Entrée | Résultat attendu | Résultat obtenu |
|---|---|---|---|
| Connexité | Réseau complet | 1 composante | 1 composante de 376 sommets, 26 niveaux |
| Itinéraire sur une seule ligne | Saint-Lazare → Saint-Denis-Université | Ligne 13 seule | 9 min 51 s, 11 arrêts, 0 correspondance |
| Critère « plus rapide » | Pont de Neuilly → Villejuif, Louis Aragon | Durée minimale | 19 min 20 s, 5 correspondances |
| Critère « moins de correspondances » | Même trajet | Changements minimaux | 20 min 14 s, 1 correspondance (lignes 1 et 7) |
| Branche de la ligne 7 | Place d'Italie → Mairie d'Ivry | Direction Mairie d'Ivry | 4 min 21 s, direction correcte |
| Autre branche | Place d'Italie → Villejuif, Louis Aragon | Direction Villejuif | 3 min 16 s, direction correcte |
| Départ égal à l'arrivée | Nation → Nation | Message d'erreur | Erreur 400 avec message |
| Station inconnue | « Zzz » → Nation | Message d'erreur | Erreur 404 « Station inconnue » |
| ACPM : nombre d'arêtes | Réseau complet | n − 1 = 375 | 375 (dont 80 correspondances) |
| ACPM : poids total | Prim et Kruskal | Identiques | 12 856 s pour les deux |

**Contrôle indépendant.** Sur 600 trajets tirés au hasard, chacun avec les deux critères, les résultats de Dijkstra ont été comparés à une seconde méthode (relaxations successives) : aucun écart.

**Temps de calcul observés** (requête complète, sur un ordinateur portable) : itinéraire environ 5 ms, ACPM environ 20 ms.

**Tests automatiques.** `python/tests/test_metro.py` contient 54 tests, qui réussissent tous. Ils vérifient les structures de données, le chargement des fichiers, les algorithmes (Dijkstra comparé à Bellman-Ford, Prim comparé à Kruskal), les directions, le serveur et l'interdiction des bibliothèques d'algorithmes et des tris intégrés. Pour les lancer, après un premier `py lancer.py` :

```text
.venv\Scripts\python.exe -m pytest        (Windows)
./.venv/bin/python -m pytest             (Linux, macOS)
```

## 8. Difficultés rencontrées 

| Difficulté | Solution |
|---|---|
| `pospoints.txt` n'a pas d'identifiant de sommet et contient des anomalies | Regroupement par ligne, moyenne des points, corrections explicites |
| Les branches et les boucles rendent la direction ambiguë | Terminus déclarés dans les données, et affichage des deux directions avant une fourche |
| Les captures d'exemple du sujet comptent les temps de correspondance, le texte les suppose nuls | Nous suivons le texte, avec un réglage pour revenir en arrière |
| Avec des correspondances à 0 s, « Plus rapide » pouvait ajouter des changements de ligne inutiles | Départage des chemins de même durée par le nombre de correspondances |
| L'onde de connexité utilisait les niveaux dans le désordre | Niveaux rangés par numéro de sommet dans l'API |
| Un long trajet élargissait toute la page | Texte caché des pastilles gardé dans la zone défilante |
| Lancer le projet demandait Node.js et deux terminaux | Site construit à l'avance et servi par le serveur Python, un seul script |

## 9. Conclusion

L'application répond aux quatre demandes du sujet (connexité, plus court chemin, arbre couvrant, interface) avec des algorithmes écrits par nos soins. En complément, elle propose un second critère d'itinéraire et un second algorithme d'arbre couvrant.

**Améliorations possibles :** tenir compte du sens unique des boucles, proposer plusieurs itinéraires en même temps, remettre la suite de tests en état et mettre l'application en ligne.
