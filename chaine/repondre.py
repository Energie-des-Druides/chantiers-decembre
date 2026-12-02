"""Un passage de la chaîne : envoie les nouveaux tickets au service et remplit la boîte d'envoi.

    python chaine/repondre.py                       # tous les tickets pas encore traités
    MAX_PAR_PASSAGE=5 python chaine/repondre.py     # au plus 5 par passage

La boîte d'envoi (sortie/boite_envoi.jsonl) est la SEULE source de vérité : un ticket qui y figure
est considéré comme traité et ne sera jamais renvoyé au service. Une ligne = un ticket = un brouillon.
Rien n'est envoyé à un client : chaque entrée porte le statut du service (a_valider, ou
a_traiter_par_un_conseiller). On n'y recopie pas le texte du ticket.
"""

import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

BOITE = Path("sortie/boite_envoi.jsonl")
SERVICE_URL = os.environ.get("SERVICE_URL", "http://localhost:8000").rstrip("/")
ERREURS_DE_SUITE_MAX = 3   # le service ou le LLM est probablement en panne : on s'arrête, le prochain passage réessaiera


class ServiceInjoignable(Exception):
    """Le service ne répond pas du tout (conteneur arrêté) : inutile d'insister."""


def deja_traites(boite=BOITE):
    """Identifiants déjà dans la boîte d'envoi. Une ligne illisible (coupure en pleine écriture) est ignorée."""
    if not Path(boite).exists():
        return set()
    traites = set()
    with open(boite, encoding="utf-8") as f:
        for ligne in f:
            try:
                traites.add(json.loads(ligne)["ticket_id"])
            except (json.JSONDecodeError, KeyError):
                continue
    return traites


def ajouter(boite, entree):
    """Ajoute une ligne et force son écriture sur le disque avant de passer au ticket suivant."""
    Path(boite).parent.mkdir(parents=True, exist_ok=True)
    with open(boite, "a", encoding="utf-8") as f:
        f.write(json.dumps(entree, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def lire_tickets(lire):
    """Tickets nouveaux, les plus anciens d'abord (« plus personne n'attend »)."""
    df = lire("select ticket_id, canal, objet, texte from marts.tickets_a_traiter order by date_creation_utc, ticket_id")
    return [
        {"ticket_id": r["ticket_id"], "canal": vide(r["canal"]), "objet": vide(r["objet"]), "texte": vide(r["texte"])}
        for r in df.to_dict("records")
    ]


def vide(valeur):
    return "" if valeur is None or (isinstance(valeur, float) and valeur != valeur) else str(valeur)


def appeler_service(ticket):
    """POST /repondre. Lève ServiceInjoignable si le conteneur ne répond pas, une autre erreur si le service refuse."""
    try:
        retour = requests.post(
            f"{SERVICE_URL}/repondre",
            json={"canal": ticket["canal"], "objet": ticket["objet"], "texte": ticket["texte"]},
            timeout=120,
        )
    except requests.ConnectionError as erreur:
        raise ServiceInjoignable(str(erreur)) from erreur
    retour.raise_for_status()
    return retour.json()


def passage(tickets, appeler, boite=BOITE, maximum=None):
    """Traite les tickets pas encore dans la boîte. Renvoie le décompte du passage."""
    traites = deja_traites(boite)
    nouveaux = [t for t in tickets if t["ticket_id"] not in traites]
    bilan = Counter(deja_traites=len(tickets) - len(nouveaux))
    de_suite = 0
    for ticket in nouveaux[: maximum if maximum is not None else len(nouveaux)]:
        try:
            r = appeler(ticket)
        except ServiceInjoignable:
            bilan["service_injoignable"] += 1
            break
        except requests.RequestException as erreur:
            bilan["erreurs"] += 1
            de_suite += 1
            print(f"  {ticket['ticket_id']} : {type(erreur).__name__}, sera réessayé au prochain passage", file=sys.stderr)
            if de_suite >= ERREURS_DE_SUITE_MAX:
                break
            continue
        de_suite = 0
        ajouter(boite, {
            "ticket_id": ticket["ticket_id"],
            "traite_a": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "statut": r["statut"],
            "categorie": r["categorie"], "urgence": r["urgence"],
            "confiance_categorie": r["confiance_categorie"], "confiance_urgence": r["confiance_urgence"],
            "fiches": r["fiches_utilisees"], "jetons": r["jetons"],
            "reponse": r["reponse"],
        })
        bilan[r["statut"]] += 1
    return bilan


def main():
    from druides import lire

    maximum = int(os.environ["MAX_PAR_PASSAGE"]) if os.environ.get("MAX_PAR_PASSAGE") else None
    tickets = lire_tickets(lire)
    bilan = passage(tickets, appeler_service, maximum=maximum)
    print(f"{len(tickets)} tickets à traiter ; {dict(bilan)}")
    if bilan["service_injoignable"]:
        raise SystemExit(f"service injoignable sur {SERVICE_URL} : conteneur arrêté ? (docker logs druides-service)")
    if bilan["erreurs"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
