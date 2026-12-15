# Temps d'exécution du job Spark

| Fichier | Lignes lues | Lignes finales | Temps essai 1 | Temps essai 2 |
|---|---|---|---|---|
| `ventes_echantillon_1000.csv` | 1 000 | 994 | 179,7 s (*) | 31,2 s |
| `ventes_maroc_2024.csv` | 251 000 | 249 960 | 51,1 s | 54,9 s |

(*) Cet essai comprend le téléchargement de l'image Docker de Spark (environ 1 Go), fait une seule fois. Il n'est donc pas retenu pour la comparaison.

Conditions : Spark 3.5.3 en mode local dans un conteneur Docker, 8 cœurs et environ 8 Go de mémoire disponibles pour Docker. Le temps est mesuré avec `Measure-Command` et couvre toute la commande `docker compose run --rm spark`.

## Interprétation

Le fichier complet contient 251 fois plus de lignes que l'échantillon, mais le temps n'est multiplié que par 1,7 environ (53,0 s en moyenne contre 31,2 s). Une grande partie de la durée est en effet un coût fixe, indépendant du volume : le démarrage du conteneur, de la JVM et de Spark, puis le téléchargement du pilote MySQL, qui prend à lui seul environ 16 s à chaque lancement sur le fichier complet. De plus, Spark découpe le fichier en partitions traitées en parallèle sur les cœurs disponibles, ce qui limite le temps ajouté par les lignes supplémentaires.
