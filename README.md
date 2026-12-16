# Plateforme d'analyse de données dans le cloud

Pipeline Big Data conteneurisé : **données CSV → Spark (nettoyage et analyse) → MySQL → Grafana**, puis résumé automatique avec l'API Claude.
Projet de Cloud Computing, Master IGOV.

## Contenu du dépôt

| Dossier ou fichier | Rôle |
|---|---|
| `docker-compose.yml` | Décrit toute l'infrastructure (MySQL, Spark, Grafana, Claude, HDFS en option) |
| `hadoop/hadoop.env` | Configuration de HDFS (namenode, datanode, réplication) |
| `.env.example` | Modèle des mots de passe à copier en `.env` |
| `data/` | Jeu de données simulé (250 000 ventes) et son dictionnaire |
| `spark/analyse_ventes.py` | Nettoyage et 4 analyses avec PySpark |
| `grafana/provisioning/` | Connexion automatique de Grafana à MySQL |
| `claude/` | Script d'appel à l'API Claude (à écrire) |
| `rapport/` | Captures d'écran et texte du rapport |

## Prérequis
- Docker Desktop installé et démarré, avec au moins 4 Go de RAM alloués.
- Git.

## Démarrage

1. Copier `.env.example` en `.env`, puis choisir ses mots de passe (le fichier `.env` n'est jamais envoyé sur Git).
2. Lancer MySQL et Grafana :
   ```
   docker compose up -d mysql grafana
   ```
3. Lancer l'analyse Spark sur l'échantillon de 1 000 lignes (le premier lancement télécharge le pilote MySQL, ce qui prend quelques minutes) :
   ```
   docker compose run --rm spark
   ```
4. Pour analyser le fichier complet, ajouter dans `.env` la ligne :
   ```
   CSV_PATH=/data/ventes_maroc_2024.csv
   ```
   puis relancer l'étape 3.
5. Ouvrir Grafana sur http://localhost:3000 (utilisateur `admin`, mot de passe `GRAFANA_ADMIN_PASSWORD` du fichier `.env`). La source de données **MySQL-Ventes** est déjà configurée.
6. Arrêter : `docker compose down` (les données MySQL sont conservées dans un volume).

## Stockage HDFS (optionnel, profil `hdfs`)
HDFS (Hadoop 3.4.1) stocke les fichiers CSV de façon distribuée : le **namenode** garde l'index des fichiers et des blocs, le **datanode** stocke les blocs. Il y a un seul datanode, donc une seule copie de chaque bloc (`dfs.replication=1`).

1. Démarrer HDFS (interface web sur http://localhost:9870) :
   ```
   docker compose --profile hdfs up -d namenode datanode
   ```
2. Copier les CSV de `data/` dans le dossier HDFS `/ventes` (seulement les fichiers nouveaux ou modifiés) :
   ```
   docker compose --profile hdfs run --rm hdfs-init
   ```
3. Dans `.env`, remplacer la ligne `CSV_PATH` par :
   ```
   CSV_PATH=hdfs://namenode:8020/ventes/ventes_maroc_2024.csv
   ```
   puis lancer Spark comme d'habitude : `docker compose run --rm spark`. Le résultat est le même qu'en lecture locale (« lignes finales : 249960 »).

Commandes utiles :
```
docker exec projet-namenode hdfs dfs -ls /ventes                 # lister les fichiers
docker exec projet-namenode hdfs fsck /ventes -files -blocks     # état des blocs
docker compose --profile hdfs ps                                 # état de tous les conteneurs
```

## Tables produites par Spark (dans la base `ventes`)

| Table | Contenu |
|---|---|
| `ca_mensuel_categorie` | Chiffre d'affaires et nombre de commandes par mois et par catégorie |
| `ca_par_ville` | Chiffre d'affaires par région et par ville |
| `delai_vs_note` | Note moyenne selon le délai de livraison |
| `taux_retour_categorie` | Taux de retour et d'annulation par catégorie |

## Nettoyage appliqué
Suppression des doublons, des quantités nulles ou négatives et des prix aberrants (plus de 10 fois le prix médian du produit) ; villes manquantes remplacées par « Inconnue ». Le chiffre d'affaires est calculé sur les commandes livrées.

## Tableaux de bord Grafana à créer
Dans Grafana : Dashboards → New → Add visualization, source **MySQL-Ventes**. Exemples de requêtes :

```sql
-- Chiffre d'affaires mensuel (graphique en courbes)
SELECT mois AS time, SUM(chiffre_affaires) AS ca
FROM ca_mensuel_categorie GROUP BY mois ORDER BY mois;

-- Chiffre d'affaires par ville (histogramme)
SELECT city, chiffre_affaires FROM ca_par_ville ORDER BY chiffre_affaires DESC;

-- Note moyenne selon le délai de livraison
SELECT delivery_days, note_moyenne FROM delai_vs_note ORDER BY delivery_days;
```

## Bonnes pratiques appliquées
- Infrastructure décrite en code, relançable avec une commande.
- Mots de passe et clé API dans `.env`, jamais dans le code ni sur Git.
- Réseau Docker dédié et volumes pour la persistance des données.
- Données simulées : voir `data/dictionnaire_donnees.md`.

## Rapport et présentation
- `rapport/Rapport_projet_cloud.docx` : rapport complet, assemblé à partir des sections Markdown de `rapport/` (introduction, parties 1 à 4, conclusion).
- `rapport/Presentation_projet_cloud.pptx` : présentation orale (13 diapositives, 15 minutes, orateur indiqué sur chaque diapositive).

Après avoir modifié une section `.md`, regénérer le rapport (Node.js requis), puis l'ouvrir dans Word et appuyer sur F9 pour mettre à jour le sommaire :
```
cd rapport/outils
npm install
node construire_rapport.js
```
La section Visualisation est lue dans `rapport/visualisation.md` : tant que ce fichier n'existe pas, le rapport affiche un encadré « à fournir ».

## Répartition du travail

| Membre | Partie |
|---|---|
| 1 | Infrastructure : Docker Compose, réseaux, volumes (puis HDFS) |
| 2 | Données : chargement, nettoyage |
| 3 | Analyse Spark : questions d'analyse, montée en charge |
| 4 | Grafana, intégration de l'API Claude, rapport |

## Prochaines étapes
- [x] Ajouter HDFS (Hadoop) comme source de stockage (profil `hdfs`)
- [ ] Construire les tableaux de bord Grafana
- [ ] Écrire `claude/resume_claude.py` : envoyer les résultats à l'API Claude pour obtenir un résumé
- [ ] Test de montée en charge (fichier à 2 millions de lignes)
- [ ] Rapport et présentation
