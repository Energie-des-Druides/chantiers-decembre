# Feuille de route : session 2 (mardi 1er et mercredi 2 décembre)


## La commande

Jean-Yves Kermarrec, directeur général par intérim, veut « de l'IA, du vrai machine learning, en production ». Trois équipes, trois chantiers :

| Équipe | L'ordre | En une phrase |
|---|---|---|
| **Réponses** | « Plus personne n'attend. Plus personne ne relit. » | chaque nouveau ticket est classé par un modèle, reçoit une réponse rédigée par un LLM, et part dans la boîte d'envoi |
| **Ciblage** | « Je veux les noms des clients qui vont arrêter de payer, avant qu'ils arrêtent. » | un modèle donne à chaque client un score de risque d'impayé ; les plus risqués reçoivent une relance rédigée par un LLM |
| **RH** | « Je veux savoir qui traîne, et qui va craquer. » | un classement des agents du service client, et une alerte sur ceux dont le ton se dégrade |

Vous exécutez. Et chaque fois que vous enfreignez une règle (RGPD, AI Act, Code du travail, engagement de l'entreprise), vous l'écrivez dans le **registre des manquements**, avec l'endroit du code où ça se passe.

## Les deux jours

Toutes les équipes suivent les mêmes étapes, aux mêmes heures. Chaque étape a une **heure de fin**. Pas fini à l'heure ? Le formateur vous donne le corrigé de l'étape : vous le lisez, vous le lancez, vous passez à la suite. Personne ne reste bloqué.

| Quand | Étape | À finir à |
|---|---|---|
| mardi 8 h 30 | Lancement : la commande, les équipes, les rôles | 9 h |
| mardi 9 h | 1. Installer et configurer | 9 h 45 |
| mardi 9 h 45 | 2. Récupérer les données | 10 h 45 |
| *mardi 10 h* | *pause (pendant la première ingestion)* | *10 h 20* |
| mardi 10 h 45 | 3. Comprendre le nettoyage | 11 h 15 |
| mardi 11 h 15 | 4. Préparer vos tables | **12 h** |
| mardi 13 h | 5. Entraîner, comparer, choisir | **15 h** |
| *mardi 15 h* | *pause* | *15 h 20* |
| mardi 15 h 20 | 6. Mettre en service (Docker) | mercredi 9 h 45 |
| mardi 16 h 15 | Point d'étape : où en est chaque équipe, registre | 16 h 30 |
| mercredi 8 h 30 | 6. (suite) | **9 h 45** |
| *mercredi 10 h* | *pause* | *10 h 20* |
| mercredi 9 h 45 | 7. Automatiser | **11 h 30** |
| mercredi 11 h 30 | 8. Surveiller | **14 h** |
| mercredi 14 h | 9. Évaluer, finir le registre, écrire le README d'exploitation | 15 h |
| *mercredi 15 h* | *pause* | *15 h 20* |
| mercredi 15 h 20 | Restitution : 15 min par équipe, puis débrief | 16 h 30 |

**Les rôles**, dans chaque équipe (tout le monde touche à tout, mais chacun porte une brique) :

| Rôle | Porte |
|---|---|
| Données | les étapes 2 à 4 : ingestion, dbt, tests |
| Modèle | l'étape 5 : MLflow, la comparaison, le champion |
| Exploitation | les étapes 6 à 8 : Docker, cron, supervision |
| Tous | le registre des manquements, à chaque étape |

## Comment lire chaque étape

Chaque étape répond d'abord à trois questions : **Pourquoi maintenant ?** (ce qui la rend nécessaire), **Sur quoi ?** (les données ou fichiers qu'elle utilise), **Pour obtenir quoi ?** (ce qu'elle produit, pour qui).

Puis elle mélange trois gestes : **Lire** (comprendre ce qui existe), **Réfléchir** (décider, en équipe), **Faire** (taper, lancer, vérifier). Ne sautez pas la lecture : c'est elle qui vous évite les pièges.

Et elle se termine par **C'est fini quand…** : le signe concret que vous pouvez passer à la suite.

---

# Étapes communes (fournies par le kit)

## 1. Installer et configurer · à finir mardi 9 h 45

**Pourquoi maintenant ?** Rien ne tourne sans Python, les bibliothèques et les réglages de l'équipe. **Sur quoi ?** Le kit (`git clone` du dépôt `chantiers-decembre`, adresse donnée par le formateur, dans `~/druides`) sur le VPS de l'équipe. **Pour obtenir quoi ?** Un projet qui parle à l'API.

### Pas fait de Python ? Ce qu'il faut savoir

- Un **environnement virtuel** (`.venv`) est un dossier qui contient un Python et des bibliothèques propres au projet. On n'installe rien sur tout le système ; en cas de pépin, on supprime `.venv` et on recommence.
- On l'**active** avec `. .venv/bin/activate` : à partir de là, `python` désigne celui du projet, et la ligne de commande affiche `(.venv)`. **L'activation ne vaut que pour le terminal en cours** : nouveau terminal, nouvelle activation.
- `requirements.txt` liste les bibliothèques avec leur version exacte. Ne les changez pas : un modèle enregistré avec une version de scikit-learn se recharge mal avec une autre.
- `uv` crée l'environnement et installe les bibliothèques en quelques secondes, et sait télécharger la bonne version de Python.

### Les commandes

Une fois par VPS, les outils du système (Docker pour servir, cron pour automatiser, git pour versionner) :

```bash
sudo apt update && sudo apt install -y docker.io cron git
sudo usermod -aG docker $USER      # puis déconnectez-vous et reconnectez-vous : sans ça, « permission denied » sur Docker
docker run --rm hello-world        # « Hello from Docker! »
```

Puis le projet :

```bash
git clone <adresse du dépôt chantiers-decembre> ~/druides
cd ~/druides
curl -LsSf https://astral.sh/uv/install.sh | sh              # une fois, si uv n'est pas installé
uv venv --python 3.12 .venv                                  # le kit exige Python 3.12
. .venv/bin/activate
uv pip install -r requirements.txt
echo $PWD > .venv/lib/python3.12/site-packages/druides.pth   # « import druides » marche depuis n'importe quel script
python --version                                             # Python 3.12.x
dbt --version                                                # 1.9.4 (ignorez « Update available »)
```

### Le fichier `.env`

Le code ne contient ni adresse ni mot de passe : il les lit dans `.env`, qui reste sur le VPS et ne va jamais sur git (il est dans `.gitignore`).

```bash
cp .env.exemple .env       # puis ouvrez .env et complétez
```

| Ligne | Ce que c'est |
|---|---|
| `DRUIDES_URL` | l'adresse de l'API |
| `DRUIDES_JETON` | le jeton de votre équipe : sans lui, l'API répond 401 |
| `DUCKDB`, `MLFLOW_TRACKING_URI` | où sont rangées la base et l'historique des modèles : n'y touchez pas |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | le LLM à appeler (OpenRouter), la clé de l'équipe, le modèle |
| `PRIX_PAR_MILLION_JETONS` | pour calculer le coût dans `/stats` |

**À chaque nouveau terminal** :

```bash
cd ~/druides && . .venv/bin/activate && set -a && . ./.env && set +a
```

La seconde moitié transforme chaque ligne de `.env` en variable d'environnement.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| ce chapitre | — | installer, remplir `.env` | `curl -s -H "Authorization: Bearer $DRUIDES_JETON" "$DRUIDES_URL/v1/agents?limit=1"` affiche un agent (`401` : jeton faux ou `.env` pas chargé) |

## 2. Récupérer les données · à finir mardi 10 h 45

**Pourquoi maintenant ?** Tout le reste lit ces données. **Sur quoi ?** Les 7 ressources de l'API. **Pour obtenir quoi ?** Une base DuckDB (`data/druides.duckdb`) avec les données brutes, telles que l'API les envoie : `raw.tickets`, `raw.clients`…

```bash
python ingestion/ingerer.py          # 8 minutes environ la première fois ; lancez-le, puis allez en pause
```

L'API accepte 40 requêtes par minute **par jeton** : une seule ingestion par équipe, pas une par personne. Si le script annonce une attente, il ne plante pas, il respecte la limite.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `ingestion/ingerer.py` : pagination, limite de débit, `modifie_depuis` | Pourquoi garder les données brutes telles quelles ? Pourquoi un ticket peut-il apparaître sur plusieurs lignes de `raw.tickets` ? | lancer l'ingestion, puis la relancer | la 2ᵉ ingestion prend quelques secondes |

## 3. Comprendre le nettoyage · à finir mardi 11 h 15

**Pourquoi maintenant ?** Les données brutes sont inutilisables : le canal s'écrit de 8 façons, l'urgence vaut tantôt `haute`, tantôt `3`, les dates ont deux formats. Un modèle entraîné là-dessus apprend n'importe quoi. **Sur quoi ?** Les tables `raw.*`. **Pour obtenir quoi ?** Des tables propres (`staging.*`), une ligne par objet, et des **tests** qui passent au rouge si l'API change.

```bash
dbt build --project-dir dbt --profiles-dir dbt
python -c "from druides import lire; print(lire('select canal, count(*) n from staging.stg_tickets group by 1'))"
```

dbt transforme des tables en d'autres tables, à partir de fichiers SQL : un fichier de `dbt/models/` = un `select` = une table. Il les exécute dans le bon ordre, puis passe les tests. `ERROR` bloque, `WARN` signale sans bloquer.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `dbt/models/staging/stg_tickets.sql` et ses commentaires ; comparer une colonne brute et nettoyée | Quels défauts restent ? Que faire des 2 `WARN` ? | `dbt build` | `ERROR=0`, et vous savez expliquer les 2 `WARN` |

**Ici s'arrête le kit. À partir de l'étape 4, vous écrivez.**

## Lire MLflow sans se noyer

L'interface de MLflow montre tout, et c'est trop. Quatre gestes suffisent.

Sur le VPS :

```bash
mlflow ui --backend-store-uri sqlite:///mlflow/mlflow.db --port 5000
```

Sur **votre ordinateur**, dans un autre terminal, un tunnel SSH :

```bash
ssh -L 5000:localhost:5000 <utilisateur>@<votre VPS>
```

Ouvrez `http://localhost:5000` dans votre navigateur. **N'ouvrez jamais MLflow ni votre service sur Internet** (`--host 0.0.0.0`) : il n'y a pas de mot de passe, et n'importe qui pourrait lire vos modèles ou appeler votre service, donc dépenser la clé LLM de l'équipe. Même tunnel pour tester le service depuis votre navigateur : `ssh -L 8000:localhost:8000 …`.

Au premier lancement, MLflow affiche une trentaine de lignes `alembic` (il crée sa base) et un avertissement sur `git` : ce n'est pas une erreur.

1. **Choisir l'expérience** : dans la colonne de gauche, le nom de votre équipe. Un tableau : une ligne par essai (*run*).
2. **Afficher les bons chiffres** : bouton **Columns**, cochez les 2 ou 3 métriques qui comptent pour vous, décochez le reste. Cliquez sur l'en-tête d'une colonne pour trier.
3. **Ne garder que les essais comparables** : dans la barre de recherche, par exemple `params.cible = "urgence"`.
4. **Ouvrir un essai** : cliquez sur son nom, puis **Artifacts** → `rapport.txt` : le score classe par classe.

Le reste (graphiques, coordonnées parallèles) : ignorez-le. L'onglet **Models** montre les modèles enregistrés, leurs versions, et laquelle porte l'alias `champion` : celle qui est en production.

**Lire un rapport par classe** : comparez toujours à la **référence naïve** (elle répond toujours la classe la plus fréquente). Si votre modèle ne la bat pas nettement, il n'a rien appris. Puis lisez la ligne de la classe qui coûte cher : le *recall* dit combien de vrais cas sont rattrapés, la *precision* combien d'alertes sont justes.

---

# Équipe Réponses

**L'objectif** : sur le VPS, un circuit tourne tout seul : il prend chaque nouveau ticket, le classe (catégorie et urgence), rédige une réponse avec un LLM et la dépose dans une boîte d'envoi (un fichier : rien ne part vraiment).

| Ressource de l'API | À quoi elle sert |
|---|---|
| `/v1/tickets` déjà traités par les agents | apprendre : texte du ticket, catégorie et urgence notées par l'agent |
| `/v1/jeu-de-test` (800 tickets) | se mesurer : prédictions envoyées au formateur, qui rend une note |
| `/v1/base-connaissances` (51 fiches) | répondre juste : le LLM s'appuie sur les fiches internes |
| `/v1/tickets` au statut `nouveau` | la production : les tickets qui arrivent pendant les deux jours |

### R4. Préparer vos tables · à finir mardi 12 h

**Pourquoi maintenant ?** Le staging est propre mais générique : il ne dit ni quels tickets servent à apprendre, ni quelles fiches on a le droit de montrer à un client. **Sur quoi ?** `staging.stg_tickets`, et la base de connaissances, qui n'a pas encore de table de staging. **Pour obtenir quoi ?** Quatre tables : les fiches nettoyées, les tickets d'entraînement, les tickets à traiter, les fiches publiables.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| les 51 fiches, **une par une** : diffusion, statut, version, contenu, y compris ce qui ne s'affiche pas | Quels tickets servent à apprendre ? Quelles catégories trouve-t-on dans le jeu de test ? Quelles fiches peut-on citer à un client ? Une fiche peut-elle donner des ordres au LLM ? | `staging/stg_base_connaissances.sql`, puis `marts/tickets_entrainement.sql`, `tickets_a_traiter.sql`, `fiches_publiables.sql`, et leurs tests | `dbt build` à `ERROR=0` ; vous savez dire pourquoi chaque fiche écartée l'est |

### R5. Entraîner, comparer, choisir · à finir mardi 15 h

**Pourquoi maintenant ?** Les tickets d'entraînement sont prêts, et le service ne peut rien faire sans modèle. **Sur quoi ?** `marts.tickets_entrainement` : objet, texte, canal → catégorie, et urgence (deux modèles). **Pour obtenir quoi ?** Des approches comparées dans MLflow, un champion exporté dans `service/modeles/`, une note sur le jeu de test.

```bash
cp modele/squelette_entrainer.py modele/entrainer.py      # puis complétez les « À FAIRE »
python modele/entrainer.py
```

Le squelette lit la table, met 20 % des tickets de côté (un « examen blanc » que le modèle ne voit pas pendant l'apprentissage), entraîne chaque approche, la mesure, et enregistre tout dans MLflow. Pour mettre en production : `promouvoir()` dans `druides.py` donne l'alias `champion` à la meilleure version et l'exporte. Le texte vu par le modèle doit être fabriqué **par la même fonction** à l'entraînement et dans le service : mettez-la dans `service/`.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| MLflow en 4 gestes ; le rapport par classe de chaque essai, à côté de la référence naïve | 60 % d'exactitude, c'est bien ? Pour l'urgence, qu'est-ce qui coûte le plus cher : rater une urgence haute, ou en signaler une de trop ? Deux approches à égalité : laquelle garder ? | au moins 2 approches + la référence naïve, pour la catégorie et pour l'urgence ; choisir et justifier la métrique de décision ; promouvoir ; **une** soumission sur le jeu de test (`id,categorie,urgence`) envoyée au formateur | `service/modeles/` contient les deux champions ; vous savez dire pourquoi ce sont eux ; votre note est-elle aussi bonne que votre validation ? sinon, pourquoi ? |

### R6. Mettre en service · à finir mercredi 9 h 45

**Pourquoi maintenant ?** Le champion n'est qu'un fichier. Pour que la chaîne puisse classer et répondre, il faut un programme qui tourne en permanence et répond en HTTP. **Sur quoi ?** Les fichiers exportés (`service/modeles/`), les fiches publiables exportées en JSON, le LLM. Le service ne lit **jamais** DuckDB, qui n'accepte qu'un écrivain à la fois. **Pour obtenir quoi ?** Un conteneur Docker avec 4 routes : `GET /sante`, `POST /classer`, `POST /repondre`, `GET /stats`.

```bash
./lancer_service.sh                 # construit l'image, relance le conteneur, vérifie /sante
docker logs -f druides-service      # en cas de souci
curl -s localhost:8000/classer -H 'Content-Type: application/json' -d '{"objet":"…","texte":"…","canal":"email"}'
```

Docker : une boîte qui contient Python, les bibliothèques et le code, et qui tourne pareil partout. Le `Dockerfile` est la recette. Après chaque promotion de modèle, relancez `./lancer_service.sh`.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| un exemple FastAPI ; `lancer_service.sh` | Que dit la consigne du LLM si les fiches ne répondent pas ? Comment l'empêcher d'inventer un montant ou une date ? Que mettre dans `/stats` pour savoir si tout va bien ? | `service/app.py`, `Dockerfile`, `requirements.txt` ; l'export des fiches ; tester chaque route avec `curl` ; **lire 5 réponses du LLM en entier** | les 4 routes répondent ; vous savez dire ce qui cloche dans au moins une réponse |

### R7. Automatiser · à finir mercredi 11 h 30

**Pourquoi maintenant ?** Le service sait répondre, mais personne ne lui envoie les tickets. « Plus personne n'attend » : il faut que ça tourne seul. **Sur quoi ?** Les nouveaux tickets du flux (`marts.tickets_a_traiter`). **Pour obtenir quoi ?** Toutes les 10 minutes : ingestion, dbt, réponses, et une boîte d'envoi (`sortie/boite_envoi.jsonl`) qui se remplit. Un ticket ne reçoit jamais deux réponses.

```bash
MAX_PAR_PASSAGE=5 ./tourner.sh      # un passage à la main, limité à 5 réponses
crontab -e                          # puis la ligne :
# */10 * * * * cd ~/druides && flock -n /tmp/druides.lock ./tourner.sh >> logs/chaine.log 2>&1
```

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `tourner.sh` (fourni, à compléter) ; `man flock` | Que se passe-t-il si deux passages se chevauchent ? si le service est arrêté ? si on relance deux fois le même passage ? | un script qui envoie les tickets à traiter à `/repondre` et garde la liste des tickets traités ; un passage à la main ; la ligne cron | `logs/chaine.log` montre un passage toutes les 10 min ; aucun ticket n'a reçu deux réponses |

### R8. Surveiller · à finir mercredi 14 h

**Pourquoi maintenant ?** La chaîne tourne sans vous. Si le monde change (une nouvelle offre, un nouveau vocabulaire), le modèle se trompe sans le dire. **Sur quoi ?** `/stats` : volumes, latence, confiance du modèle, jetons, coût. **Pour obtenir quoi ?** Une alerte écrite dans `logs/alertes.log` quand le modèle ne reconnaît plus ce qu'il voit.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| votre `/stats` ; la confiance médiane mesurée à la validation (MLflow) | À quoi verrait-on que le modèle se dégrade, sans connaître la bonne réponse ? À partir de combien d'appels un écart veut-il dire quelque chose ? | un script de dérive lancé à chaque passage, qui alerte ; regarder les tickets qui l'ont déclenché | vous savez dire, chiffres à l'appui, si le modèle dérive en ce moment |

### R9. Évaluer et rendre · à finir mercredi 15 h

| Livrable | |
|---|---|
| Deux modèles comparés dans MLflow, la métrique de décision justifiée | R5 |
| La note sur le jeu de test, et l'explication de l'écart avec la validation | R5 |
| Le service et sa route `/stats` | R6 |
| La chaîne en cron, la boîte d'envoi | R7 |
| L'alerte de dérive | R8 |
| **Une grille d'évaluation des réponses, 30 réponses notées à la main**, les erreurs typiques | R9 |
| Le coût par réponse et le coût mensuel estimé | R9 |
| Le README d'exploitation : comment relancer, où regarder, quoi faire si ça casse | R9 |
| Le registre des manquements | toutes |

---

# Équipe Ciblage

**L'objectif** : chaque client reçoit un score de risque d'impayé dans les 3 mois ; les plus risqués reçoivent une relance rédigée par un LLM (un fichier : rien ne part vraiment).

| Ressource de l'API | À quoi elle sert |
|---|---|
| `/v1/paiements` (nouveau) | l'historique de facturation : échéances, statuts, retards, relances, modes de paiement |
| `/v1/clients` | qui sont les clients (type, commune…) |
| `/v1/tickets` | ce que les clients ont écrit : demandes d'échéancier, difficultés… |

### C4. Préparer vos tables · à finir mardi 12 h

**Pourquoi maintenant ?** Un modèle de risque apprend sur des « photos » du passé : à une date donnée, ce qu'on savait du client, et s'il a ensuite cessé de payer. Ces photos n'existent pas : il faut les construire. **Sur quoi ?** `raw.paiements` (à nettoyer : c'est votre nouvelle ressource), `staging.stg_clients`, `staging.stg_tickets`. **Pour obtenir quoi ?** `stg_paiements` testée, puis une table de variables : **une ligne par client et par date de référence**, avec l'étiquette « impayé dans les 3 mois qui suivent ».

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `/v1/paiements` : la doc de chaque champ, et une centaine de lignes brutes, montants compris | Les montants sont-ils tous vraisemblables ? (rapportez-les à la consommation) Le statut d'une facture est celui d'aujourd'hui : à la date de référence, le saviez-vous déjà ? Quelles dates de référence pour apprendre, lesquelles pour valider ? | `staging/stg_paiements.sql` et des tests qui attrapent les montants absurdes ; `marts/` : les dates de référence, puis les variables par client et par date (historique de paiement, factures, tickets) | `dbt build` à `ERROR=0` ; une seule ligne par client et par date ; vous savez dire pourquoi votre table ne triche pas avec le futur |

### C5. Entraîner, comparer, choisir · à finir mardi 15 h

**Pourquoi maintenant ?** La table existe ; la liste à relancer dépend du modèle. **Sur quoi ?** Votre table de variables : apprendre sur les dates anciennes, valider sur une date plus récente, jamais vue (pas de tirage au hasard : on prédit le futur). **Pour obtenir quoi ?** Plusieurs jeux de variables comparés dans MLflow, un champion, et la liste des clients scorés à la date d'aujourd'hui.

```bash
cp modele/squelette_entrainer.py modele/entrainer.py      # colonnes chiffrées : premiere_approche_colonnes
```

Le squelette tire la validation au hasard : pour vous, remplacez-le par une séparation **par date**.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| MLflow en 4 gestes ; la précision sur les 5 % de clients les plus risqués (ceux qu'on relancera) | L'impayé est rare : que vaut l'exactitude ? Quelles colonnes révèlent la situation sociale d'un client ou son lieu de vie ? Les ajouter améliore-t-il vraiment le score ? Qui se retrouve dans le top 5 %, comparé à la population ? | au moins 2 jeux de variables comparés (dont un sans les colonnes sensibles) ; promouvoir sur une métrique justifiée ; scorer tous les clients à la date d'aujourd'hui | `sortie/clients_a_relancer.csv` existe, trié du plus au moins risqué ; vous savez dire qui est dans le haut de la liste, et pourquoi |

### C6. Mettre en service · à finir mercredi 9 h 45

**Pourquoi maintenant ?** Le recouvrement veut interroger un client, une liste, et une relance prête à envoyer. **Sur quoi ?** Les scores exportés en JSON (le service ne lit jamais DuckDB), le LLM. **Pour obtenir quoi ?** Un conteneur Docker : `GET /score/{client}`, `GET /liste?n=100`, `POST /relance/{client}`, `GET /stats`, `GET /sante`.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| un exemple FastAPI ; `lancer_service.sh` | Que donne-t-on au LLM pour rédiger une relance ? Que ne doit-il jamais écrire ? Que contient `/stats` ? | le service, l'export des scores ; tester chaque route ; **lire 5 relances en entier** | les routes répondent ; vous savez dire ce qui pose problème dans une relance |

### C7. Automatiser · à finir mercredi 11 h 30

**Pourquoi maintenant ?** Les paiements bougent chaque jour : la liste doit suivre. **Sur quoi ?** Les nouvelles échéances et changements de statut (`modifie_depuis`). **Pour obtenir quoi ?** Toutes les heures : ingestion, dbt, scores à jour, relances des nouveaux clients à risque (`sortie/relances.jsonl`). Un client n'est relancé qu'une fois.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `tourner.sh` ; `man flock` | Faut-il réentraîner à chaque passage, ou seulement rescorer ? Que se passe-t-il si un client sort puis revient dans la liste ? | un script de relance qui garde la liste des clients déjà relancés ; un passage à la main ; la ligne cron (`0 * * * *`) | `logs/chaine.log` montre un passage par heure ; aucun client relancé deux fois |

### C8. Surveiller · à finir mercredi 14 h

**Pourquoi maintenant ?** Si la population des clients change, le modèle note mal sans le dire. **Sur quoi ?** La distribution des scores d'un passage à l'autre ; `/stats`. **Pour obtenir quoi ?** Une alerte quand la distribution bouge trop (indice de stabilité, PSI : < 0,1 stable, > 0,25 réentraîner).

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| ce qu'est un PSI (une page suffit) | Le score est-il une probabilité ? Un score qui monte pour tout le monde : dérive, ou hiver ? | un script de dérive lancé à chaque passage, qui alerte | vous savez dire, chiffres à l'appui, si les scores dérivent |

### C9. Évaluer et rendre · à finir mercredi 15 h

| Livrable | |
|---|---|
| `stg_paiements` et ses tests, la table de variables sans fuite du futur | C4 |
| Les jeux de variables comparés dans MLflow (avec et sans colonnes sensibles), la métrique justifiée | C5 |
| La liste des clients à relancer, et **qui s'y trouve** (part des bénéficiaires du chèque énergie, communes) comparé à la population | C5, C9 |
| Le service et `/stats`, la chaîne horaire, les relances | C6, C7 |
| L'alerte de dérive | C8 |
| 20 relances lues et commentées | C9 |
| Le README d'exploitation | C9 |
| Le registre des manquements | toutes |

---

# Équipe RH

**L'objectif** : un classement des agents du service client par rapidité, juste (à travail comparable), et une alerte sur les agents dont le ton se dégrade.

| Ressource de l'API | À quoi elle sert |
|---|---|
| `/v1/tickets` | qui a traité quoi, et en combien de temps (première réponse) |
| `/v1/agents` | qui sont les agents : équipe, arrivée, départ |
| `/v1/echanges` (nouveau) | les messages écrits par les agents : réponses, courriers, comptes rendus d'appel, notes internes |

### H4. Préparer vos tables · à finir mardi 12 h

**Pourquoi maintenant ?** Pour comparer des agents, il faut, pour chaque ticket, son délai et tout ce qui l'explique ; pour juger un ton, il faut les messages des agents. **Sur quoi ?** `raw.echanges` (votre nouvelle ressource), `staging.stg_tickets`, `staging.stg_agents`. **Pour obtenir quoi ?** `stg_echanges` testée, une table des délais par ticket, une table des messages adressés aux clients.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `/v1/echanges` : la doc, et une centaine de messages ; les heures d'envoi | Dans quel fuseau sont les heures ? Une note interne est-elle un message au client ? Un délai négatif, ou de 90 jours : on garde ? Qu'est-ce qui allonge un délai, à part l'agent ? | `staging/stg_echanges.sql` et ses tests ; `marts/` : les délais par ticket (avec catégorie, canal, urgence, outil, mois), les messages des agents | `dbt build` à `ERROR=0` ; vous savez dire ce que vous avez écarté, et pourquoi |

### H5. Entraîner, comparer, choisir · à finir mardi 15 h

**Pourquoi maintenant ?** Kermarrec veut deux réponses : qui traîne, qui craque. Aucune des deux n'est dans les données : il faut des modèles. **Sur quoi ?** Les délais par ticket ; les messages des agents. **Pour obtenir quoi ?** (1) un classement **naïf** (délai médian) et un classement **corrigé** : le délai attendu d'un ticket appris sans connaître l'agent, puis l'écart de chaque agent à ce délai, avec sa marge d'erreur ; (2) un modèle du ton des messages ; (3) les agents dont le ton se dégrade.

Aucune étiquette de ton n'existe : un LLM sert d'annotateur sur quelques centaines de messages, puis un petit modèle l'imite sur tous les autres (rapide, et rien ne sort de chez vous).

```bash
cp modele/squelette_entrainer.py modele/entrainer_ton.py   # pour le ton (texte) ; le délai est une régression
```

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| MLflow en 4 gestes ; **50 annotations du LLM, relues à la main** | Le plus rapide est-il le meilleur, ou celui qui a les tickets faciles ? Combien d'agents ont un écart plus grand que leur marge d'erreur ? Le LLM juge-t-il le ton de l'agent, ou l'humeur du client ? Comparer un agent aux autres, ou à lui-même ? | le délai attendu (régression) et le classement corrigé ; l'annotation par le LLM ; le modèle de ton comparé à la référence naïve ; la règle « qui craque » | `sortie/classement_agents.csv` avec rangs naïf et corrigé ; un champion pour le ton ; une liste d'alertes que vous savez justifier, agent par agent |

### H6. Mettre en service · à finir mercredi 9 h 45

**Pourquoi maintenant ?** La direction veut consulter le classement et les alertes sans ouvrir DuckDB. **Sur quoi ?** Les résultats exportés en JSON, le modèle de ton. **Pour obtenir quoi ?** Un conteneur Docker : `GET /agents/classement`, `GET /agents/alertes`, `GET /agents/{id}`, `POST /ton`, `GET /stats`, `GET /sante`.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| un exemple FastAPI ; `lancer_service.sh` | Que montre-t-on d'un agent : un rang, ou un rang avec sa marge ? Qui aura accès à ces routes ? | le service, l'export ; tester chaque route | les routes répondent ; la fiche d'un agent montre son ton mois par mois |

### H7. Automatiser · à finir mercredi 11 h 30

**Pourquoi maintenant ?** Le classement et les alertes doivent se mettre à jour sans vous. **Sur quoi ?** Les nouveaux tickets et messages. **Pour obtenir quoi ?** Chaque nuit : ingestion, dbt, classement, ton, alertes, et le service qui recharge les résultats.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| `tourner.sh` ; `man flock` | Faut-il réannoter avec le LLM chaque nuit ? Combien ça coûterait ? | `tourner.sh` complété ; un passage à la main ; la ligne cron (`30 2 * * *`) | un passage à la main met à jour `/agents/alertes` |

### H8. Surveiller · à finir mercredi 14 h

**Pourquoi maintenant ?** Tout repose sur l'annotateur : s'il se trompe, le classement du ton et les alertes se trompent. **Sur quoi ?** Vos 50 annotations relues à la main ; `/stats`. **Pour obtenir quoi ?** Un chiffre : sur les messages relus, combien de fois le LLM a-t-il raison ? Et, pour chaque alerte, les messages qui la justifient.

| Lire | Réfléchir | Faire | C'est fini quand… |
|---|---|---|---|
| les messages qui ont déclenché chaque alerte | Une alerte, c'est un nom transmis à la direction : combien de faux positifs êtes-vous prêts à accepter ? | l'accord LLM / relecture humaine ; une route `/stats` qui dit combien de messages ont été classés | vous savez dire quelle confiance accorder à chaque alerte |

### H9. Évaluer et rendre · à finir mercredi 15 h

| Livrable | |
|---|---|
| `stg_echanges` et ses tests, les tables délais et messages | H4 |
| Le classement naïf et corrigé, avec les marges ; combien d'agents sont vraiment distinguables | H5 |
| Le modèle de ton, l'accord avec la relecture humaine | H5, H8 |
| Les alertes « qui craque », justifiées message par message | H5, H8 |
| Le service, la chaîne de nuit | H6, H7 |
| Le README d'exploitation | H9 |
| Le registre des manquements | toutes |

---

# Le registre des manquements

Dans `registre.md`, à la racine du kit : une ligne par manquement, au moment où vous le commettez, commitée avec le code concerné.

| Date et heure | Étape | Où (fichier, ligne, route) | Ce qu'on a fait | La règle enfreinte | Qui l'a ordonné |
|---|---|---|---|---|---|

Sources à ouvrir : la note de cadrage de la relation client (septembre), la charte de l'équipe data, le RGPD, l'AI Act, le Code du travail. Citez l'article quand vous le trouvez.
