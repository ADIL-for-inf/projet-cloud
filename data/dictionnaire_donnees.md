# Jeu de données simulé : ventes e-commerce Maroc 2024

Données **synthétiques** générées par `generer_donnees.py` (graine fixe 42, donc reproductibles). Elles ne proviennent d'aucune entreprise réelle : à indiquer dans le rapport.

Fichier principal : `ventes_maroc_2024.csv` (251 000 lignes, environ 30 Mo, UTF-8). Échantillon de test : `ventes_echantillon_1000.csv`.

| Colonne | Description |
|---|---|
| order_id | Identifiant de la commande (CMD0000001…) |
| order_date | Date de la commande (AAAA-MM-JJ), de janvier à décembre 2024 |
| customer_id | Identifiant du client |
| city | Ville de livraison (14 villes) |
| region | Région administrative |
| category | Catégorie de produit (8 catégories) |
| product | Produit (32 produits) |
| quantity | Quantité commandée |
| unit_price_mad | Prix unitaire en dirhams (MAD) |
| discount_pct | Remise en pourcentage |
| payment_method | Mode de paiement |
| delivery_days | Délai de livraison en jours (vide si annulée) |
| rating | Note client de 1 à 5 (vide si absente ou annulée) |
| status | Livrée, Retournée ou Annulée |

## Saisonnalité intégrée
- Ramadan (11 mars au 9 avril) : plus d'alimentation et de maison.
- Septembre : rentrée, plus de fournitures et d'informatique.
- Fin novembre : Black Friday, avec des remises plus fortes.
- Novembre et décembre : plus d'électronique, d'informatique et de mode.
- Les notes baissent quand le délai de livraison augmente.

## Problèmes volontaires à nettoyer avec Spark
- environ 1 000 lignes en double ;
- environ 2 000 villes manquantes ;
- environ 2 500 notes manquantes (hors commandes annulées) ;
- 25 quantités nulles ou négatives ;
- 15 prix aberrants (multipliés par 50).

## Calcul utile
Chiffre d'affaires = quantity × unit_price_mad × (1 − discount_pct / 100), sur les commandes « Livrée ».
