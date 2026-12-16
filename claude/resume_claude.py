import os
import mysql.connector


def recuperer_resultats():
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "mysql"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "ventes"),
        user=os.getenv("MYSQL_USER", "projet"),
        password=os.getenv("MYSQL_PASSWORD", ""),
    )
    cursor = conn.cursor(dictionary=True)

    donnees = {}

    cursor.execute(
        """
        SELECT category,
               ROUND(SUM(chiffre_affaires), 2) AS ca_total,
               SUM(nb_commandes) AS commandes
        FROM ca_mensuel_categorie
        GROUP BY category
        ORDER BY ca_total DESC
        """
    )
    donnees["ca_par_categorie"] = cursor.fetchall()

    cursor.execute(
        """
        SELECT DATE_FORMAT(mois, '%Y-%m') AS mois,
               ROUND(SUM(chiffre_affaires), 2) AS ca_mensuel,
               SUM(nb_commandes) AS commandes
        FROM ca_mensuel_categorie
        GROUP BY mois
        ORDER BY mois
        """
    )
    donnees["evolution_mensuelle"] = cursor.fetchall()

    cursor.execute(
        """
        SELECT region, city,
               ROUND(chiffre_affaires, 2) AS chiffre_affaires,
               nb_commandes
        FROM ca_par_ville
        ORDER BY chiffre_affaires DESC
        LIMIT 10
        """
    )
    donnees["top_villes"] = cursor.fetchall()

    cursor.execute(
        """
        SELECT delivery_days, note_moyenne, nb_commandes
        FROM delai_vs_note
        ORDER BY delivery_days
        """
    )
    donnees["delai_vs_note"] = cursor.fetchall()

    cursor.execute(
        """
        SELECT category, taux_retour_pct, taux_annulation_pct
        FROM taux_retour_categorie
        ORDER BY taux_retour_pct DESC
        """
    )
    donnees["taux_retour"] = cursor.fetchall()

    cursor.close()
    conn.close()
    return donnees


def construire_consigne(donnees):
    lignes = [
        "Tu es un analyste business e-commerce. Rédige un résumé exécutif clair en français (3 à 4 paragraphes) à partir des indicateurs agrégés suivants (issus de 249 960 ventes nettoyées au Maroc en 2024) :",
        "\n1. Chiffre d'affaires par catégorie :",
    ]
    for r in donnees["ca_par_categorie"]:
        lignes.append(f"- {r['category']} : {r['ca_total']} MAD ({r['commandes']} commandes)")

    lignes.append("\n2. Évolution mensuelle du chiffre d'affaires :")
    for r in donnees["evolution_mensuelle"]:
        lignes.append(f"- {r['mois']} : {r['ca_mensuel']} MAD ({r['commandes']} commandes)")

    lignes.append("\n3. Top 10 des villes par chiffre d'affaires :")
    for r in donnees["top_villes"]:
        lignes.append(f"- {r['city']} ({r['region']}) : {r['chiffre_affaires']} MAD ({r['nb_commandes']} commandes)")

    lignes.append("\n4. Impact du délai de livraison (jours) sur la note moyenne :")
    for r in donnees["delai_vs_note"]:
        lignes.append(f"- {r['delivery_days']} jour(s) : note {r['note_moyenne']}/5 ({r['nb_commandes']} commandes)")

    lignes.append("\n5. Taux de retour et d'annulation par catégorie :")
    for r in donnees["taux_retour"]:
        lignes.append(f"- {r['category']} : retour {r['taux_retour_pct']}%, annulation {r['taux_annulation_pct']}%")

    lignes.append(
        "\nMets en évidence les tendances principales, le lien entre délai de livraison et satisfaction, les catégories à surveiller et 2 recommandations concrètes."
    )
    return "\n".join(lignes)


def main():
    donnees = recuperer_resultats()
    consigne = construire_consigne(donnees)
    dry_run = os.getenv("DRY_RUN", "0") == "1"
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()

    os.makedirs("/rapport", exist_ok=True)

    if dry_run or not api_key:
        print("=== MODE DRY_RUN : CONSIGNE GÉNÉRÉE POUR CLAUDE ===\n")
        print(consigne)
        print("\n=== FIN DE LA CONSIGNE (à coller sur claude.ai) ===")
        with open("/rapport/prompt_claude.txt", "w", encoding="utf-8") as f:
            f.write(consigne)
        return

    from anthropic import Anthropic

    client = Anthropic(api_key=api_key)
    reponse = client.messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514"),
        max_tokens=1024,
        messages=[{"role": "user", "content": consigne}],
    )
    resume = reponse.content[0].text
    print("=== RÉSUMÉ GÉNÉRÉ PAR CLAUDE ===\n")
    print(resume)
    with open("/rapport/resume_claude.txt", "w", encoding="utf-8") as f:
        f.write(resume)


if __name__ == "__main__":
    main()