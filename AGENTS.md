# Instructions pour l'agent

## Contexte et périmètre

- Ce dépôt est un kit de projet étudiant. Suivre le `README.md` et la `feuille-de-route.md`, en travaillant sur les livrables de l'équipe Réponses.
- Privilégier des changements simples, pédagogiques et vérifiables qui respectent les étapes et les décisions du cadrage métier.
- Consulter les documents de `local/` pour le contexte, mais ne pas les ajouter au dépôt ni y copier des données personnelles ou des secrets.
- Avancer par étapes de la feuille de route, en commençant par R4, puis R5 et les suivantes quand leurs prérequis sont disponibles.

## Branche et commits

- Travailler uniquement sur `dev-leo`. Ne pas modifier ni fusionner dans `main` : le propriétaire fusionnera manuellement.
- Ne pas inclure dans les commits les changements préexistants ou non liés à la tâche.
- Respecter les types, la formulation et le style de message définis dans `CONTRIBUTING.md`.

## Données, conformité et registre

- Mettre à jour `registre.md` au moment où un écart est commis ou découvert, avec le fichier et les lignes concernés.
- Distinguer les violations de la charte et des engagements métier des conclusions juridiques. Ne pas déclarer une infraction au RGPD ou à l'AI Act sans fondement vérifié ; noter les incertitudes et demander une validation DPO si nécessaire.
- Ne jamais envoyer de données client à un outil externe non validé, ni exposer de secrets.
- Le cadrage métier exige une validation humaine du tri et refuse les réponses automatiques, tandis que la feuille de route demande une réponse LLM en boîte d'envoi. Signaler et consigner ce conflit ; ne jamais envoyer réellement de réponse à un client.

## Validation

- Lire le code et les tests existants avant de modifier une fonctionnalité.
- Exécuter les validations ciblées pertinentes et rapporter clairement les résultats ou les blocages.
