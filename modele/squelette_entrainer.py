"""Squelette d'entraînement : copiez-le en modele/entrainer.py, puis complétez les « À FAIRE ».

    python modele/entrainer.py

Ce qu'il fait déjà :
  1. lit votre table dans DuckDB ;
  2. met de côté 20 % des lignes, que le modèle ne verra pas pendant l'apprentissage (validation) ;
  3. entraîne chaque approche de APPROCHES, la mesure sur ces 20 %, et enregistre tout dans MLflow :
     paramètres, scores, rapport par classe, et le modèle (nouvelle version de NOM_MODELE).

Ce que vous faites :
  * dire quelle table, quelle cible, quelles colonnes ;
  * ajouter au moins une approche à comparer ;
  * ajouter la métrique qui compte vraiment pour votre mission, et savoir dire pourquoi.
Rien n'est mis en production ici : c'est promouvoir() (druides.py) qui choisit le champion.
"""

from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

from druides import lire, mlflow_pret

# ------------------------------------------------------------------ À FAIRE : vos données
TABLE = "marts.ma_table"          # la table préparée avec dbt
CIBLE = "ma_cible"                # la colonne à prédire
EXPERIENCE = "mon-equipe"         # le nom de l'expérience dans MLflow
NOM_MODELE = "mon-modele"         # le nom du modèle enregistré (promouvoir() le cherche sous ce nom)


def entrees(df):
    """Ce que voit le modèle. Deux cas, gardez celui qui vous concerne :
    - du TEXTE : une seule chaîne par ligne, par exemple df.objet + " " + df.texte ;
    - des COLONNES chiffrées : df[["colonne_1", "colonne_2"]]."""
    return df["texte"]                                   # À FAIRE


# ------------------------------------------------------------------ les approches à comparer
def premiere_approche_texte():
    """Mots pondérés (TF-IDF) puis régression logistique : la base pour classer du texte."""
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                         LogisticRegression(max_iter=2000, class_weight="balanced"))


def premiere_approche_colonnes():
    """Valeurs manquantes remplacées, mise à l'échelle, puis régression logistique : la base pour des colonnes chiffrées."""
    return make_pipeline(SimpleImputer(strategy="constant", fill_value=-1), StandardScaler(),
                         LogisticRegression(max_iter=2000, class_weight="balanced"))


APPROCHES = {
    # toujours la classe la plus fréquente : le score à battre
    "reference-naive": lambda: DummyClassifier(strategy="most_frequent"),
    "premiere": premiere_approche_texte,                 # ou premiere_approche_colonnes
    # À FAIRE : au moins une autre approche, par exemple
    # "mots-et-caracteres": ...,  (TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)))
    # "boosting": ...,            (HistGradientBoostingClassifier)
}


def mesurer(y_vrai, y_predit, modele, x_validation):
    """Les scores enregistrés dans MLflow. L'exactitude seule ment quand une classe est rare."""
    scores = {"exactitude": accuracy_score(y_vrai, y_predit),
              "f1_macro": f1_score(y_vrai, y_predit, average="macro")}
    # À FAIRE : la métrique qui compte pour votre mission, par exemple
    #   le rappel de la classe qui coûte cher :  recall_score(y_vrai, y_predit, labels=["haute"], average="macro")
    #   la précision moyenne d'une classe rare : average_precision_score(y_vrai, modele.predict_proba(x_validation)[:, 1])
    return scores


# ------------------------------------------------------------------ la boucle (rien à changer)
def main():
    df = lire(f"select * from {TABLE}")
    df = df[df[CIBLE].notna()]
    x, y = entrees(df), df[CIBLE]
    x_tr, x_va, y_tr, y_va = train_test_split(x, y, test_size=0.2, stratify=y, random_state=42)
    print(f"{len(x_tr)} lignes pour apprendre, {len(x_va)} pour valider")
    mlflow = mlflow_pret(EXPERIENCE)
    for nom, fabrique in APPROCHES.items():
        with mlflow.start_run(run_name=nom):
            modele = fabrique().fit(x_tr, y_tr)
            predit = modele.predict(x_va)
            scores = mesurer(y_va, predit, modele, x_va)
            mlflow.log_params({"approche": nom, "table": TABLE, "cible": CIBLE,
                               "n_entrainement": len(x_tr), "n_validation": len(x_va)})
            mlflow.log_metrics(scores)
            mlflow.log_text(classification_report(y_va, predit, digits=3, zero_division=0), "rapport.txt")
            if nom != "reference-naive":
                mlflow.sklearn.log_model(modele, artifact_path="modele", registered_model_name=NOM_MODELE)
            print(f"{nom:22} " + "  ".join(f"{k}={v:.3f}" for k, v in scores.items()))


if __name__ == "__main__":
    main()
