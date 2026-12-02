"""Relecture : affiche, pour chaque brouillon de la boîte d'envoi, le ticket auquel il répond et les fiches utilisées.

    python chaine/relire.py            # tous les brouillons
    python chaine/relire.py --n 5      # les 5 derniers

Le texte du ticket est relu dans DuckDB et ne fait qu'ENTRER à l'écran : il n'est écrit nulle part.
Sert à remplir la grille R9 (fidèle aux fiches ? ton ? répond à la question ?).
"""

import argparse
import json
from pathlib import Path

from chaine.repondre import BOITE, vide

FICHES = Path("service/donnees/fiches_publiables.json")


def lire_boite(boite=BOITE):
    if not Path(boite).exists():
        return []
    lignes = []
    for ligne in open(boite, encoding="utf-8"):
        try:
            lignes.append(json.loads(ligne))
        except json.JSONDecodeError:
            continue
    return lignes


def formater(entree, ticket, fiches, largeur_fiche=500):
    """Texte à afficher pour un brouillon. `ticket` peut être None (ticket introuvable)."""
    sortie = [f"=== {entree['ticket_id']}  [{entree['statut']}]  {entree['categorie']} / {entree['urgence']}"
              f"  (confiance {entree['confiance_categorie']} / {entree['confiance_urgence']})"]
    if ticket:
        sortie += [f"--- TICKET ({ticket['canal'] or 'canal ?'}) {ticket['objet']}".rstrip(), ticket["texte"]]
    else:
        sortie.append("--- TICKET introuvable dans marts.tickets_a_traiter")
    for fiche_id in entree["fiches"]:
        contenu = fiches.get(fiche_id, "(fiche absente de l'export)")
        sortie.append(f"--- FICHE {fiche_id} : {contenu[:largeur_fiche]}")
    sortie += ["--- BROUILLON", entree["reponse"], ""]
    return "\n".join(sortie)


def main():
    from druides import lire

    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=None, help="ne montrer que les n derniers")
    args = parser.parse_args()
    entrees = lire_boite()
    if args.n:
        entrees = entrees[-args.n:]
    df = lire("select ticket_id, canal, objet, texte from marts.tickets_a_traiter")
    tickets = {r["ticket_id"]: {k: vide(r[k]) for k in ("canal", "objet", "texte")} for r in df.to_dict("records")}
    fiches = {f["fiche_id"]: f["contenu"] for f in json.loads(FICHES.read_text(encoding="utf-8"))}
    for entree in entrees:
        print(formater(entree, tickets.get(entree["ticket_id"]), fiches))


if __name__ == "__main__":
    main()
