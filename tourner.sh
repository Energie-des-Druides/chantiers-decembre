#!/usr/bin/env bash
# Un passage de la chaîne : ingestion, puis dbt. Ajoutez vos étapes à la fin.
#   */10 * * * * cd ~/druides && flock -n /tmp/druides.lock ./tourner.sh >> logs/chaine.log 2>&1
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
. .venv/bin/activate
export PYTHONPATH="$PWD"
echo "=== $(date -Is)"
python ingestion/ingerer.py
dbt build --project-dir dbt --profiles-dir dbt --quiet
# python chaine/mon_traitement.py
