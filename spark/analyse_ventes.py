"""Nettoyage et analyse des ventes avec PySpark, résultats écrits dans MySQL."""
import os
from pyspark.sql import SparkSession, functions as F

CSV = os.environ.get("CSV_PATH", "/data/ventes_echantillon_1000.csv")
DRY = os.environ.get("DRY_RUN") == "1"          # DRY_RUN=1 : affiche sans écrire dans MySQL
DB = os.environ.get("MYSQL_DATABASE", "ventes")
URL = f"jdbc:mysql://mysql:3306/{DB}"
PROPS = {"user": os.environ.get("MYSQL_USER", ""), "password": os.environ.get("MYSQL_PASSWORD", ""),
         "driver": "com.mysql.cj.jdbc.Driver"}

spark = SparkSession.builder.appName("analyse_ventes").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

# ---------- 1. Lecture
df = spark.read.csv(CSV, header=True, inferSchema=True)
n0 = df.count()

# ---------- 2. Nettoyage
df = df.dropDuplicates()                                              # doublons
n_dup = n0 - df.count()
df = df.filter(F.col("quantity") > 0)                                 # quantités nulles ou négatives
med = df.groupBy("product").agg(F.percentile_approx("unit_price_mad", 0.5).alias("prix_median"))
df = (df.join(med, "product")
        .filter(F.col("unit_price_mad") <= 10 * F.col("prix_median"))  # prix aberrants
        .drop("prix_median"))
df = df.fillna({"city": "Inconnue"})                                  # villes manquantes
df = df.withColumn("order_date", F.to_date("order_date"))
df = df.withColumn("ca", F.round(F.col("quantity") * F.col("unit_price_mad") * (1 - F.col("discount_pct") / 100), 2))
n1 = df.count()
print(f"Lignes lues : {n0} | doublons supprimés : {n_dup} | lignes finales : {n1}")

livrees = df.filter(F.col("status") == "Livrée")

# ---------- 3. Analyses
ca_mensuel = (livrees.groupBy(F.trunc("order_date", "month").alias("mois"), "category")
              .agg(F.round(F.sum("ca"), 2).alias("chiffre_affaires"), F.count("*").alias("nb_commandes"))
              .orderBy("mois", "category"))

ca_ville = (livrees.groupBy("region", "city")
            .agg(F.round(F.sum("ca"), 2).alias("chiffre_affaires"), F.count("*").alias("nb_commandes"))
            .orderBy(F.desc("chiffre_affaires")))

delai_note = (livrees.filter(F.col("rating").isNotNull())
              .groupBy("delivery_days")
              .agg(F.round(F.avg("rating"), 2).alias("note_moyenne"), F.count("*").alias("nb_commandes"))
              .orderBy("delivery_days"))

taux_statut = (df.groupBy("category")
               .agg(F.round(100 * F.avg((F.col("status") == "Retournée").cast("int")), 2).alias("taux_retour_pct"),
                    F.round(100 * F.avg((F.col("status") == "Annulée").cast("int")), 2).alias("taux_annulation_pct"))
               .orderBy("category"))

resultats = {"ca_mensuel_categorie": ca_mensuel, "ca_par_ville": ca_ville,
             "delai_vs_note": delai_note, "taux_retour_categorie": taux_statut}

# ---------- 4. Sortie
for nom, res in resultats.items():
    if DRY:
        print(f"\n=== {nom} ==="); res.show(8, truncate=False)
    else:
        res.write.jdbc(URL, nom, mode="overwrite", properties=PROPS)
        print(f"Table écrite dans MySQL : {nom}")
spark.stop()
