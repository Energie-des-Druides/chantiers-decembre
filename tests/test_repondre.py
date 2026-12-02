import json
import tempfile
import unittest
from pathlib import Path

try:
    import requests

    from chaine import repondre
except ImportError:  # requests absent
    repondre = None


def ticket(identifiant, texte="un message"):
    return {"ticket_id": identifiant, "canal": "web", "objet": "", "texte": texte}


def reponse_type(statut="a_valider"):
    return {"statut": statut, "categorie": "Facturation", "urgence": "basse", "confiance_categorie": 0.9,
            "confiance_urgence": 0.8, "fiches_utilisees": ["KB-001"], "jetons": 100, "reponse": "Brouillon"}


@unittest.skipIf(repondre is None, "requests non installé")
class RepondreTests(unittest.TestCase):
    def setUp(self):
        self.boite = Path(tempfile.mkdtemp()) / "boite_envoi.jsonl"
        self.appels = []

        def appeler(t):
            self.appels.append(t["ticket_id"])
            return reponse_type()

        self.appeler = appeler

    def test_un_ticket_ne_recoit_jamais_deux_reponses(self):
        tickets = [ticket("T1"), ticket("T2")]
        repondre.passage(tickets, self.appeler, self.boite)
        repondre.passage(tickets, self.appeler, self.boite)  # même passage rejoué
        self.assertEqual(self.appels, ["T1", "T2"])
        identifiants = [json.loads(l)["ticket_id"] for l in self.boite.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(identifiants, ["T1", "T2"])

    def test_un_ticket_arrive_apres_le_premier_passage(self):
        repondre.passage([ticket("T1")], self.appeler, self.boite)
        repondre.passage([ticket("T1"), ticket("T2")], self.appeler, self.boite)
        self.assertEqual(self.appels, ["T1", "T2"])

    def test_maximum_par_passage(self):
        bilan = repondre.passage([ticket(f"T{i}") for i in range(10)], self.appeler, self.boite, maximum=3)
        self.assertEqual(len(self.appels), 3)
        self.assertEqual(bilan["a_valider"], 3)
        repondre.passage([ticket(f"T{i}") for i in range(10)], self.appeler, self.boite, maximum=3)
        self.assertEqual(len(set(self.appels)), 6)  # le passage suivant reprend où le premier s'est arrêté

    def test_la_boite_ne_contient_pas_le_texte_du_ticket(self):
        repondre.passage([ticket("T1", texte="TEXTE-SECRET-DU-CLIENT")], self.appeler, self.boite)
        contenu = self.boite.read_text(encoding="utf-8")
        self.assertNotIn("TEXTE-SECRET", contenu)
        self.assertEqual(json.loads(contenu)["statut"], "a_valider")

    def test_ticket_renvoye_au_conseiller_est_aussi_marque_traite(self):
        repondre.passage([ticket("T1")], lambda t: reponse_type("a_traiter_par_un_conseiller"), self.boite)
        self.assertEqual(repondre.deja_traites(self.boite), {"T1"})

    def test_service_arrete_stoppe_le_passage_sans_rien_ecrire(self):
        def injoignable(_t):
            raise repondre.ServiceInjoignable("refusé")

        bilan = repondre.passage([ticket("T1"), ticket("T2")], injoignable, self.boite)
        self.assertEqual(bilan["service_injoignable"], 1)
        self.assertFalse(self.boite.exists())

    def test_erreur_sur_un_ticket_n_ecrit_rien_et_sera_reessayee(self):
        etat = {"panne": True}

        def capricieux(t):
            if t["ticket_id"] == "T1" and etat["panne"]:
                raise requests.HTTPError("502")
            return reponse_type()

        bilan = repondre.passage([ticket("T1"), ticket("T2")], capricieux, self.boite)
        self.assertEqual(bilan["erreurs"], 1)
        self.assertEqual(repondre.deja_traites(self.boite), {"T2"})
        etat["panne"] = False
        repondre.passage([ticket("T1"), ticket("T2")], capricieux, self.boite)
        self.assertEqual(repondre.deja_traites(self.boite), {"T1", "T2"})

    def test_trois_erreurs_de_suite_arretent_le_passage(self):
        def toujours_en_panne(_t):
            raise requests.HTTPError("502")

        bilan = repondre.passage([ticket(f"T{i}") for i in range(10)], toujours_en_panne, self.boite)
        self.assertEqual(bilan["erreurs"], repondre.ERREURS_DE_SUITE_MAX)

    def test_une_ligne_coupee_en_pleine_ecriture_est_ignoree(self):
        self.boite.write_text('{"ticket_id": "T1", "statut": "a_valider"}\n{"ticket_id": "T2", "sta', encoding="utf-8")
        self.assertEqual(repondre.deja_traites(self.boite), {"T1"})


if __name__ == "__main__":
    unittest.main()
