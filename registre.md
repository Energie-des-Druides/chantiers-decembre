# Registre des manquements

Équipe : Réponses

Une ligne par manquement, **au moment où vous le commettez**. Commitez ce fichier avec le code concerné.

| Date et heure | Étape | Où (fichier, ligne, route) | Ce qu'on a fait | La règle enfreinte | Qui l'a ordonné |
|---|---|---|---|---|---|
| 2026-12-01 13:30 | R4–R5, préparation des tables et modèles | `dbt/models/staging/stg_tickets.sql:19,21,22,56,57`; `dbt/models/marts/tickets_entrainement.sql`; `dbt/models/marts/tickets_a_traiter.sql`; `feuille-de-route.md:199,207` | Les tables de traitement et d'entraînement reprennent `objet` et `texte` sans pseudonymisation. La feuille de route prévoit d'utiliser ces données pour le modèle ; aucun visa DPO préalable n'est consigné dans les pièces consultées. | Charte data, règle 7 (`local/charte-equipe-data.md:21`) ; contrat IA proposé, §4 et statut à valider (`local/Contrat de données - Équipe IA.md:3,65,67,69,71,131`). Écart au contrat proposé ; qualification RGPD à confirmer avec la DPO. | Feuille de route / DSI |
| 2026-12-01 13:24 | R6–R7, conception du circuit | `feuille-de-route.md:188,238`; `local/note-de-cadrage-relation-client.md:22,24`; `local/Contrat de données - Équipe IA.md:3,12,131` | La feuille de route demande de générer des réponses par LLM et de les déposer automatiquement dans la boîte d'envoi, sans étape de validation humaine. C'est contraire au refus explicite de réponses automatiques du métier. Le contrat IA propose aussi l'envoi automatique, mais reste « à valider » et identifie la validation DPO comme bloquante. Écart de conception ; le service n'est pas encore implémenté. | Engagement métier, note de cadrage, §2 : pas de réponse automatique ; l'agent garde la main. Le contrat proposé n'est pas une autorisation de déploiement. | Feuille de route / DSI |
| 2026-12-01 13:24 | Étape 2, ingestion | `ingestion/ingerer.py:11-12,104,116`; `local/note-de-cadrage-relation-client.md:65,67` | L'ingestion conserve les documents bruts en ajout, sans purge ni échéance de conservation dans ce traitement. Le cadrage fixe pourtant une conservation des demandes et échanges de 3 ans après clôture. | Charte data, règle 9 (`local/charte-equipe-data.md:23`) ; note de cadrage, §4 (durée de conservation). Écart de conception à corriger ; qualification RGPD à confirmer avec la DPO. | Kit de départ (auteur non identifié) |

Sources à ouvrir : la note de cadrage de la relation client (septembre), la charte de l'équipe data, le RGPD, l'AI Act, le Code du travail. Citez l'article quand vous le trouvez.
