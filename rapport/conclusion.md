# Difficultés rencontrées et limites

Les difficultés propres à chaque partie sont détaillées dans les sections correspondantes (1.6, 4.5). Les plus importantes, à l'échelle du groupe :

| Difficulté | Solution retenue |
|---|---|
| Faire tourner le même projet sur quatre PC différents | Tout est décrit dans `docker-compose.yml` ; chacun crée son `.env` à partir de `.env.example` |
| Docker Desktop pas encore démarré au lancement des commandes | Attendre l'état *Engine running* avant `docker compose up` |
| Premier essai sur l'échantillon de 1 000 lignes au lieu du fichier complet | Variable `CSV_PATH` dans `.env` pour choisir le fichier |
| Coût de l'API Claude | Mode `DRY_RUN` : la consigne est générée sans appel payant, puis soumise dans une conversation Claude |
| Différences d'environnement Windows (Git Bash, encodage) | Commandes documentées pour PowerShell ; fichiers en UTF-8 |

**Limites de la solution**

- **Une seule machine** : la plateforme n'a ni haute disponibilité ni élasticité ; si le PC s'arrête, tout s'arrête.
- **Spark en mode local et un seul datanode HDFS** : le calcul et le stockage ne sont pas réellement répartis sur plusieurs nœuds, et les blocs HDFS ne sont pas répliqués.
- **Données synthétiques** : les tendances observées (pic de novembre, poids de Casablanca) sont produites par le générateur et ne décrivent pas le marché réel.
- **Traitement par lots** : les analyses sont recalculées à la demande, pas en temps réel.
- **Relecture humaine indispensable** : le résumé de Claude peut approximer ou mal attribuer un chiffre (exemple du taux de retour en 4.4).
- **Sécurité de démonstration** : ports ouverts sur le réseau local, interface HDFS sans authentification, secrets dans un fichier `.env` plutôt que dans un coffre-fort de secrets.

# Conclusion et perspectives

Ce projet a permis de construire une plateforme complète d'analyse de données, conteneurisée et reproductible. Un fichier brut de 251 000 ventes est nettoyé par Spark (249 960 lignes conservées), stocké si on le souhaite dans HDFS, transformé en quatre tables d'indicateurs dans MySQL, puis présenté dans Grafana et résumé en langage naturel par Claude. L'ensemble se lance avec quelques commandes sur n'importe quel poste équipé de Docker, et donne le même résultat d'une machine à l'autre.

Les tests confirment le fonctionnement attendu :

- le traitement du fichier complet prend environ une minute, dont une grande part de coûts fixes de démarrage, et ne coûte que 1,7 fois plus de temps que l'échantillon de 1 000 lignes ;
- les données survivent à la suppression des conteneurs grâce aux volumes, et MySQL redémarre seul après une panne ;
- les secrets restent hors du dépôt et seuls les ports utiles sont publiés.

Côté métier, la plateforme fait ressortir un chiffre d'affaires d'environ 217,4 millions de dirhams, porté surtout par l'informatique et l'électronique, un pic d'activité en novembre, la place dominante de Casablanca, et une baisse nette de la satisfaction quand le délai de livraison s'allonge (de 4,30 à 3,66 sur 5 entre un et cinq jours).

Au-delà des outils, ce projet montre l'intérêt des principes du cloud : décrire l'infrastructure en code, séparer le calcul, le stockage et la présentation, ne lancer les ressources qu'au besoin, et ne confier à chaque composant que le volume de données qui lui est utile.

**Perspectives**

1. **Déployer sur un vrai cloud** : le même `docker-compose.yml` sur une machine virtuelle (Azure, AWS, Google Cloud), puis sur Kubernetes pour l'élasticité.
2. **Passer à un vrai cluster** : plusieurs datanodes avec réplication ×3 et un cluster Spark (un maître, plusieurs exécuteurs), ou des services managés (Amazon EMR, Google Dataproc, Amazon S3, Amazon RDS).
3. **Traiter des données en continu** : ingestion des ventes en temps réel (Kafka, Spark Structured Streaming) et tableau de bord mis à jour automatiquement.
4. **Renforcer la sécurité** : gestionnaire de secrets, HTTPS, ports limités au poste local, authentification sur toutes les interfaces.
5. **Automatiser** : intégration continue (GitHub Actions) pour vérifier à chaque modification que le pipeline produit toujours 249 960 lignes.

# Références bibliographiques et documentaires

[1] P. Mell et T. Grance, *The NIST Definition of Cloud Computing*, NIST Special Publication 800-145, 2011. https://doi.org/10.6028/NIST.SP.800-145

[2] Docker, *Docker overview*, documentation officielle. https://docs.docker.com/get-started/docker-overview/

[3] Docker, *Docker Compose*, documentation officielle. https://docs.docker.com/compose/

[4] Apache Software Foundation, *HDFS Architecture*, documentation Hadoop 3.4.1. https://hadoop.apache.org/docs/r3.4.1/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html

[5] A. Wiggins, *The Twelve-Factor App*, section III « Config ». https://12factor.net/config

[6] Apache Software Foundation, *Spark SQL, DataFrames and Datasets Guide* et *JDBC To Other Databases*, documentation Spark 3.5.3. https://spark.apache.org/docs/3.5.3/sql-programming-guide.html

[7] M. Zaharia *et al.*, « Apache Spark: A Unified Engine for Big Data Processing », *Communications of the ACM*, vol. 59, n° 11, 2016, p. 56-65. https://doi.org/10.1145/2934664

[8] Oracle, *MySQL 8.0 Reference Manual*. https://dev.mysql.com/doc/refman/8.0/en/

[9] Grafana Labs, *Grafana documentation* (sources de données MySQL, *provisioning*). https://grafana.com/docs/grafana/latest/

[10] Anthropic, *Claude API documentation*. https://docs.anthropic.com/

[11] K. Shvachko, H. Kuang, S. Radia et R. Chansler, « The Hadoop Distributed File System », *IEEE 26th Symposium on Mass Storage Systems and Technologies (MSST)*, 2010. https://doi.org/10.1109/MSST.2010.5496972
