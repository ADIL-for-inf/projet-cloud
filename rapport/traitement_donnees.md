# Traitement des données avec Spark

## 1. Source des données

Le projet utilise un jeu de données simulé de ventes en ligne au Maroc en 2024, qui ne provient d'aucune entreprise réelle. Il est produit par le script `generer_donnees.py` avec une graine aléatoire fixe (42), ce qui permet de régénérer les mêmes données. Le fichier compte 251 000 lignes et 14 colonnes : commande, client, ville, produit, prix, livraison, note et statut.

## 2. Erreurs volontaires et correction

Des erreurs ont été introduites volontairement afin de reproduire les défauts courants de données réelles.

| Erreur | Nombre | Correction |
|---|---|---|
| Lignes en double | 1 000 | Suppression |
| Quantités nulles ou négatives | 25 | Suppression |
| Prix aberrants (plus de 10 fois le prix médian du produit) | 15 | Suppression |
| Villes manquantes | 2 004 | Remplacement par « Inconnue » |
| Notes manquantes (hors commandes annulées) | 2 342 | Lignes conservées, mais exclues du calcul des notes |

Les ventes sans ville ou sans note sont conservées, car leur montant reste exploitable.

## 3. Calcul du chiffre d'affaires

> Chiffre d'affaires = quantité × prix unitaire × (1 − remise / 100)

Il est exprimé en dirhams et calculé uniquement sur les commandes livrées : les commandes annulées ou retournées ne sont pas comptées.

## 4. Analyses réalisées

Les résultats sont enregistrés dans quatre tables MySQL, destinées aux tableaux de bord Grafana.

1. **Chiffre d'affaires par mois et par catégorie** : il permet de suivre l'activité au cours de l'année.
2. **Chiffre d'affaires par ville** : Casablanca arrive en tête avec environ 47,0 millions de dirhams, devant Rabat (24,8 millions), principalement grâce à un plus grand nombre de commandes.
3. **Note moyenne selon le délai de livraison** : elle passe de 4,30 pour un jour à 3,66 pour cinq jours.
4. **Taux de retour et d'annulation par catégorie** : ils permettent de comparer les catégories entre elles.

Les données étant simulées, ces résultats illustrent le fonctionnement de la plateforme et non la réalité du marché marocain.

## 5. Résultat du nettoyage

Après nettoyage, il reste **249 960 lignes** (251 000 − 1 000 − 25 − 15), soit 99,6 % du fichier initial. Les 1 040 lignes retirées correspondent exactement aux erreurs à supprimer.

## 6. Test de montée en charge

Le même traitement a été exécuté sur un échantillon de 1 000 lignes, puis sur le fichier complet. Avec 251 fois plus de lignes, la durée n'est multipliée que par 1,7 environ, car une grande partie du temps est consacrée au démarrage. Les mesures détaillées figurent dans le [tableau des temps d'exécution](temps_execution.md).
