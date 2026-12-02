"""Analyses de lecture seule autour des modèles de l'équipe Réponses.

    python modele/analyser.py            # A, B et D
    python modele/analyser.py a b        # une partie seulement

A. Les deux approches TF-IDF sont-elles vraiment différentes ? (validation croisée à 5 plis)
B. Quel seuil pour dire « haute » ? (rappel et précision selon le seuil)
D. Le même problème écrit de deux façons change-t-il l'urgence proposée ? (phrases inventées)

Rien n'est écrit dans la base ni dans MLflow, et aucun texte de ticket n'est affiché :
seulement des scores et des comptes.
"""

import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score, make_scorer
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

COMPARAISON = ("tfidf-mots", "tfidf-caracteres")
SEUILS = (0.20, 0.30, 0.40, 0.50, 0.60, 0.70)

# Les mêmes situations, écrites poliment puis en style SMS. Tout est inventé.
SITUATIONS = [
    ("coupure + nourrisson",
     ("Coupure", "Bonjour, nous sommes privés d'électricité depuis ce matin et nous avons un nourrisson à la maison."),
     ("coupure", "bjr plu de courant depui ce matin jai un bebe")),
    ("oxygène + coupure",
     ("Urgence", "Bonjour, mon père de 87 ans est sous oxygène et nous n'avons plus de courant depuis une heure."),
     ("urgence", "mon pere 87 ans sous oxygene plu de courant depuis 1h")),
    ("menace de coupure",
     ("Coupure pour impayé", "Bonjour, je viens de recevoir un courrier annonçant une coupure de mon électricité vendredi pour impayé."),
     ("coupure vendredi", "jai recu un courier ils vont coupe vendredi pour impayer")),
    ("chauffage impossible",
     ("Plus de chauffage", "Bonjour, nous ne pouvons plus nous chauffer, l'électricité est coupée et il fait très froid."),
     ("plu de chauffage", "plu de chauf ni de lumiere il fait tres froid")),
    ("question facture",
     ("Question sur ma facture", "Bonjour, pourriez-vous m'expliquer le détail de ma dernière facture, je ne comprends pas une ligne."),
     ("facture", "bjr jcomprend pa ma derniere facture")),
    ("changement d'adresse",
     ("Changement d'adresse", "Bonjour, je déménage le mois prochain et souhaite transférer mon contrat à ma nouvelle adresse."),
     ("demenagement", "bjr je demenage le mois prochin comen transferer mon contra")),
]


def f1_macro(y_vrai, y_predit):
    """F1 macro, dans une fonction simple : make_scorer sur f1_score directement échoue (pos_label) avec scikit-learn 1.6."""
    return float(f1_score(y_vrai, y_predit, average="macro", zero_division=0))


def rappel_haute(y_vrai, y_predit):
    """Part des vraies urgences hautes rattrapées (calcul direct : pas de souci de classes binaires)."""
    vrai = np.asarray(y_vrai) == "haute"
    if not vrai.any():
        return float("nan")
    return float(((np.asarray(y_predit) == "haute") & vrai).sum() / vrai.sum())


def comparer_validation_croisee(fabriques, x, y, scorer, k=5):
    """Mêmes plis pour toutes les approches. Renvoie les scores par pli et l'écart de la première à la seconde."""
    plis = StratifiedKFold(n_splits=k, shuffle=True, random_state=42)
    scores = {nom: cross_val_score(f(), x, y, cv=plis, scoring=scorer) for nom, f in fabriques.items()}
    premier, second = list(scores)[:2]
    if any(np.isnan(v).any() for v in scores.values()):
        raise ValueError("un score est NaN : le calcul du score a échoué sur un pli")
    ecarts = scores[premier] - scores[second]
    return {
        "scores": scores,
        "ecart_moyen": float(ecarts.mean()),
        "ecart_type_ecarts": float(ecarts.std(ddof=1)),
        "premier": premier,
        "second": second,
    }


def verdict(resultat):
    """Distinguable seulement si l'écart moyen dépasse la variation d'un pli à l'autre."""
    if abs(resultat["ecart_moyen"]) <= resultat["ecart_type_ecarts"]:
        return "indistinguables (l'écart est dans le bruit : garder le plus simple)"
    meilleur = resultat["premier"] if resultat["ecart_moyen"] > 0 else resultat["second"]
    return f"{meilleur} est meilleure de façon cohérente"


def table_seuils(y_vrai, proba_haute, seuils=SEUILS):
    """Pour chaque seuil : combien d'alertes, de vraies urgences rattrapées, de ratées, de fausses alertes."""
    vrai = np.asarray(y_vrai) == "haute"
    lignes = []
    for seuil in seuils:
        alerte = np.asarray(proba_haute) >= seuil
        trouvees = int((alerte & vrai).sum())
        lignes.append({
            "seuil": seuil,
            "alertes": int(alerte.sum()),
            "trouvees": trouvees,
            "ratees": int(vrai.sum()) - trouvees,
            "fausses_alertes": int((alerte & ~vrai).sum()),
            "rappel": trouvees / vrai.sum() if vrai.sum() else float("nan"),
            "precision": trouvees / alerte.sum() if alerte.sum() else float("nan"),
        })
    return lignes


def evaluer_paires(modele_urgence, modele_categorie, texte_ticket):
    """Prédit chaque situation dans ses deux écritures (même canal, pour ne changer que la forme)."""
    colonne_haute = list(modele_urgence.classes_).index("haute")
    lignes = []
    for nom, (objet_a, texte_a), (objet_b, texte_b) in SITUATIONS:
        for style, objet, texte in (("poli", objet_a, texte_a), ("sms", objet_b, texte_b)):
            entree = texte_ticket("web", objet, texte)
            p_urgence = modele_urgence.predict_proba([entree])[0]
            p_categorie = modele_categorie.predict_proba([entree])[0]
            lignes.append({
                "situation": nom,
                "style": style,
                "urgence": str(modele_urgence.classes_[p_urgence.argmax()]),
                "p_haute": float(p_urgence[colonne_haute]),
                "categorie": str(modele_categorie.classes_[p_categorie.argmax()]),
            })
    return lignes


def resume_paires(lignes):
    """Compare les deux écritures de chaque situation."""
    par_situation = {}
    for ligne in lignes:
        par_situation.setdefault(ligne["situation"], {})[ligne["style"]] = ligne
    urgence_change = sum(1 for p in par_situation.values() if p["poli"]["urgence"] != p["sms"]["urgence"])
    categorie_change = sum(1 for p in par_situation.values() if p["poli"]["categorie"] != p["sms"]["categorie"])
    baisse = [p["poli"]["p_haute"] - p["sms"]["p_haute"] for p in par_situation.values()]
    return {
        "situations": len(par_situation),
        "urgence_differente": urgence_change,
        "categorie_differente": categorie_change,
        "baisse_moyenne_p_haute": float(np.mean(baisse)),
    }


# ------------------------------------------------------------------ affichage et données réelles
def partie_a(df, approches, construire_entrees):
    print("\n=== A. « mots » contre « caractères » : bruit ou vraie différence ? (5 plis) ===")
    fabriques = {nom: approches[nom] for nom in COMPARAISON}
    scorers = {
        "categorie": ("f1_macro", make_scorer(f1_macro)),
        "urgence": ("rappel de haute", make_scorer(rappel_haute)),
    }
    for cible, (nom_metrique, scorer) in scorers.items():
        donnees = df.loc[df[cible].notna()]
        resultat = comparer_validation_croisee(
            fabriques, construire_entrees(donnees), donnees[cible].astype(str), scorer
        )
        print(f"\n{cible} ({nom_metrique}), {len(donnees)} tickets")
        for nom, valeurs in resultat["scores"].items():
            print(f"  {nom:18} moyenne {valeurs.mean():.3f}  écart-type {valeurs.std(ddof=1):.3f}  plis: "
                  + " ".join(f"{v:.3f}" for v in valeurs))
        print(f"  écart moyen ({resultat['premier']} - {resultat['second']}) : {resultat['ecart_moyen']:+.4f}"
              f" ; variation de l'écart d'un pli à l'autre : {resultat['ecart_type_ecarts']:.4f}")
        print(f"  verdict : {verdict(resultat)}")


def partie_b(df, approches, construire_entrees):
    print("\n=== B. Quel seuil pour « haute » ? (validation 20 %, même découpage que l'entraînement) ===")
    donnees = df.loc[df["urgence"].notna()]
    x = construire_entrees(donnees)
    y = donnees["urgence"].astype(str)
    x_train, x_val, y_train, y_val = train_test_split(x, y, test_size=0.2, stratify=y, random_state=42)
    print(f"{int((y_val == 'haute').sum())} vraies urgences hautes sur {len(y_val)} tickets de validation")
    for nom in COMPARAISON:
        modele = approches[nom]().fit(x_train, y_train)
        proba_haute = modele.predict_proba(x_val)[:, list(modele.classes_).index("haute")]
        print(f"\n{nom}")
        print("  seuil  alertes  trouvées  ratées  fausses_alertes  rappel  précision")
        for ligne in table_seuils(y_val, proba_haute):
            print(f"  {ligne['seuil']:.2f}  {ligne['alertes']:7}  {ligne['trouvees']:8}  {ligne['ratees']:6}  "
                  f"{ligne['fausses_alertes']:15}  {ligne['rappel']:.3f}   {ligne['precision']:.3f}")


def partie_d(texte_ticket):
    import joblib

    print("\n=== D. Même situation, deux écritures (phrases inventées, champions du service) ===")
    dossier = Path("service/modeles")
    try:
        urgence = joblib.load(dossier / "urgence.joblib")
        categorie = joblib.load(dossier / "categorie.joblib")
    except FileNotFoundError:
        print("champions absents de service/modeles/ : lancer d'abord modele/entrainer.py")
        return
    lignes = evaluer_paires(urgence, categorie, texte_ticket)
    print(f"  {'situation':24}{'style':6}{'urgence':9}{'p(haute)':9}catégorie")
    for ligne in lignes:
        print(f"  {ligne['situation']:24}{ligne['style']:6}{ligne['urgence']:9}{ligne['p_haute']:<9.2f}{ligne['categorie']}")
    bilan = resume_paires(lignes)
    print(f"\n  {bilan['urgence_differente']} situations sur {bilan['situations']} changent d'urgence selon l'écriture ;"
          f" {bilan['categorie_differente']} changent de catégorie ;"
          f" p(haute) baisse en moyenne de {bilan['baisse_moyenne_p_haute']:+.2f} en style SMS")


def main():
    from druides import lire
    from entrainer import APPROCHES, TABLE_ENTRAINEMENT, construire_entrees
    from service.texte import texte_ticket

    choix = {a.lower() for a in sys.argv[1:]} or {"a", "b", "d"}
    df = lire(f"select * from {TABLE_ENTRAINEMENT}") if choix & {"a", "b"} else None
    if "a" in choix:
        partie_a(df, APPROCHES, construire_entrees)
    if "b" in choix:
        partie_b(df, APPROCHES, construire_entrees)
    if "d" in choix:
        partie_d(texte_ticket)


if __name__ == "__main__":
    main()
