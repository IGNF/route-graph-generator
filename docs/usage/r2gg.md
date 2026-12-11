# r2gg : road2 graph generator

Bibliothèque de scripts Python permettant la génération de graphs utilisables par l'application road2

## Fonctions publiques

Les fonctions publiques exposées par r2gg permettent de réaliser les trois processus des scripts de génération. Les fonctions utile à une génération complète peuvent être lancées via la commande suivante :
`python3 r2gg.fonction config.json`

Au passage, ces fonctions ont toutes besoin d'un fichier de configuration (décrit [ici](./configuration.md)) pour pouvoir fonctionner. Des exemples sont disponibles dans le dossier {{ '[docker/config]({}/tree/{}/docker/config)'.format(repo_url, repo_branch) }}.

Mais on peut décider de n'en lancer que certaines selon le résultat que l'on souhaite obtenir.

### `sql2pivot()`
Cette fonction permet d'extraire des données SQL d'un format quelconque vers la base pivot dans le format pivot.

### `pivot2pgrouting()`
Permet de convertir les données au fromat pgRouting (le type de ressource dans config.json doit être `pgr`).

### `pivot2osm()`
Permet de convertir les données au fromat osm. Le type de ressource dans config.json doit être `osrm` ou `valhalla`, sachant que le premier donnera des `.osm` et le second des `.osm.pbf`.

### `osm2osrm()`
Permet de convertir des données OSM en données OSRM.

### `osm2valhalla()`
Permet de convertir des données OSM (`.osm` ou `.osm.pbf`) en données Valhalla.

Pour une source `valhalla`, un bloc optionnel `gtfs` peut être ajouté dans la configuration pour télécharger et nettoyer les GTFS avant `valhalla_build_tiles`.
Champs supportés dans `gtfs`:
- `enabled` (booléen): active la pipeline GTFS si `true`
- `apiUrl` (string): URL de l'API datasets GTFS
- `getOutputDir` (string): dossier de sortie brut (`gtfs_in`)
- `cleanOutputDir` (string): dossier de sortie nettoyé (`gtfs_clean`)
- `transitDir` (string): dossier des tuiles transit Valhalla

Quand activé, le rapport `processing_report.json` produit par le nettoyage GTFS est copié dans `generation.workingSpace.directory`.
Les passages de `stop_times.txt` qui référencent un arrêt absent ou un lieu autre qu'un arrêt/quai (`location_type` égal à `0` ou vide) sont supprimés pour éviter les erreurs de conversion Valhalla. Cette suppression peut modifier les trajets ; un réseau sans passage restant est exclu et signalé dans le rapport.
Les exceptions de `calendar_dates.txt` sont conservées. Pour les services définis uniquement par des dates, un calendrier sans jours hebdomadaires est créé afin que Valhalla puisse lire leurs exceptions. Si une date ajoutée dépasse la fin d'un calendrier existant, ce calendrier est prolongé et les jours de service hebdomadaire supplémentaires sont annulés par des exceptions. Valhalla encode les dates de service dans une fenêtre de 60 jours à partir de la date des tuiles.

Valhalla accepte au plus 4095 calendriers distincts par tuile de transport (0,25°). Une fois tous les flux nettoyés, le nombre de calendriers de chaque tuile est calculé comme dans `valhalla_convert_transit`. Si une tuile dépasse 3500 calendriers (marge pour le décalage de date avant la conversion), les exceptions des services qui y apportent le plus de calendriers uniques sont remplacées par un calendrier hebdomadaire. Ce calendrier contient les jours de la semaine circulés dans la fenêtre de 60 jours et commence au premier jour circulé. Les autres services conservent leurs exceptions. Le rapport `processing_report.json` indique pour chaque réseau le nombre de services approximés (`approximated_calendar_services`).

### `road2config()`
Permet de générer la configuration utile à Road2 pour lire les données.

## Fonctions privées

Chacune des fonctions publiques est en fait l'enchaînement de deux fonctions privées :

- `_configure()` qui lit le fichier de configuration fourni en argument et initialise la connexion à la base de donnée pivot. Cette fonction est définie dans le fichier `_configure.py`
- Une fonction permettant la conversion à proprement parler. Ces fonctions sont définies dans le fichier `_main.py`

### Liste des fichiers

- `__init__.py` expose les fonctions publiques
- `_configure.py` contient la fonction qui permet la configuration du script à l'aide du fichier de configuration
- `_file_copier.py` permet de copier un fichier
- `_lua_builder.py` permet de construire les LUA pour OSRM
- `_main.py` contient les fonctions de conversion et de génération des données à partir de la configuration
- `_osm_building.py` contient les fonctions permettant la construction de fichier osm
- `_osm_to_pbf.py` permet de convertir un `.osm` avec `.osm.pbf`
- `_output_costs_from_costs_config.py` contient la fonction permettant de calculer des coûts à partir d'un fichier de configuration des coûts
- `_path_converter.py` permet de convertir un chemin de fichier pour un autre dossier
- `_pivot_to_osm.py` permet la conversion des données au format pivot vers un fichier `.osm`
- `_pivot_to_pgr.py` permet la conversion des données au format pivot vers une base pgrouting
- `_read_config.py` permet la lecture des fichiers de configuration au format JSON
- `_sql_building.py` contient des fonctions pour construire des requêtes SQL
- `_subprocess_execution.py` permet l'exécution de lignes de commandes par les scripts
- `_valhalla_lua_builder.py` permet de construire le LUA pour valhalla
