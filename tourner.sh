#!/usr/bin/env bash
# Un passage de la chaîne : ingestion, dbt, puis réponses (brouillons) dans la boîte d'envoi.
#   */10 * * * * cd ~/druides && flock -n /tmp/druides.lock ./tourner.sh >> logs/chaine.log 2>&1
#   MAX_PAR_PASSAGE=5 ./tourner.sh    pour un essai à la main limité à 5 tickets
# Prérequis : le conteneur du service tourne (./lancer_service.sh) et le dossier logs/ existe.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
. .venv/bin/activate
export PYTHONPATH="$PWD"
echo "=== $(date -Is)"
python ingestion/ingerer.py
dbt build --project-dir dbt --profiles-dir dbt --quiet
python chaine/repondre.py
