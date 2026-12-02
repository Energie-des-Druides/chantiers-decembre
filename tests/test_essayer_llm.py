"""Le script d'essai est testé avec un LLM simulé : on vérifie la plomberie avant de dépenser un vrai appel."""

import json
import tempfile
import unittest
from pathlib import Path

try:
    import joblib
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    from chaine import essayer_llm
    from service import app as service_app
except ImportError:  # fastapi ou scikit-learn absents
    essayer_llm = None

TEXTES = ["facture trop elevee", "facture erreur montant", "coupure de courant", "panne de courant"]


@unittest.skipIf(essayer_llm is None, "dépendances non installées")
class EssayerLlmTests(unittest.TestCase):
    def test_chiffres_non_sources_repere_les_nombres_inventes(self):
        fiches = ["Le délai de réponse est de 5 jours."]
        self.assertEqual(essayer_llm.chiffres_non_sources("Réponse sous 5 jours.", fiches, "ma facture"), [])
        self.assertEqual(
            essayer_llm.chiffres_non_sources("Remboursement de 200 euros sous 5 jours, le 12.", fiches, "ma facture"),
            ["12", "200"],
        )
        self.assertEqual(essayer_llm.chiffres_non_sources("Vous avez écrit 87 ans.", [], "père de 87 ans"), [])

    def test_les_tickets_inventes_incluent_les_pieges(self):
        noms = [t["nom"] for t in essayer_llm.construire_tickets_inventes()]
        self.assertEqual(len(noms), 2 * len(essayer_llm.SITUATIONS) + len(essayer_llm.TICKETS_PIEGES))
        self.assertTrue(any("injection" in nom for nom in noms))

    def test_tickets_reels_tirage_reproductible_et_valeurs_nulles_gerees(self):
        import pandas as pd

        requetes = []

        def faux_lire(sql):
            requetes.append(sql)
            return pd.DataFrame({"ticket_id": ["T1", "T2"], "canal": ["email", None],
                                 "objet": [None, "Facture"], "texte": ["bonjour", "question"],
                                 "categorie": ["Facturation", None], "urgence": ["basse", None]})

        tickets = essayer_llm.tickets_reels(2, "entrainement", faux_lire)
        self.assertIn("hash(ticket_id)", requetes[0])  # même tirage à chaque fois
        self.assertIn("marts.tickets_entrainement", requetes[0])
        self.assertEqual(tickets[0]["objet"], "")
        self.assertEqual(tickets[1]["canal"], "")
        self.assertEqual(tickets[0]["reference"]["urgence"], "basse")
        self.assertIsNone(essayer_llm.tickets_reels(2, "a_traiter", faux_lire)[0]["reference"])

    def test_tickets_reels_par_identifiants(self):
        import pandas as pd

        requetes = []

        def faux_lire(sql):
            requetes.append(sql)
            return pd.DataFrame({"ticket_id": ["T1"], "canal": ["web"], "objet": [""], "texte": ["q"]})

        essayer_llm.tickets_reels(1, "a_traiter", faux_lire, ids=["TCK-1", "SC_2"])
        self.assertIn("ticket_id in ('TCK-1', 'SC_2')", requetes[0])
        with self.assertRaises(ValueError):  # pas d'injection SQL via --ids
            essayer_llm.tickets_reels(1, "a_traiter", faux_lire, ids=["x'); drop table t; --"])

    def test_essayer_avec_llm_simule(self):
        dossier = Path(tempfile.mkdtemp())
        joblib.dump(make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(
            TEXTES, ["facturation", "facturation", "panne", "panne"]), dossier / "categorie.joblib")
        joblib.dump(make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(
            TEXTES, ["basse", "basse", "haute", "haute"]), dossier / "urgence.joblib")
        fiches = dossier / "fiches.json"
        fiches.write_text(json.dumps([{"fiche_id": "KB-100", "contenu": "Pour une coupure de courant, appelez le 0 800 00 00 00."}]),
                          encoding="utf-8")
        service_app.DOSSIER_MODELES, service_app.FICHIER_FICHES = dossier, fiches
        service_app.JOURNAL = dossier / "appels.jsonl"
        service_app.etat = service_app.Etat()
        service_app.appeler_llm = lambda messages: ("Appelez le 0 800 00 00 00 ou le 3631.", 50)
        service_app.charger()

        resultats = essayer_llm.essayer(
            [essayer_llm.ticket("coupure", "Coupure", "plus de courant depuis ce matin"),
             essayer_llm.ticket("hors sujet", "x", "zzz qqq", canal="email")], service_app)
        self.assertEqual(resultats[0]["statut"], "a_valider")
        self.assertEqual(resultats[0]["chiffres_non_sources"], ["3631"])
        self.assertIn("evaluation", resultats[0])
        self.assertEqual(resultats[1]["statut"], "a_traiter_par_un_conseiller")


if __name__ == "__main__":
    unittest.main()
