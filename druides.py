"""Petits outils communs (kit de départ, session 2).

    from druides import lire, mlflow_pret

    df = lire("select * from staging.stg_tickets")   # DataFrame pandas
"""

import os

import duckdb

BASE = os.environ.get("DUCKDB", "data/druides.duckdb")
MLFLOW_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow/mlflow.db")


def lire(sql, params=None):
    """Lecture seule : plusieurs lectures en même temps ne bloquent pas, une écriture (ingestion, dbt) oui."""
    with duckdb.connect(BASE, read_only=True) as db:
        return db.execute(sql, params or []).df()


def mlflow_pret(experience):
    """Configure MLflow (base SQLite locale, artefacts dans mlflow/artefacts) et choisit l'expérience."""
    import mlflow

    os.makedirs("mlflow", exist_ok=True)
    mlflow.set_tracking_uri(MLFLOW_URI)
    if mlflow.get_experiment_by_name(experience) is None:
        mlflow.create_experiment(experience, artifact_location=os.path.abspath("mlflow/artefacts"))
    mlflow.set_experiment(experience)
    return mlflow


def promouvoir(nom, metrique, destination, plus_grand_mieux=True):
    """Donne l'alias « champion » à la meilleure version d'un modèle enregistré, puis l'exporte.

    nom          : modèle enregistré dans MLflow (ex. "reponses-categorie")
    metrique     : métrique du run qui décide (ex. "f1_macro") ; None = la dernière version
    destination  : fichier .joblib lu par le service (ex. "service/modeles/categorie.joblib")
    Renvoie un dict qui décrit le champion (version, run, métriques).
    """
    import joblib
    from mlflow.tracking import MlflowClient

    mlflow = mlflow_pret(os.environ.get("MLFLOW_EXPERIENCE", "Default"))
    client = MlflowClient()
    signe = 1 if plus_grand_mieux else -1
    notes = {v.version: (int(v.version) if metrique is None
                         else signe * client.get_run(v.run_id).data.metrics.get(metrique, float("-inf")))
             for v in client.search_model_versions(f"name='{nom}'")}
    if not notes:
        raise SystemExit(f"aucune version enregistrée pour {nom}")
    meilleure = max(notes, key=lambda v: (notes[v], int(v)))
    try:
        actuel = client.get_model_version_by_alias(nom, "champion").version
    except Exception:  # noqa: BLE001  (pas encore de champion)
        actuel = None
    if actuel is None or notes[meilleure] > notes[actuel]:
        client.set_registered_model_alias(nom, "champion", meilleure)
        print(f"{nom} : version {meilleure} promue ({metrique or 'dernière version'} = {signe * notes[meilleure]:.3f})"
              + (f", remplace la version {actuel}" if actuel else ""))
        actuel = meilleure
    else:
        print(f"{nom} : la version {actuel} reste en production ({metrique or 'dernière version'} = {signe * notes[actuel]:.3f})")
    v = client.get_model_version(nom, actuel)
    os.makedirs(os.path.dirname(destination) or ".", exist_ok=True)
    joblib.dump(mlflow.sklearn.load_model(f"models:/{nom}@champion"), destination)
    return {"modele": nom, "version": actuel, "run_id": v.run_id, **client.get_run(v.run_id).data.metrics}
