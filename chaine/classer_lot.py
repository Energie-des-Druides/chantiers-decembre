"""Passe TOUS les tickets de marts.tickets_a_traiter dans le service, sans appeler le LLM.

    python chaine/classer_lot.py                 # tous les tickets à traiter
    python chaine/classer_lot.py --limite 200    # un échantillon

Il classe chaque ticket avec les champions, cherche les fiches, et dit ce qui se passerait en
production : combien partiraient au LLM, combien iraient à un conseiller, avec quelle confiance,
quelles fiches serviraient, et ce que ça coûterait. Aucun appel externe, aucun texte affiché.
"""

import os
import statistics
import sys
import time
from collections import Counter

os.environ.setdefault("DOSSIER_MODELES", "service/modeles")
os.environ.setdefault("FICHIER_FICHES", "service/donnees/fiches_publiables.json")
os.environ.setdefault("JOURNAL_APPELS", "logs/appels_lot.jsonl")

# Fiches client dont la source n'est pas vérifiable (registre.md, section C, entrée du 2026-12-01)
FICHES_SOURCE_NON_VERIFIEE = {
    "KB-003", "KB-013", "KB-020", "KB-031", "KB-041", "KB-051",
    "KB-054", "KB-055", "KB-060", "KB-070", "KB-071", "KB-082",
}
JETONS_PAR_REPONSE = 857   # mesuré : 1 714 jetons pour 2 réponses (essai du 2 décembre)


def vide_si_absent(valeur):
    return "" if valeur is None or (isinstance(valeur, float) and valeur != valeur) else str(valeur)


def passer_le_lot(tickets, service_app):
    """Une ligne de résultat par ticket (aucun texte conservé)."""
    lignes = []
    for t in tickets:
        entree = service_app.texte_ticket(t["canal"], t["objet"], t["texte"])
        debut = time.perf_counter()
        r = service_app.classer_ticket(entree)
        est_appel = service_app.canal_telephone(t["canal"])
        fiches = [] if est_appel else service_app.etat.index.chercher(entree)
        lignes.append({
            "canal": t["canal"] or "(vide)", "appel": est_appel,
            "categorie": r["categorie"], "urgence": r["urgence"],
            "conf_categorie": r["confiance_categorie"], "conf_urgence": r["confiance_urgence"],
            "fiches": [f["fiche_id"] for f in fiches], "scores": [f["score"] for f in fiches],
            "ms": (time.perf_counter() - debut) * 1000,
        })
    return lignes


def pourcent(part, total):
    return f"{100 * part / total:.1f} %" if total else "n/a"


def resumer(lignes, prix_par_million=0.0, jetons_par_reponse=JETONS_PAR_REPONSE):
    """Chiffres de synthèse du lot (dictionnaire, affichable)."""
    n = len(lignes)
    appels = [l for l in lignes if l["appel"]]
    ecrits = [l for l in lignes if not l["appel"]]
    avec_fiche = [l for l in ecrits if l["fiches"]]
    sans_fiche = [l for l in ecrits if not l["fiches"]]
    usage = Counter(i for l in avec_fiche for i in l["fiches"])
    fragiles = [l for l in avec_fiche if set(l["fiches"]) & FICHES_SOURCE_NON_VERIFIEE]
    latences = sorted(l["ms"] for l in lignes)
    incertains = [l for l in lignes if min(l["conf_categorie"], l["conf_urgence"]) < 0.5]
    meilleurs_scores = [max(l["scores"]) for l in avec_fiche]
    return {
        "tickets": n,
        "par_canal": dict(Counter(l["canal"] for l in lignes)),
        "telephone_vers_conseiller": len(appels),
        "sans_fiche_vers_conseiller": len(sans_fiche),
        "partiraient_au_llm": len(avec_fiche),
        "part_llm": pourcent(len(avec_fiche), n),
        "par_categorie": dict(Counter(l["categorie"] for l in lignes).most_common()),
        "par_urgence": dict(Counter(l["urgence"] for l in lignes).most_common()),
        "part_haute": pourcent(sum(1 for l in lignes if l["urgence"] == "haute"), n),
        "confiance_mediane_categorie": round(statistics.median(l["conf_categorie"] for l in lignes), 3) if n else None,
        "confiance_mediane_urgence": round(statistics.median(l["conf_urgence"] for l in lignes), 3) if n else None,
        "part_incertains": pourcent(len(incertains), n),
        "score_fiche_median": round(statistics.median(meilleurs_scores), 3) if meilleurs_scores else None,
        "fiches_les_plus_utilisees": usage.most_common(5),
        "reponses_avec_fiche_non_verifiee": len(fragiles),
        "part_fiche_non_verifiee": pourcent(len(fragiles), len(avec_fiche)),
        "latence_ms_mediane": round(statistics.median(latences), 1) if latences else None,
        "latence_ms_p95": round(latences[int(0.95 * (len(latences) - 1))], 1) if latences else None,
        "cout_estime_usd": round(len(avec_fiche) * jetons_par_reponse * prix_par_million / 1_000_000, 6),
        "cout_par_reponse_usd": round(jetons_par_reponse * prix_par_million / 1_000_000, 8),
    }


def afficher(resume):
    print(f"\n{resume['tickets']} tickets passés dans le service (aucun appel LLM)\n")
    print(f"canaux                         : {resume['par_canal']}")
    print(f"téléphone -> conseiller        : {resume['telephone_vers_conseiller']}")
    print(f"sans fiche -> conseiller       : {resume['sans_fiche_vers_conseiller']}")
    print(f"partiraient au LLM             : {resume['partiraient_au_llm']} ({resume['part_llm']})")
    print(f"catégories                     : {resume['par_categorie']}")
    print(f"urgences                       : {resume['par_urgence']}  (haute : {resume['part_haute']})")
    print(f"confiance médiane              : catégorie {resume['confiance_mediane_categorie']}, urgence {resume['confiance_mediane_urgence']}")
    print(f"tickets peu sûrs (confiance <0,5): {resume['part_incertains']}")
    print(f"score médian de la meilleure fiche: {resume['score_fiche_median']}")
    print(f"fiches les plus utilisées      : {resume['fiches_les_plus_utilisees']}")
    print(f"réponses appuyées sur une fiche à source non vérifiée : {resume['reponses_avec_fiche_non_verifiee']} ({resume['part_fiche_non_verifiee']})")
    print(f"latence classification         : médiane {resume['latence_ms_mediane']} ms, p95 {resume['latence_ms_p95']} ms")
    print(f"coût estimé de ce lot          : {resume['cout_estime_usd']} USD ({resume['cout_par_reponse_usd']} USD par réponse,"
          f" {JETONS_PAR_REPONSE} jetons/réponse mesurés)")


def main():
    from druides import lire
    from service import app as service_app

    limite = int(sys.argv[sys.argv.index("--limite") + 1]) if "--limite" in sys.argv else None
    service_app.charger()
    if len(service_app.etat.modeles) < 2 or not service_app.etat.index.fiches:
        raise SystemExit("modèles ou fiches absents : lancer modele/entrainer.py et chaine/exporter_fiches.py")
    df = lire("select ticket_id, canal, objet, texte from marts.tickets_a_traiter order by hash(ticket_id)"
              + (f" limit {limite}" if limite else ""))
    tickets = [{"canal": vide_si_absent(r["canal"]), "objet": vide_si_absent(r["objet"]), "texte": vide_si_absent(r["texte"])}
               for r in df.to_dict("records")]
    afficher(resumer(passer_le_lot(tickets, service_app), float(os.environ.get("PRIX_PAR_MILLION_JETONS", "0"))))


if __name__ == "__main__":
    main()
