## 1. Infrastructure cloud

*Partie rédigée par Assil. Elle couvre la plateforme qui héberge le traitement : conteneurs, réseau, stockage, configuration et sécurité.*

### 1.1 Problème traité et objectifs

Le traitement de 251 000 ventes fait intervenir cinq outils différents (Spark, MySQL, Grafana, Hadoop HDFS, un script Python pour Claude), chacun avec sa version, ses dépendances et sa configuration. Installer tout cela à la main sur les quatre PC du groupe serait long, fragile, et donnerait des résultats différents d'une machine à l'autre.

L'infrastructure doit donc :

1. **Être reproductible** : la même plateforme, avec le même résultat (« lignes finales : 249960 »), sur n'importe quel poste, en quelques commandes.
2. **Être isolée et sécurisée** : les services communiquent entre eux sans être exposés inutilement, et aucun secret n'est publié.
3. **Conserver les données** : les résultats et les fichiers ne doivent pas disparaître quand on arrête ou recrée un conteneur.
4. **Résister aux pannes simples** : un service qui s'arrête de façon inattendue doit redémarrer seul.
5. **Être portable vers le cloud** : pouvoir passer du PC à une machine virtuelle louée sans réécrire l'infrastructure.

### 1.2 Concepts de Cloud Computing mobilisés

Le NIST définit le cloud computing comme un modèle d'accès à la demande, par le réseau, à un ensemble partagé de ressources configurables, fournies et libérées rapidement avec un effort de gestion minimal [1]. Notre plateforme reprend ces idées à l'échelle d'une machine :

| Concept | Mise en œuvre dans le projet |
|---|---|
| **Virtualisation par conteneurs** | Chaque composant tourne dans un conteneur Docker isolé, qui partage le noyau de la machine mais possède son propre système de fichiers, son réseau et ses processus [2]. |
| **Infrastructure as Code** | Toute l'infrastructure est décrite dans un fichier texte versionné, `docker-compose.yml`, au lieu d'être configurée à la main [3]. |
| **Libre-service à la demande** | Spark et Claude sont lancés par une commande, utilisent les ressources pendant le calcul, puis sont supprimés (`run --rm`). |
| **Mutualisation des ressources** | Tous les conteneurs partagent le processeur, la mémoire et le disque alloués à Docker. |
| **Stockage distribué** | HDFS découpe les fichiers en blocs gérés par un namenode et stockés par des datanodes [4]. |
| **Modèles de service (IaaS, PaaS, SaaS)** | Chaque conteneur correspond à un service cloud managé (§ 1.7), et l'API Claude est un service SaaS réellement distant. |
| **Séparation code / configuration** | Les secrets vivent dans `.env`, hors du dépôt, selon le principe des applications « 12 facteurs » [5]. |

### 1.3 Conception : architecture globale

![Schéma d'architecture](schema_architecture.png)

> **[Figure 1 — Architecture de la plateforme : conteneurs, réseau privé `backend`, volumes nommés et parcours des données CSV → (HDFS) → Spark → MySQL → Grafana / Claude.]**

| Service | Image | Rôle | Démarrage |
|---|---|---|---|
| `mysql` | `mysql:8.0` | Stocke les 4 tables de résultats produites par Spark | Permanent |
| `grafana` | `grafana/grafana:11.3.0` | Tableau de bord, lit les résultats dans MySQL | Permanent |
| `spark` | `apache/spark:3.5.3-python3` | Nettoie le CSV et calcule les 4 analyses | À la demande (profil `job`) |
| `claude` | construite depuis `./claude` | Résume les résultats avec l'API Claude | À la demande (profil `claude`) |
| `namenode` | `apache/hadoop:3.4.1` | Maître HDFS : arborescence et emplacement des blocs | Optionnel (profil `hdfs`) |
| `datanode` | `apache/hadoop:3.4.1` | Stocke les blocs de données HDFS | Optionnel (profil `hdfs`) |
| `hdfs-init` | `apache/hadoop:3.4.1` | Copie les CSV de `./data` dans HDFS (`/ventes`) | Optionnel (profil `hdfs`) |

**Interactions.** Le fichier brut est lu par Spark, soit directement dans le dossier `./data` monté en lecture seule, soit dans HDFS (`hdfs://namenode:8020`). Spark écrit ses résultats dans MySQL par JDBC. Grafana et le script Claude lisent ces résultats en SQL. L'utilisateur n'accède qu'à Grafana (port 3000) et, en option, à l'interface HDFS (port 9870).

### 1.4 Réalisation et choix techniques

#### Le réseau privé `backend`

Tous les conteneurs sont reliés à un réseau Docker dédié. Docker y fournit un DNS interne : chaque conteneur joint les autres par leur **nom de service** (`mysql:3306`, `namenode:8020`), sans adresse IP écrite dans le code. Les échanges entre Spark, MySQL et HDFS restent internes, et seuls les ports listés dans `ports:` sont visibles depuis le PC.

#### Variables d'environnement et fichier `.env`

`docker-compose.yml` ne contient aucun mot de passe, seulement des références comme `${MYSQL_PASSWORD}`. Au lancement, Docker Compose les remplace par les valeurs du fichier `.env`, puis les injecte dans les conteneurs sous forme de variables d'environnement, que lisent MySQL, Grafana, le script Spark (`os.environ`) et le script Claude.

| Variable | Utilisée par |
|---|---|
| `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | MySQL, Spark, Grafana, Claude |
| `GRAFANA_ADMIN_PASSWORD` | Grafana |
| `ANTHROPIC_API_KEY`, `DRY_RUN` | Claude |
| `CSV_PATH` | Spark : fichier à analyser, local (`/data/...`) ou HDFS (`hdfs://...`) |

**Pourquoi `.env` reste hors de GitHub.** Il contient les mots de passe de la base et, éventuellement, la clé de l'API Claude, qui est payante. Un dépôt est cloné et copié, et un secret qui y a été poussé reste dans l'historique même après suppression. Une clé exposée peut être utilisée par n'importe qui, à nos frais. `.env` est donc listé dans `.gitignore`, et le dépôt ne contient que `.env.example`, un modèle que chacun copie et complète.

#### Volumes : ce qu'ils protègent

Un conteneur est jetable : ce qu'il écrit à l'intérieur disparaît avec lui. Les **volumes nommés** sont stockés par Docker en dehors des conteneurs et survivent à leur suppression.

| Volume | Monté dans | Ce qu'il protège |
|---|---|---|
| `mysql_data` | `/var/lib/mysql` | La base `ventes` et les 4 tables calculées par Spark |
| `grafana_data` | `/var/lib/grafana` | Les tableaux de bord créés à la main, les comptes et réglages de Grafana |
| `hdfs_namenode` | `/data` (namenode) | Les métadonnées HDFS : arborescence et liste des blocs |
| `hdfs_datanode` | `/data` (datanode) | Les blocs des fichiers CSV stockés dans HDFS |

`docker compose down` supprime les conteneurs et le réseau mais garde les volumes. `docker compose down -v` supprime aussi les volumes et efface toutes les données : le groupe ne l'utilise jamais.

#### HDFS (Hadoop)

Le **namenode** est le maître : il connaît l'arborescence des fichiers et l'emplacement de chaque bloc. Le **datanode** stocke les blocs, de 128 Mo par défaut [4]. Dans un vrai cluster, chaque bloc est copié sur trois datanodes pour résister aux pannes. Ici il n'y en a qu'un, donc la réplication est fixée à 1 (`dfs.replication=1`, fichier `hadoop/hadoop.env`). Le service `hdfs-init` copie les CSV dans `/ventes`, seulement s'ils manquent ou si leur taille a changé.

#### Justification des choix

| Choix | Raison | Alternative écartée |
|---|---|---|
| Docker Compose | Un seul fichier décrit plusieurs services, leur réseau et leurs volumes ; adapté à une seule machine | Kubernetes : conçu pour plusieurs machines, trop lourd pour un PC et pour la durée du projet |
| Conteneurs plutôt que machines virtuelles | Démarrage en quelques secondes, peu de mémoire, images officielles prêtes à l'emploi | Une VM par service : plusieurs Go de RAM chacune |
| Images officielles (`mysql`, `apache/spark`, `apache/hadoop`, `grafana`) | Maintenues par les éditeurs, versions figées (`3.5.3`, `3.4.1`…) pour la reproductibilité | Images non officielles ou étiquette `latest`, qui change sans prévenir |
| Profils (`job`, `claude`, `hdfs`) | Ne lancer que ce qui sert : Spark et Claude sont ponctuels, HDFS est optionnel | Tout démarrer en permanence : consomme de la RAM pour rien |
| *Healthchecks* et `depends_on: service_healthy` | Spark, Grafana et Claude attendent que MySQL accepte les connexions ; `hdfs-init` attend que le datanode soit inscrit | Simple ordre de démarrage, qui ne garantit pas que le service est prêt |
| `restart: unless-stopped` sur les services permanents | Un service qui s'arrête de façon inattendue redémarre seul (§ 1.5, test 4) | Politique par défaut `no` : le service reste arrêté |
| Port MySQL `3307:3306` | Évite le conflit avec un MySQL déjà installé sur le PC ; à l'intérieur du réseau, on garde 3306 | Port 3306 : erreur « port already allocated » |
| HDFS en profil optionnel | Le parcours de base du groupe reste simple ; HDFS s'ajoute sans rien casser | HDFS obligatoire : plus de RAM et deux conteneurs de plus pour chacun |

#### Étapes de mise en œuvre

1. Copier `.env.example` en `.env` et choisir ses mots de passe.
2. `docker compose up -d mysql grafana` : démarrage des services permanents.
3. `docker compose run --rm spark` : nettoyage et analyses, résultats écrits dans MySQL.
4. Option HDFS : `docker compose --profile hdfs up -d namenode datanode`, puis `docker compose --profile hdfs run --rm hdfs-init`, puis `CSV_PATH=hdfs://namenode:8020/ventes/ventes_maroc_2024.csv` dans `.env` et relance de Spark.
5. Vérification : `docker compose --profile hdfs ps`.

### 1.5 Tests et résultats

Les tests ont été faits le 16/12/2026 sur Docker Desktop (Windows 11), avec le fichier complet de 251 000 lignes.

#### Test 1 — Fonctionnement : état des conteneurs

`docker compose --profile hdfs ps` montre les quatre services permanents en état *Up* : `projet-mysql` (healthy), `projet-grafana`, `projet-namenode` (healthy) et `projet-datanode`.

![docker compose ps](captures/docker_compose_ps.png)

> **Figure 2 — Résultat de `docker compose --profile hdfs ps` : les quatre services permanents sont *Up*, MySQL et le namenode sont *healthy*. Seuls les ports 3000, 3307 et 9870 sont publiés.**

#### Test 2 — Lecture depuis HDFS

Les fichiers sont bien stockés dans HDFS (`hdfs dfs -ls -h /ventes`), et Spark lisant `hdfs://namenode:8020/ventes/ventes_maroc_2024.csv` obtient exactement le même résultat qu'en lecture locale : « Lignes lues : 251000 | doublons supprimés : 1000 | lignes finales : 249960 ».

![Dossier /ventes dans HDFS](captures/hdfs_ventes.png)

> **Figure 3 — Interface du namenode (http://localhost:9870, *Utilities → Browse the file system*) : les fichiers CSV du dossier `/ventes`, avec une réplication de 1 et des blocs de 128 Mo.**

![Datanode en service](captures/hdfs_datanodes.png)

> **Figure 4 — Onglet *Datanodes* : un datanode en service (Hadoop 3.4.1) qui stocke 6 blocs. Les fichiers de moins de 128 Mo occupent un bloc chacun, et le fichier de 234,8 Mo est découpé en deux blocs.**

#### Test 3 — Persistance des données (volumes)

On compte les lignes des tables, on supprime tous les conteneurs et le réseau avec `docker compose --profile hdfs down` (sans `-v`), on recrée tout avec `up`, puis on recompte.

| Mesure | Avant `down` | Après `down` puis `up` |
|---|---|---|
| `ca_mensuel_categorie` | 96 lignes | 96 lignes |
| `ca_par_ville` | 23 lignes | 23 lignes |
| `delai_vs_note` | 12 lignes | 12 lignes |
| `taux_retour_categorie` | 8 lignes | 8 lignes |
| Chiffre d'affaires total | 217 434 213 MAD | 217 434 213 MAD |
| Fichiers dans HDFS `/ventes` | 5 fichiers | 5 fichiers |

Les conteneurs ont été détruits, mais les résultats sont intacts, sans relancer Spark. Les fichiers HDFS copiés le 03/12 étaient d'ailleurs toujours présents treize jours plus tard, malgré un redémarrage de Docker Desktop.

#### Test 4 — Résilience : arrêt inattendu de MySQL

On arrête brutalement le processus du serveur MySQL à l'intérieur du conteneur (`docker exec projet-mysql sh -c 'kill 1'`), ce qui simule un plantage.

| Observation | Résultat |
|---|---|
| État 3 s après la panne | `Up 2 seconds (health: starting)` : Docker a déjà relancé le conteneur |
| Compteur de redémarrages | 0 → 1 |
| Retour à l'état *healthy* | 15 s après la panne |
| Données après redémarrage | 23 villes dans `ca_par_ville`, rien de perdu |

Le test a été refait pour la capture d'écran (figure 5) avec le même comportement : relance immédiate, puis *healthy* après une vingtaine de secondes.

![Redémarrage automatique de MySQL](captures/resilience_mysql.png)

> **Figure 5 — Panne simulée de MySQL : 3 s après l'arrêt du serveur, Docker a déjà relancé le conteneur (`health: starting`), qui redevient *healthy* ; le compteur de redémarrages passe de 1 à 2.**

Sans `restart: unless-stopped` (politique par défaut `no`), le conteneur serait resté arrêté jusqu'à une intervention manuelle. Le *healthcheck* permet en plus de savoir quand le service est réellement prêt, et pas seulement démarré.

#### Test 5 — Sécurité

| Vérification | Résultat |
|---|---|
| `.env` suivi par Git ? | Non : ignoré par la règle `.gitignore:1:.env` ; 0 fichier `.env` dans le dépôt |
| Connexion MySQL avec un mauvais mot de passe | Refusée : `ERROR 1045 (28000): Access denied for user 'projet'` |
| Droits de l'utilisateur `projet` | Uniquement sur la base `ventes` (`GRANT ALL PRIVILEGES ON ventes.*`) ; il ne voit pas les bases système de MySQL : principe du moindre privilège |
| Ports accessibles depuis le PC | Ouverts : 3000 (Grafana), 3307 (MySQL), 9870 (interface HDFS). Fermés : 3306, 8020 (HDFS), 9864 (datanode) ; Spark et Claude n'exposent aucun port |

Seuls les points d'entrée utiles sont publiés : tout le reste ne circule que sur le réseau privé `backend`.

#### Test 6 — Performance : lecture locale ou depuis HDFS

Temps total de `docker compose run --rm spark` sur le fichier complet, mesuré avec `Measure-Command` (démarrage du conteneur, de la JVM et de Spark compris), essais lancés l'un après l'autre :

| Source | Essai 1 | Essai 2 | Lignes finales |
|---|---|---|---|
| Fichier local `/data` | 88,7 s | 58,6 s | 249 960 |
| HDFS `hdfs://namenode:8020` | 55,4 s | 52,8 s | 249 960 |

Les quatre essais donnent exactement le même résultat. Hormis le premier essai, plus lent car lancé « à froid » (caches du système et de Docker vides), les temps sont du même ordre (53 à 59 s) : passer par HDFS n'ajoute pas de coût mesurable. L'écart entre essais d'une même source montre que la durée dépend surtout des coûts fixes (démarrage du conteneur et de Spark, téléchargement du pilote MySQL à chaque lancement) et de l'état de la machine, pas de la source des données. Sur un fichier de 30 Mo, plus petit qu'un seul bloc HDFS (128 Mo), HDFS ne peut pas non plus être plus rapide : son intérêt est la répartition et la réplication de très gros fichiers sur plusieurs nœuds, ce que notre installation à un seul datanode ne permet pas de mesurer.

### 1.6 Difficultés rencontrées et solutions

**Difficultés rencontrées pendant la réalisation et les tests**

| Difficulté | Cause | Solution |
|---|---|---|
| Accents illisibles dans les commentaires de `docker-compose.yml` (« donnÃ©es ») | Texte UTF-8 encodé deux fois lors d'un enregistrement | Fichier réenregistré en UTF-8 |
| Une première version de HDFS (images `bde2020`, port 9000) aurait été incompatible avec les volumes HDFS déjà créés sur le PC (détecté avant le premier lancement) | Les deux images ne rangent pas les données au même endroit | Utilisation de l'image officielle `apache/hadoop:3.4.1`, la même que celle déjà testée, et du port RPC 8020 |
| `hdfs dfs -ls /ventes` renvoyait « No FileSystem for scheme C » | Git Bash transforme les chemins commençant par `/` en chemins Windows (`C:/Program Files/Git/ventes`) | Lancer les commandes depuis PowerShell, ou préfixer par `MSYS_NO_PATHCONV=1` |
| Le test de performance lancé depuis Git Bash ne trouvait pas le fichier (`CSV_PATH=/data/...` vide) | Même conversion de chemin appliquée à la variable d'environnement | Mesures refaites dans PowerShell avec `Measure-Command`, comme pour le test de montée en charge |
| Simuler une panne de MySQL : `pidof` et `kill` absents de l'image | Image MySQL minimale | Commande `kill` du shell intégré : `docker exec projet-mysql sh -c 'kill 1'` |
| Sans politique de redémarrage, un MySQL arrêté serait resté arrêté | Politique par défaut de Docker : `no` | Ajout de `restart: unless-stopped` aux services permanents, puis vérification (test 4) |

**Précautions prises dès la conception** (problèmes connus, évités avant de se produire)

| Risque | Précaution |
|---|---|
| Conflit avec un MySQL déjà installé sur un PC du groupe (port 3306) | Port publié `3307:3306` |
| Spark ou Grafana qui démarrent avant que MySQL accepte les connexions | *Healthcheck* sur MySQL et `depends_on: condition: service_healthy` |
| Datanode refusé par le namenode, faute de DNS inverse entre conteneurs | `dfs.namenode.datanode.registration.ip-hostname-check=false` dans `hadoop/hadoop.env` |
| Copie vers HDFS lancée avant l'inscription du datanode | *Healthcheck* du namenode qui attend « Live datanodes (1) » et la sortie du *safe mode* |

### 1.7 Analyse critique

#### Où est le cloud computing dans ce projet ?

Le projet tourne sur nos PC, mais il applique les principes du cloud : services virtualisés dans des conteneurs, infrastructure décrite en code, ressources lancées à la demande, stockage distribué. Surtout, le même `docker-compose.yml` peut être lancé sans modification sur une machine virtuelle louée chez un fournisseur (Azure, AWS, Google Cloud, OVH) : il suffit d'y installer Docker. Chaque conteneur a aussi un équivalent managé chez les fournisseurs :

| Notre conteneur | Équivalent dans le cloud | Modèle |
|---|---|---|
| Machine qui exécute Docker | Machine virtuelle (Amazon EC2, Azure VM) | IaaS |
| `mysql` | Base managée (Amazon RDS, Azure Database for MySQL) | PaaS |
| `spark` + `namenode` / `datanode` | Cluster Big Data managé (Amazon EMR, Google Dataproc, Azure HDInsight) | PaaS |
| `grafana` | Grafana Cloud | SaaS |
| API Claude | Modèle d'IA hébergé par Anthropic, appelé par Internet | SaaS |

L'API Claude est la partie réellement exécutée dans le cloud : le résumé est calculé sur les serveurs d'Anthropic, et seuls les jetons utilisés sont facturés.

#### Avantages

- **Reproductible** : le même fichier donne le même résultat (249 960 lignes) sur le PC d'Ismail (section Traitement des données) et sur celui d'Assil.
- **Rapide à installer** : Docker Desktop, Git et trois commandes ; aucun logiciel installé directement sur le PC.
- **Données protégées** par les volumes (test 3) et **redémarrage automatique** en cas de panne (test 4).
- **Secrets hors du code**, ports limités au strict nécessaire, utilisateur MySQL aux droits restreints (test 5).
- **Portable** vers une VM cloud sans réécriture.

#### Limites

- **Une seule machine** : si le PC tombe, tout tombe. Ce n'est pas de la haute disponibilité.
- **HDFS sans réplication** : un seul datanode, donc un bloc perdu est perdu. HDFS est ici démonstratif et n'apporte pas de gain de performance sur 30 Mo.
- **Spark en mode local** : il utilise les cœurs d'une seule machine, sans cluster de nœuds de calcul.
- **Pas d'élasticité** : le nombre de conteneurs ne s'adapte pas à la charge.
- **Sécurité perfectible** : les ports sont publiés sur toutes les interfaces (`0.0.0.0`), donc accessibles depuis le réseau local ; l'interface HDFS (9870) n'a pas d'authentification ; les mots de passe de `.env.example` sont réutilisés si on oublie de les changer ; les échanges internes ne sont pas chiffrés.

#### Perspectives d'amélioration

1. Publier les ports seulement en local (`127.0.0.1:3000:3000`) ou derrière un proxy HTTPS.
2. Remplacer `.env` par un gestionnaire de secrets (Docker secrets, Azure Key Vault, AWS Secrets Manager).
3. Ajouter deux datanodes et passer la réplication à 3, puis un cluster Spark (un maître, plusieurs exécuteurs).
4. Déployer sur une VM cloud, puis sur Kubernetes pour l'élasticité et la haute disponibilité.
5. Remplacer MySQL et HDFS par des services managés (Amazon RDS, Amazon S3) pour déléguer sauvegardes et réplication au fournisseur.

### 1.8 Références

[1] P. Mell et T. Grance, *The NIST Definition of Cloud Computing*, NIST Special Publication 800-145, 2011. https://doi.org/10.6028/NIST.SP.800-145

[2] Docker, *Docker overview*, documentation officielle. https://docs.docker.com/get-started/docker-overview/

[3] Docker, *Docker Compose* (services, réseaux, volumes, profils, `depends_on`, politiques de redémarrage). https://docs.docker.com/compose/

[4] Apache Software Foundation, *HDFS Architecture*, documentation Hadoop 3.4.1. https://hadoop.apache.org/docs/r3.4.1/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html

[5] A. Wiggins, *The Twelve-Factor App*, section III « Config ». https://12factor.net/config

[6] Apache Software Foundation, *Spark SQL : JDBC To Other Databases*, documentation Spark 3.5.3. https://spark.apache.org/docs/3.5.3/sql-data-sources-jdbc.html
