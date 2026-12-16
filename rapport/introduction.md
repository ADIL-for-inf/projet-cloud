# Introduction et problématique

Le commerce en ligne progresse rapidement au Maroc, et chaque vente laisse une trace : commande, client, ville, produit, prix, délai de livraison, note, statut. Une boutique de taille moyenne accumule ainsi des centaines de milliers de lignes par an. Ces données ont de la valeur (quelles catégories rapportent le plus, quelles villes, quel effet du délai de livraison sur la satisfaction ?), mais à condition de pouvoir les nettoyer, les analyser et les présenter de façon fiable et répétable.

Un tableur atteint vite ses limites sur ce volume, et monter soi-même une infrastructure de traitement (serveurs, base de données, outils d'analyse et de visualisation) coûte cher et prend du temps. Le cloud computing répond à ce problème : il permet d'obtenir à la demande des ressources de calcul, de stockage et des services prêts à l'emploi, et de ne payer que ce qui est utilisé.

**Problématique.** Comment construire, avec des briques open source, une plateforme d'analyse de données reproductible et portable vers le cloud, capable de transformer un fichier brut de 251 000 ventes en indicateurs fiables, en tableau de bord et en synthèse rédigée en langage naturel ?

Le jeu de données utilisé est **synthétique** : il a été généré par un script (graine fixe 42) pour reproduire les caractéristiques et les défauts courants de données réelles, mais il ne provient d'aucune entreprise. Les résultats illustrent donc le fonctionnement de la plateforme, pas la réalité du marché marocain.

# Objectifs du projet

1. **Traiter un volume important de données** : nettoyer 251 000 ventes (doublons, valeurs manquantes ou aberrantes) et calculer quatre analyses avec Apache Spark.
2. **Stocker les données de façon adaptée** : le fichier brut dans un système de fichiers distribué (HDFS), les résultats agrégés dans une base relationnelle (MySQL).
3. **Restituer les résultats** : un tableau de bord Grafana lisible par un décideur, et un résumé rédigé automatiquement par un modèle d'IA (Claude).
4. **Appliquer les principes du cloud** : services conteneurisés, infrastructure décrite en code, ressources à la demande, secrets séparés du code, persistance et redémarrage automatique.
5. **Évaluer la solution** : vérifier le résultat (249 960 lignes après nettoyage), mesurer les temps de calcul et tester la persistance, la résilience et la sécurité.

# Concepts et technologies utilisés

## Concepts

| Concept | Définition courte | Place dans le projet |
|---|---|---|
| Cloud computing | Accès à la demande, par le réseau, à des ressources informatiques partagées, fournies et libérées rapidement [1] | Plateforme portable vers une VM cloud ; API Claude consommée comme service |
| IaaS, PaaS, SaaS | Location d'infrastructure, de plateforme ou de logiciel complet | Chaque conteneur a un équivalent managé (VM, base managée, cluster Spark, Grafana Cloud) |
| Conteneurisation | Isolation d'une application et de ses dépendances dans un conteneur léger qui partage le noyau de l'hôte [2] | Chaque composant tourne dans son conteneur Docker |
| Infrastructure as Code | Décrire l'infrastructure dans des fichiers texte versionnés | `docker-compose.yml` décrit toute la plateforme |
| Big Data | Données dont le volume, la variété ou la vitesse dépassent les outils classiques | 251 000 lignes ; test de montée en charge entre 1 000 et 251 000 lignes |
| Traitement distribué | Découper un calcul en tâches exécutées en parallèle | Spark répartit le fichier en partitions traitées sur plusieurs cœurs |
| Stockage distribué | Découper les fichiers en blocs répartis et répliqués sur plusieurs nœuds | HDFS : namenode et datanode |
| Informatique décisionnelle | Transformer des données en indicateurs pour la décision | Tableau de bord Grafana |
| IA générative en service | Modèle de langage hébergé, appelé par une API | Résumé des résultats par Claude |

## Technologies

| Technologie | Version | Rôle |
|---|---|---|
| Docker et Docker Compose | Docker Desktop | Conteneurs, réseau privé, volumes ; lancement de toute la plateforme |
| Apache Spark (PySpark) | 3.5.3 | Nettoyage et analyses du fichier de ventes |
| Apache Hadoop HDFS | 3.4.1 | Stockage distribué du fichier brut (optionnel) |
| MySQL | 8.0 | Stockage des 4 tables de résultats |
| Grafana | 11.3.0 | Tableau de bord |
| API Claude (Anthropic) | — | Résumé des résultats en langage naturel |
| Python | 3.11 | Scripts Spark, Claude et génération des données |
| Git et GitHub | — | Partage du code et travail en groupe |

# Conception et architecture de la solution

La plateforme suit un parcours en cinq étapes : **CSV → (HDFS) → Spark → MySQL → Grafana et Claude**.

1. Le fichier brut de 251 000 ventes est stocké sur le disque ou dans HDFS.
2. Spark le lit, le nettoie et calcule quatre analyses : chiffre d'affaires par mois et catégorie, par ville, note selon le délai de livraison, taux de retour et d'annulation.
3. Les résultats, quelques dizaines de lignes, sont écrits dans MySQL.
4. Grafana lit ces tables pour afficher le tableau de bord.
5. Un script lit les mêmes tables et demande à Claude un résumé pour la direction.

![Schéma d'architecture](schema_architecture.png)

> **Figure 0 — Architecture globale de la plateforme (détaillée dans la partie 1, Infrastructure cloud).**

Le principe clé est de **réduire le volume à chaque étape** : Spark traite les 251 000 lignes, mais Grafana et Claude ne reçoivent que les résultats agrégés. C'est plus rapide, moins coûteux et plus fiable.

## Organisation du travail

Chaque membre a refait le projet complet sur son PC, puis a pris en charge une partie, qu'il présente à l'oral et qu'il a rédigée dans ce rapport.

| Membre | Partie | Section du rapport |
|---|---|---|
| Assil | Infrastructure Docker, HDFS, tests de l'infrastructure | 1. Infrastructure cloud |
| Ismail | Données et analyse Spark, montée en charge | 2. Traitement des données |
| Adil | Tableau de bord Grafana, coordination | 3. Visualisation |
| Youssef | Script Claude, assemblage du rapport | 4. Intégration de l'IA |

# Réalisation, tests et résultats
