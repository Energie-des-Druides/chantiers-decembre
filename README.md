# Kit de départ : session 2

Le tronc commun des trois équipes. Il fonctionne déjà : vous partez de là et vous construisez votre mission dessus.

```
API ──► ingestion/ingerer.py ──► DuckDB (raw.*) ──► dbt (staging.*, marts.*) ──► votre modèle (MLflow) ──► votre service (Docker)
```

| Brique | Outil | Dans le kit |
|---|---|---|
| Données | DuckDB + dbt | ingestion de toute l'API ; tickets, clients, agents et jeu de test nettoyés et testés |
| Modèle | scikit-learn + MLflow | `druides.py` : lire DuckDB, configurer MLflow, promouvoir un modèle |
| Service | FastAPI dans Docker | `lancer_service.sh` |
| LLM | OpenRouter (ou Ollama) | client compatible OpenAI, configuré dans `.env` |

## 1. Installer (une fois par VPS)

```bash
cd ~/druides
curl -LsSf https://astral.sh/uv/install.sh | sh          # si uv n'est pas installé
uv venv --python 3.12 .venv                              # le kit exige Python 3.12
. .venv/bin/activate
uv pip install -r requirements.txt
echo $PWD > .venv/lib/python3.12/site-packages/druides.pth   # « import druides » marche depuis n'importe quel script
cp .env.exemple .env        # puis compléter : jeton de l'équipe, clé OpenRouter
```

Les versions sont figées dans `requirements.txt` : ne les changez pas sans raison, un modèle enregistré avec une version de scikit-learn se recharge mal avec une autre. `dbt --version` annonce une mise à jour : ignorez-la.

**À chaque nouveau terminal** : `. .venv/bin/activate && set -a && . ./.env && set +a`

## 2. Récupérer les données

```bash
python ingestion/ingerer.py          # 8 minutes environ la première fois, quelques secondes ensuite
```

Chaque ressource arrive dans `raw.<ressource>` : le JSON tel quel, une ligne par réception. L'ingestion est incrémentale (`modifie_depuis`) et respecte la limite de débit.

**Une seule ingestion par équipe** : la limite de 40 requêtes par minute est partagée par tous ceux qui utilisent le même jeton.

## 3. Nettoyer et tester avec dbt

```bash
dbt build --project-dir dbt --profiles-dir dbt     # modèles + tests
dbt docs generate --project-dir dbt --profiles-dir dbt && dbt docs serve --project-dir dbt --profiles-dir dbt --port 8080
```

`dbt docs` montre la lignée : de quelle table brute vient chaque colonne.

Déjà fait dans `dbt/models/staging/` : `stg_tickets`, `stg_clients`, `stg_agents`, `stg_jeu_de_test`. Lisez `stg_tickets.sql` : chaque correction y est commentée.

À vous : la table de staging de votre nouvelle ressource (`paiements`, `echanges` ou `base_connaissances`), ses tests, puis vos tables `marts/` pour la mission.

Un test en échec (`ERROR`) bloque la suite de la chaîne, un avertissement (`WARN`) la laisse passer. Choisissez pour chaque test.

**DuckDB n'accepte qu'un seul écrivain** : pendant une ingestion ou un `dbt build`, personne d'autre ne peut ouvrir la base. Pour explorer, ouvrez-la en lecture seule : `duckdb -readonly data/druides.duckdb`, ou `lire()` en Python.

## 4. Entraîner et suivre avec MLflow

Partez du squelette : `cp modele/squelette_entrainer.py modele/entrainer.py`, puis complétez les « À FAIRE » (table, cible, colonnes, une deuxième approche, votre métrique). Il enregistre déjà chaque essai dans MLflow.

Ce qu'il fait, en résumé :

```python
from druides import lire, mlflow_pret
df = lire("select * from marts.ma_table")
mlflow = mlflow_pret("mon-equipe")
with mlflow.start_run(run_name="essai-1"):
    ...
    mlflow.log_metrics({"f1_macro": f1})
    mlflow.sklearn.log_model(modele, artifact_path="modele", registered_model_name="mon-modele")
```

```bash
mlflow ui --backend-store-uri sqlite:///mlflow/mlflow.db --port 5000
```

Depuis votre ordinateur : `ssh -L 5000:localhost:5000 <utilisateur>@<VPS>`, puis `http://localhost:5000`. Jamais `--host 0.0.0.0` : MLflow n'a pas de mot de passe.

Chaque essai devient un run (paramètres, scores, fichiers), et chaque modèle enregistré une nouvelle version. `promouvoir("mon-modele", "f1_macro", "service/modeles/mon-modele.joblib")` donne l'alias `champion` à la meilleure version, et l'exporte pour le service.

## 5. Servir avec Docker

Votre service FastAPI va dans `service/`, avec `app.py`, `requirements.txt` et un `Dockerfile`.

```bash
./lancer_service.sh            # construit l'image, relance le conteneur, vérifie /sante
docker logs -f druides-service
```

Le service ne lit pas DuckDB, qui n'accepte qu'un seul écrivain : il lit les fichiers exportés dans `service/modeles/` et `service/donnees/`, montés dans le conteneur. Après une promotion, relancez `./lancer_service.sh`.

Exposez une route `/stats` : c'est votre supervision (volumes, latence, version du modèle, jetons et coût du LLM).

## 6. Automatiser

Un script `tourner.sh` enchaîne ingestion, `dbt build` et votre traitement. Lancez-le avec cron :

```
*/10 * * * * cd ~/druides && flock -n /tmp/druides.lock ./tourner.sh >> logs/chaine.log 2>&1
```

`flock` empêche deux passages de se chevaucher.

## Rôles

| Rôle | Ce qu'il livre |
|---|---|
| Données | staging de la nouvelle ressource, tests dbt, tables `marts/`, `dbt docs` |
| Modèle | au moins deux approches comparées dans MLflow, la métrique de décision justifiée, un champion |
| Exploitation | le service dans Docker, `/stats`, la chaîne en cron, la détection de dérive |

## Exploitation du chantier Ciblage

Les [choix et justifications de Ciblage](choix-ciblage.md) détaillent les pratiques retenues et les étapes restantes.

Depuis la racine du dépôt, après avoir complété `.env` avec les accès d’équipe :

```bash
. .venv/bin/activate
set -a && . ./.env && set +a
DRUIDES_RESSOURCES=tickets,clients,paiements python ingestion/ingerer.py
dbt build --project-dir dbt --profiles-dir dbt --select +variables_ciblage --indirect-selection cautious
python modele/ciblage.py --entrainer
./lancer_service.sh
MAX_PAR_PASSAGE=5 ./tourner.sh
```

Sur le VPS, après un passage manuel réussi, ajouter au crontab le chemin réel du dépôt :

```cron
0 * * * * cd ~/druides && ./tourner.sh >> logs/chaine.log 2>&1
```

`tourner.sh` verrouille l’exécution, actualise les scores et rédige jusqu’à cinq
nouveaux brouillons par passage (`MAX_PAR_PASSAGE`). La boîte locale
`sortie/relances.jsonl` sert aussi de liste des clients déjà traités. Le service
écoute sur l’interface de boucle locale et relit les exports à chaque requête.
`/score/{client}` renvoie un score, `/liste?n=100` les premiers clients du top 5 %,
`POST /relance/{client}` rédige un brouillon, `/sante` vérifie l’export et
`/stats` affiche les volumes, la version, le coût estimé, le PSI et les
réponses LLM au format invalide. OpenRouter choisit une invitation et une
phrase d’aide dans des listes approuvées. Le service assemble le brouillon
et utilise une combinaison de repli quand la réponse est invalide. Les
brouillons restent dans le fichier local.

La cible est l’existence d’une échéance positive dans les trois mois suivant
la date de référence, encore impayée à la fin de ces trois mois. Une fenêtre
sans échéance est écartée de l’évaluation. Les variables de facturation et
les comptages de tickets s’arrêtent avant la date de référence. La validation
utilise la dernière cohorte entièrement observable et l’apprentissage
des cohortes dont les cibles se terminent au plus tard à cette date.
La précision du top 5 % mesure la proportion de vrais impayés parmi les clients
qui seraient relancés. MLflow compare la facturation seule, l’ajout des comptages de tickets,
puis l’ajout du type de client et de la commune. Les deux premiers modèles
sont éligibles au déploiement. `sortie/comparaison_communes.csv` compare les parts
agrégées entre le top 5 % et la population.

L’API fournit `montant_ttc`, `date_emission`, `date_echeance`, `date_paiement`
et `consommation_kwh`. L’historique exige une facture émise avant la date
de référence. La somme échue utilise les montants positifs avec une consommation
positive et au plus 5 €/kWh. Les échéances aux montants suspects contribuent
toujours aux compteurs et à l’observation des impayés. Le fichier
`sortie/comparaison_cheque_energie.csv` mesure la part de clients ayant au moins
un montant de chèque énergie positif observé dans le top 5 % et la population.

Surveiller `logs/chaine.log`, `logs/alertes.log` et `docker logs druides-service`.
Un PSI supérieur à 0,25 déclenche une alerte, et un PSI inférieur à 0,10 est
classé stable. Le PSI compare deux passages consécutifs du même champion.
En cas d’erreur API ou LLM, vérifier les accès du fichier `.env`, reconstruire le
conteneur si ses variables ont changé, puis relancer `./tourner.sh`. Les
brouillons déjà enregistrés restent acquis. Après entraînement, consulter les
runs `ciblage` dans MLflow, puis consigner la lecture de 20 brouillons réels
et les observations du top 5 % pour la restitution.
