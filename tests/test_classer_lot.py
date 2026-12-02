import unittest

try:
    import json
    import tempfile
    from pathlib import Path

    import joblib
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    from chaine import classer_lot
    from service import app as service_app
except ImportError:  # dépendances absentes
    classer_lot = None


def ligne(canal="web", appel=False, fiches=(), scores=(), urgence="normale", categorie="Facturation",
          conf_cat=0.9, conf_urg=0.9, ms=2.0):
    return {"canal": canal, "appel": appel, "categorie": categorie, "urgence": urgence,
            "conf_categorie": conf_cat, "conf_urgence": conf_urg,
            "fiches": list(fiches), "scores": list(scores), "ms": ms}


@unittest.skipIf(classer_lot is None, "dépendances non installées")
class ClasserLotTests(unittest.TestCase):
    def test_resume_repartit_telephone_sans_fiche_et_llm(self):
        lignes = [
            ligne(canal="telephone", appel=True),
            ligne(fiches=["KB-001"], scores=[0.3]),
            ligne(fiches=["KB-051", "KB-001"], scores=[0.25, 0.2], urgence="haute"),
            ligne(),  # web mais aucune fiche
        ]
        r = classer_lot.resumer(lignes, prix_par_million=0.10, jetons_par_reponse=1000)
        self.assertEqual(r["tickets"], 4)
        self.assertEqual(r["telephone_vers_conseiller"], 1)
        self.assertEqual(r["sans_fiche_vers_conseiller"], 1)
        self.assertEqual(r["partiraient_au_llm"], 2)
        self.assertEqual(r["part_llm"], "50.0 %")
        self.assertEqual(r["part_haute"], "25.0 %")
        # 2 réponses x 1000 jetons x 0,10 USD par million
        self.assertAlmostEqual(r["cout_estime_usd"], 0.0002)

    def test_repere_les_reponses_appuyees_sur_une_fiche_non_verifiee(self):
        lignes = [ligne(fiches=["KB-051"], scores=[0.3]), ligne(fiches=["KB-001"], scores=[0.3])]
        r = classer_lot.resumer(lignes)
        self.assertEqual(r["reponses_avec_fiche_non_verifiee"], 1)
        self.assertEqual(r["part_fiche_non_verifiee"], "50.0 %")
        self.assertEqual(r["fiches_les_plus_utilisees"][0][1], 1)

    def test_tickets_peu_surs(self):
        r = classer_lot.resumer([ligne(conf_cat=0.4), ligne()])
        self.assertEqual(r["part_incertains"], "50.0 %")

    def test_lot_vide_ne_plante_pas(self):
        r = classer_lot.resumer([])
        self.assertEqual(r["tickets"], 0)
        self.assertIsNone(r["latence_ms_mediane"])
        self.assertEqual(r["part_llm"], "n/a")

    def test_passer_le_lot_avec_le_vrai_service(self):
        textes = ["facture trop elevee", "facture erreur montant", "coupure de courant", "panne de courant"]
        dossier = Path(tempfile.mkdtemp())
        joblib.dump(make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(
            textes, ["facturation", "facturation", "panne", "panne"]), dossier / "categorie.joblib")
        joblib.dump(make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(
            textes, ["basse", "basse", "haute", "haute"]), dossier / "urgence.joblib")
        fiches = dossier / "fiches.json"
        fiches.write_text(json.dumps([{"fiche_id": "KB-100", "contenu": "Pour contester une facture, répondez au courrier."}]),
                          encoding="utf-8")
        service_app.DOSSIER_MODELES, service_app.FICHIER_FICHES = dossier, fiches
        service_app.etat = service_app.Etat()
        service_app.charger()
        tickets = [
            {"canal": "web", "objet": "", "texte": "je veux contester ma facture"},
            {"canal": "telephone", "objet": "", "texte": "Client demande à contester sa facture"},
            {"canal": "", "objet": "", "texte": "zzz qqq"},
        ]
        lignes = classer_lot.passer_le_lot(tickets, service_app)
        r = classer_lot.resumer(lignes)
        self.assertEqual(r["tickets"], 3)
        self.assertEqual(r["telephone_vers_conseiller"], 1)
        self.assertEqual(r["partiraient_au_llm"], 1)
        self.assertEqual(r["sans_fiche_vers_conseiller"], 1)
        self.assertIn("(vide)", r["par_canal"])

    def test_aucun_texte_dans_le_resume(self):
        r = classer_lot.resumer([ligne(fiches=["KB-001"], scores=[0.3])])
        self.assertNotIn("texte", " ".join(r))


if __name__ == "__main__":
    unittest.main()
