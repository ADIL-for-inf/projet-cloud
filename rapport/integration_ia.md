## 4. Intégration de l'Intelligence Artificielle

### 4.1 Architecture et fonctionnement du script `resume_claude.py`

La dernière étape du pipeline consiste à transformer les indicateurs stockés dans MySQL en une synthèse décisionnelle rédigée en langage naturel grâce au modèle d'intelligence artificielle **Claude** (Anthropic). Ce traitement est isolé dans un conteneur Docker dédié (`projet-claude`, basé sur `python:3.11-slim`), raccordé au réseau privé `backend` afin de communiquer directement avec la base de données `projet-mysql`.

Le script Python `claude/resume_claude.py` automatise trois opérations successives :
1. **Extraction des indicateurs agrégés :** À l'aide de la bibliothèque `mysql-connector-python`, le script interroge les quatre tables produites par Apache Spark (`ca_mensuel_categorie`, `ca_par_ville`, `delai_vs_note` et `taux_retour_categorie`) pour récupérer le chiffre d'affaires par catégorie, l'évolution mensuelle, le top 10 des villes, l'impact des délais de livraison sur la note client et les taux de retour/annulation.
2. **Construction d'une consigne structurée (prompt engineering) :** Le script assemble ces indicateurs chiffrés dans un modèle de consigne précis demandant à l'IA d'agir comme un analyste business e-commerce et de dégager les tendances clés, les points de vigilance et deux recommandations opérationnelles.
3. **Exécution en mode simulation (`DRY_RUN`) ou via l'API :** Lorsque la variable d'environnement `DRY_RUN="1"` est activée (ou qu'aucune clé `ANTHROPIC_API_KEY` n'est renseignée), le conteneur génère et enregistre la consigne complète dans `/rapport/prompt_claude.txt` sans effectuer d'appel réseau payant. Cette consigne est ensuite soumise dans l'interface conversationnelle `claude.ai` pour produire le résumé exécutif.

> **[Figure 1 — Exécution du conteneur `projet-claude` en mode `DRY_RUN` (`$env:DRY_RUN="1"; docker compose run --rm claude`) et génération de la consigne à partir de MySQL.]**

---

### 4.2 Pourquoi transmettre les résultats agrégés plutôt que les 250 000 lignes brutes ?

Envoyer directement le fichier CSV brut de 251 000 lignes (ou les 249 960 lignes nettoyées) au modèle de langage serait techniquement et économiquement inadapté pour quatre raisons :
* **Limite de la fenêtre de contexte :** Un fichier de 250 000 transactions représente plusieurs dizaines de millions de jetons (tokens), ce qui dépasse la capacité mémoire maximale d'une requête standard.
* **Coût et temps de latence :** La facturation des API d'IA étant proportionnelle au volume de tokens traités, soumettre des centaines de milliers de lignes engendrerait un coût élevé et un temps de réponse très long pour chaque exécution.
* **Fiabilité des calculs mathématiques :** Les grands modèles de langage (LLM) sont des moteurs probabilistes conçus pour le raisonnement sémantique et la rédaction, non pour effectuer des sommes ou des moyennes exactes sur des centaines de milliers d'enregistrements.
* **Séparation des responsabilités dans le pipeline :** Apache Spark et MySQL assurent le calcul déterministe, rapide et exact des agrégats, tandis que Claude intervient uniquement sur quelques dizaines de lignes de synthèse pour produire une interprétation métier claire.

---

### 4.3 Analyse du résumé généré et vérification humaine

Sur l'ensemble des **249 960 ventes synthétiques nettoyées** de l'année 2024, le résumé généré par Claude met en évidence les enseignements suivants :
* **Structure des revenus :** Le chiffre d'affaires global atteint environ **217,4 millions de MAD** (panier moyen d'environ 870 MAD), porté à **61 %** par deux catégories à forte valeur unitaire : l'**Informatique** (73,6 M MAD, 34 %) et l'**Électronique** (59,5 M MAD, 27 %), alors que la **Mode** domine en volume de commandes (43 646 commandes pour 27,1 M MAD).
* **Saisonnalité et répartition géographique :** L'activité progresse fortement jusqu'à un pic en **novembre** (25,5 M MAD, soit +77 % par rapport à janvier), suivi de décembre (22,4 M MAD). Géographiquement, l'axe atlantique concentre l'essentiel de la demande, dominé par **Casablanca** (47 M MAD, soit ~22 % du CA total) devant **Rabat** (24,8 M MAD).
* **Qualité de service et recommandations :** La satisfaction client diminue de façon quasi linéaire avec le délai de livraison (de **4,30/5** à 1 jour jusqu'à **3,66/5** à 5 jours et **2,36/5** à 12 jours, soit environ `-0,16 point` par jour supplémentaire). Environ 22 % des commandes étant livrées en 5 jours ou plus, Claude recommande prioritairement de déployer des stocks avancés dans les hubs régionaux (Rabat, Marrakech, Tanger, Fès) et de renforcer le contrôle qualité avant expédition sur le high-tech.

> **[Figure 2 — Résumé exécutif généré par Claude sur `claude.ai` à partir des indicateurs extraits de MySQL.]**

---

### 4.4 Limites de l'IA et nécessité d'une relecture critique

L'intégration d'un LLM dans une chaîne décisionnelle impose une **relecture humaine systématique** avant toute prise de décision :
* **Risque d'approximation ou d'amalgame chiffré :** Lors de la vérification manuelle du résumé face aux tables MySQL, on observe par exemple que Claude attribue un taux de retour de `4,11 %` à l'ensemble « Informatique et Électronique », alors que `4,11 %` correspond exactement au taux de la catégorie *Informatique* seule (l'*Électronique* ayant un taux légèrement inférieur).
* **Interprétation contextuelle sur des données synthétiques :** Le modèle attribue spontanément le pic de novembre aux opérations de type *Black Friday*. Bien que cette explication soit cohérente en e-commerce réel, les données utilisées dans ce projet sont **synthétiques (simulées)** : l'IA projette des connaissances générales qui ne reflètent pas nécessairement une cause réelle présente dans le jeu de données.

---

### 4.5 Difficultés rencontrées et solutions apportées

| Difficulté rencontrée | Cause identifiée | Solution mise en œuvre |
| :--- | :--- | :--- |
| **Erreur de connexion au démon Docker** (`open //./pipe/dockerDesktopLinuxEngine`) | Le moteur Linux de Docker Desktop n'était pas encore initialisé au lancement du terminal PowerShell. | Démarrage manuel de Docker Desktop, vérification de l'état *Engine running* puis relance de `docker compose up -d mysql grafana`. |
| **Service `claude` introuvable** (`no such service: claude`) | Le dossier `claude/` ne contenait qu'un fichier `.gitkeep` et le service n'était pas encore déclaré dans `docker-compose.yml`. | Création des fichiers `Dockerfile`, `requirements.txt` et `resume_claude.py`, et déclaration du service `claude` (avec `profiles: ["claude"]`) dans `docker-compose.yml`. |
| **Données partielles dans MySQL lors du premier essai** | L'exécution par défaut de Spark avait traité l'échantillon de 1 000 lignes (`994` lignes finales) au lieu du jeu complet. | Relance du conteneur Spark avec `-e CSV_PATH=/data/ventes_maroc_2024.csv` pour charger les `249 960` ventes nettoyées avant d'exécuter `resume_claude.py`. |