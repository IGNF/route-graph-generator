# CHANGELOG

## 4.2.16
FIXED:
- GTFS cleaning keeps each Valhalla transit tile below its limit of 4095 distinct schedules. In tiles above a budget of 3500 (for example, Paris), calendar exceptions of the services contributing the most unique schedules are replaced with weekly calendars. This fixes the `valhalla_convert_transit` error "Exceeding maximum number of transit schedule entries per tile". The processing report lists the number of approximated services per network in `approximated_calendar_services`.

## 4.2.15
FIXED:
- GTFS cleaning removes stop-times referencing stations or other non-platform locations that can crash Valhalla transit conversion.
- GTFS cleaning preserves calendar exceptions and creates calendars for services defined only by dates, instead of approximating their schedules as weekly patterns.


## 4.2.13
FIXED:
- osm2osrm: osrm-extract stuck for days on "Generating edge-expanded edges": the OSRM profile no longer uses the long, per-section unique way_names JSON as the way name, but the first non-empty value among nom_1_droite, nom_1_gauche, cpx_toponyme_route_nommee and cpx_numero (way_names is unchanged for Valhalla)

## 4.2.12
ADDED:
- pivot2osrm : logs in osrm processes

## 4.2.11
FIXED:
- pivot2osm: nodes and ways are read with keyset pagination (`id > last_id LIMIT n`) and per-batch retry instead of a single long-lived server-side cursor, so a connection loss no longer fails the whole export
- database: TCP keepalives enabled on the work connection (`SQL_KEEPALIVES_IDLE`, `SQL_KEEPALIVES_INTERVAL`, `SQL_KEEPALIVES_COUNT`, defaults 60/10/5)
- pivot2osm: progress logs while writing nodes and ways

## 4.2.10
FIXED:
- osm building: every BDTopo nature/importance now gets an OSM highway tag (most roads were dropped by Valhalla's default lua)
- osm building: "Route à 2 chaussées" is no longer tagged as motorway
- osm building: classified roads are no longer tagged service=driveway
- osm building: way_names is written to the OSM name tag so Valhalla returns street names
- sql: way_names is built with json_build_object (valid JSON when names contain `"` or `\`) and `;` is escaped as `\u003b` so Valhalla does not split the name

## 4.2.9
FIXED:
- GTFS conversion (added steps in cleaning)
- valhalla.json now declares std out for logging on runtime

## 4.2.8
TEMP:
- add logs for valhalla convert transit for debugging purposes

## 4.2.7
TEMP:
- add logs for valhalla convert transit for debugging purposes

## 4.2.6
FIXED:
- valhalla_build_timezones did not run correctly
CHANGED:
- valhalla_convert_transit: limit to 2 cpus

## 4.2.5
FIXED:
- valhalla_build_config failed with return code 2 (unrecognized arguments): use the top-level --logging-type/--logging-file-name flags supported by pyvalhalla 3.7.0 instead of the nonexistent --mjolnir-logging-* ones

## 4.2.4
FIXED:
- reduce Valhalla/mjolnir log verbosity during transit tiles generation (redirected to a file instead of stdout)
- stderr no longer merged into subprocess outfile captures, which could corrupt binary outputs
- build and use a timezone database (valhalla_build_timezones) to avoid "Timezone not found" warnings for every stop
CHANGED:
- deduplicate repeated subprocess log lines instead of logging each occurrence
- lower urllib3/requests logging level to WARNING
- throttle/disable tqdm progress bars in gtfs pipeline when not attached to a terminal (each refresh was logged as its own line)

## 4.2.3
FIXED:
- remove zipping gtfs output by default

## 4.2.2
CHANGED:
- gtfs pipeline now logs reports
FIXED:
- no valhalla transit tiles

## 4.2.1
CHANGED:
- gtfs pipeline now exports rports alongside valhalla.json

## 4.2.0
ADDED:
- added gtfs pipeline in valhalla building
- (dev) local docker compose for testing

## 4.1.6
FIXED:
- database timeout in osm buidling

## 4.1.5
FIXED :
- psycopg2 version

## 4.1.4
FIXED :
- docker image build

## 4.1.3
FIXED :
- osm building division by zero

## 4.1.2
FIXED :
- osm building typo error

## 4.1.1
FIXED :
- osm building key error

## 4.1.0
ADDED :
- added new osm-specific tags in osm building for valhalla costing options

REMOVED :
- custom valhalla lua building

## 4.0.0
UPDATED :
- (breaking) upgrade OSRM to 6.0.0
- upgrade Valhalla to 3.6.1, using main repo instead of custom one
- lighter and faster docker image build
- added more attributes in way_names

## 3.1.7
FIXED :
- wrong database manager logic for set statement timeout

## 3.1.6
FIXED :
- wrong database manager logic for select + batch fetch

## 3.1.5
FIXED :
- database manager does not raie error when retries have failed

## 3.1.4
FIXED :
- sql convert interprets VACUUM incorrectly

## 3.1.3
CHANGED:
- reduce log verbosity on database update

## 3.1.1
CHANGED:
- database connection managment now handled by separate class, that implements retries and timeout

## 3.1.0
ADDED:
- fields vla_par_defaut, cout_penalites, vehicule_leger_interdit, cout_vehicule_prioritaire

## 3.0.0
REMOVED:
- remove field "bade_cyclable" after its removal in BD TOPO

## 2.2.9
ADDED:
- get transport_exceptionnel field of bdtopo in pgr data

## 2.2.8
FIXED:
- wrong import in _lua_builder.py

## 2.2.7
FIXED:
- Osrm : wrong duration in shortest profiles

## 2.2.6

FIXED:
- subprocess : None value can be returned as returncode. Need to wait for process stop in this case

## 2.2.5

CHANGED:
- Valhalla build config: increase default isochrone limits
- subprocess : check return code and raise Runtime exception if not 0

## 2.2.4

CHANGED:
- Pivot to pgr: Not using clean_grpah method anymore, but a SQL query

## 2.2.3

CHANGED:
- Pivot to osm: Using batches for fetching edges in pivot DB

## 2.2.2

ADD:
- VACUUM ANALYSE is done only on created tables
- Templates for issues and PR
- A code of conduct was adapted from the contributor covenant
- A contributing was added
- The DCO was added
- Restrict access to pedestrian ways according to BDTOPO
- Better handling of urbain column inside the BDTOPO

FIX:
- Durée de parcours incohérente sur OSRM entre car-fastest et car-shortest
- Wrong data types for some restrictions of the BDTOPO

## 2.2.1

CHANGED:
- reference de la doc à la branche master
- modification de la ci github pour prendre en compte la branche master
- suppression du déploiement de github pages lors d'un tag


## 2.2.0

FIX:
- pas d'exception si certains attributs non nécessaire ne sont pas présent dans le .json pour la création de configuration road2
- suppression d'attribut 'name' dans la configuration d'exemple

ADD:
- ajout d'un json-schema pour le fichier cost_calculations

## 2.1.0

FIX:
- Déconnexion de la base de données de travail après traitement

CHANGES:
- Pas de connexion à la base de travail si non utilisée

ADD:
- Ajout de la documentation sur GitHub Pages : https://ignf.github.io/route-graph-generator/
- Ajout de la publication de l'image docker sur le container GitHub : https://github.com/IGNF/route-graph-generator/pkgs/container/route-graph-generator
- Première livraison sur PyPi
- Ajout de tests de bout en bout avec pytest. Pour l'instant sql2pivot et pivot2osm sont testés.
- Ajout support des schémas d'entrée pour la conversion vers la base pivot
- Ajout d'un script pour la conversion d'une BDTOPO

UPDATE:
- Mise à jour version python en 3.10 dans l'image docker
- Mise à jour dockerfile pour meilleur gestion des requirements
- Mise à jour dockerfile pour utiliser la version bullseye de debian

## 2.0.0

FIX:
- Mauvaises configurations dans certains fichiers pour la partie docker

CHANGE:
- Ajout de 5 secondes en milieu urbain pour les données BDuni
- Modification de la version de notre fork valhalla

ADD:
- Ajout du fichier licence

UPDATE:
- Mise à jour de la documentation des fichiers de génération
- Mise à jour des fichiers de génération dans la partie docker (wkt, renommage de fichiers, contraintes sur valhalla)

## 1.2.3

DEPS:
- Utilisation d'un fork de Valhalla pour avoir plus d'options (en attente de merge sur le projet initial)

## 1.2.1

UPDATE
- Passage à OSRM 5.26.0

## 1.2.0

CHANGE :
- suppression de la partie ssh
- modification des fichiers de configuration des générations
- renommage de r2gg-populate_pivot en r2gg-sql2pivot
- Ajout d'une commande pour générer la configuration de Road2 r2gg-road2config
- Gestion interne différente pour prendre en compte la nouvelle configuration de Road2 (gestion de sources et ressources différente)

## 1.1.2

FEATURES
- génération de données Valhalla
- possibilité d'utiliser des fichiers .osm.pbf pour osrm

## 1.1.1

FEATURES :
- génération à partir de données OSM dans l'image docker si aucun argument n'est fourni

## 1.1.0

FEATURES :
- génération des ressources smartpgr

CHANGE :
- refonte de la partie docker
- refactorisation de la partie OSRM
- mise à jour de la configuration docker pour Road2

FIX :
- diverses petites corrections dans le script sql et dans les scripts python
