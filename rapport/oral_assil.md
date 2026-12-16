# Oral — partie Assil : Infrastructure cloud (≈ 3 min 30 sur 15 min)

## Diapositives proposées (3)

**Diapo 1 — Architecture** (1 min)
- Le schéma `schema_architecture.png`, en plein écran.
- À dire : « Toute la plateforme tient dans un seul fichier, `docker-compose.yml`. Sept services, un réseau privé, quatre volumes. Spark et Claude sont lancés à la demande, MySQL et Grafana restent allumés, HDFS est optionnel. »

**Diapo 2 — Choix techniques** (1 min)
- Docker Compose plutôt que des VM ou Kubernetes : léger, un seul fichier, adapté à une machine.
- Réseau `backend` : les conteneurs se parlent par leur nom (`mysql:3306`), seuls 3000, 3307 et 9870 sont publiés.
- `.env` hors GitHub : les secrets ne sont jamais dans le code.
- Volumes : les données survivent à la suppression des conteneurs.
- `restart: unless-stopped` + *healthchecks* : redémarrage automatique.

**Diapo 3 — Tests et cloud** (1 min 30, avec la démo)
- Tableau des tests : persistance (96 / 23 / 12 / 8 lignes avant et après), résilience (healthy en 15 s), sécurité (accès refusé, ports fermés), lecture HDFS (249 960 lignes).
- Tableau IaaS / PaaS / SaaS : « Où est le cloud ? »

## Démonstration (à lancer dans PowerShell, dans le dossier du projet)

Avant l'oral : Docker Desktop démarré, puis `docker compose --profile hdfs up -d mysql grafana namenode datanode`.

1. État de la plateforme :
   ```powershell
   docker compose --profile hdfs ps
   ```
2. Fichiers dans HDFS (ou montrer http://localhost:9870 → *Utilities → Browse the file system* → `/ventes`) :
   ```powershell
   docker exec projet-namenode hdfs dfs -ls -h /ventes
   ```
3. Résilience : on « plante » MySQL et Docker le relance seul :
   ```powershell
   docker exec projet-mysql sh -c 'kill 1'; Start-Sleep 3; docker ps --filter name=projet-mysql
   ```
   On voit `Up 2 seconds (health: starting)`, puis `healthy` après une quinzaine de secondes.
4. Persistance (si le temps le permet) : `docker compose --profile hdfs down`, puis `up -d`, puis rouvrir Grafana : les graphiques sont toujours là.

Ne jamais taper `docker compose down -v` pendant la démo.

## Questions probables et réponses courtes

**Où est le cloud computing dans ce projet ?**
Dans les principes et dans la portabilité : services virtualisés en conteneurs, infrastructure décrite en code, ressources à la demande, stockage distribué. Le même fichier se lance tel quel sur une VM Azure ou AWS (IaaS). Chaque conteneur a son équivalent managé : MySQL ↔ Amazon RDS (PaaS), Spark + HDFS ↔ Amazon EMR (PaaS), Grafana ↔ Grafana Cloud (SaaS). Et l'API Claude est un vrai service SaaS distant.

**Quelle différence entre un conteneur et une machine virtuelle ?**
Une VM émule une machine complète avec son propre système d'exploitation (plusieurs Go, démarrage en minutes). Un conteneur partage le noyau de l'hôte et n'isole que les processus, le réseau et les fichiers (quelques Mo à centaines de Mo, démarrage en secondes).

**Pourquoi `.env` n'est pas sur GitHub ?**
Il contient les mots de passe et la clé API payante. Un secret poussé sur Git reste dans l'historique même après suppression. On partage seulement `.env.example`, un modèle.

**Que protègent les volumes ? Que se passe-t-il avec `down -v` ?**
Les données de MySQL, de Grafana et de HDFS. `down` supprime les conteneurs mais garde les volumes (test : 96 / 23 / 12 / 8 lignes retrouvées). `down -v` supprime aussi les volumes : tout est perdu.

**Pourquoi le port 3307 ?**
Pour ne pas entrer en conflit avec un MySQL déjà installé sur le PC. À l'intérieur du réseau Docker, les conteneurs utilisent toujours 3306.

**À quoi sert HDFS si le fichier fait 30 Mo ?**
Ici il est démonstratif : il montre comment le fichier brut serait stocké dans une architecture Big Data. Avec un seul datanode et un fichier plus petit qu'un bloc (128 Mo), il n'apporte ni redondance ni gain de vitesse. Son intérêt apparaît avec plusieurs datanodes et des fichiers de plusieurs Go : répartition des blocs, réplication ×3, calcul au plus près des données.

**Comment Spark trouve-t-il MySQL ou le namenode ?**
Par le DNS interne du réseau Docker : le nom du service (`mysql`, `namenode`) sert d'adresse.

**Quelles sont les limites de votre infrastructure ?**
Une seule machine (pas de haute disponibilité), un seul datanode (pas de réplication), Spark en mode local, pas d'élasticité, ports ouverts sur le réseau local, interface HDFS sans authentification.

**Comment l'améliorer ?**
Déployer sur une VM cloud, puis Kubernetes ; trois datanodes et un cluster Spark ; un gestionnaire de secrets à la place de `.env` ; ports limités à `127.0.0.1` ou derrière HTTPS.
