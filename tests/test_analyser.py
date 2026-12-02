import unittest

try:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import make_scorer
    from sklearn.pipeline import make_pipeline

    from modele import analyser
    from service.texte import texte_ticket
except ImportError:  # scikit-learn absent
    analyser = None


@unittest.skipIf(analyser is None, "scikit-learn non installé")
class AnalyserTests(unittest.TestCase):
    def test_table_seuils_compte_alertes_ratees_et_fausses_alertes(self):
        y = ["haute", "haute", "basse", "basse"]
        proba = [0.9, 0.4, 0.6, 0.1]
        lignes = {ligne["seuil"]: ligne for ligne in analyser.table_seuils(y, proba, seuils=(0.5, 0.3))}
        self.assertEqual(lignes[0.5]["alertes"], 2)
        self.assertEqual(lignes[0.5]["trouvees"], 1)
        self.assertEqual(lignes[0.5]["ratees"], 1)
        self.assertEqual(lignes[0.5]["fausses_alertes"], 1)
        self.assertAlmostEqual(lignes[0.5]["rappel"], 0.5)
        self.assertEqual(lignes[0.3]["ratees"], 0)  # abaisser le seuil rattrape plus d'urgences...
        self.assertEqual(lignes[0.3]["fausses_alertes"], 1)

    def test_table_seuils_sans_alerte_ne_divise_pas_par_zero(self):
        ligne = analyser.table_seuils(["haute", "basse"], [0.1, 0.1], seuils=(0.9,))[0]
        self.assertEqual(ligne["alertes"], 0)
        self.assertTrue(np.isnan(ligne["precision"]))

    def test_verdict_bruit_ou_difference(self):
        bruit = {"ecart_moyen": 0.004, "ecart_type_ecarts": 0.01, "premier": "a", "second": "b"}
        net = {"ecart_moyen": 0.05, "ecart_type_ecarts": 0.01, "premier": "a", "second": "b"}
        self.assertIn("indistinguables", analyser.verdict(bruit))
        self.assertIn("a est meilleure", analyser.verdict(net))

    def test_validation_croisee_utilise_les_memes_plis_pour_les_deux_approches(self):
        x = ["coupure courant urgence", "facture montant erreur", "question detail contrat"] * 20
        y = ["haute", "basse", "normale"] * 20
        fabriques = {
            "a": lambda: make_pipeline(TfidfVectorizer(), LogisticRegression()),
            "b": lambda: make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3)), LogisticRegression()),
        }
        scorer = make_scorer(analyser.rappel_haute)
        resultat = analyser.comparer_validation_croisee(fabriques, x, y, scorer, k=5)
        self.assertEqual(len(resultat["scores"]["a"]), 5)
        self.assertEqual(len(resultat["scores"]["b"]), 5)
        self.assertEqual((resultat["premier"], resultat["second"]), ("a", "b"))
        for valeurs in resultat["scores"].values():
            self.assertFalse(np.isnan(valeurs).any())
            self.assertTrue(((0 <= valeurs) & (valeurs <= 1)).all())

    def test_rappel_haute_calcul_direct(self):
        self.assertAlmostEqual(analyser.rappel_haute(["haute", "haute", "basse"], ["haute", "basse", "haute"]), 0.5)
        self.assertTrue(np.isnan(analyser.rappel_haute(["basse"], ["basse"])))

    def test_un_score_nan_fait_echouer_au_lieu_de_passer_en_silence(self):
        scorer = make_scorer(lambda y, p: float("nan"))
        fabriques = {"a": lambda: make_pipeline(TfidfVectorizer(), LogisticRegression()),
                     "b": lambda: make_pipeline(TfidfVectorizer(), LogisticRegression())}
        x = ["coupure courant", "facture erreur"] * 15
        with self.assertRaises(ValueError):
            analyser.comparer_validation_croisee(fabriques, x, ["haute", "basse"] * 15, scorer, k=3)

    def test_parties_a_et_b_s_executent_de_bout_en_bout_sans_nan(self):
        import contextlib
        import io
        import random

        import pandas as pd

        random.seed(1)
        mots = {"haute": "coupure courant urgence bebe", "normale": "contrat compteur releve", "basse": "question facture detail"}
        categories = {"haute": "Coupure", "normale": "Releve", "basse": "Facturation"}
        urgences = [random.choice(list(mots)) for _ in range(150)]
        df = pd.DataFrame({
            "canal": "web", "objet": "x",
            "texte": [f"{mots[u]} {i % 5}" for i, u in enumerate(urgences)],
            "urgence": urgences, "categorie": [categories[u] for u in urgences],
        })
        construire = lambda d: [texte_ticket(a, b, c) for a, b, c in zip(d["canal"], d["objet"], d["texte"])]
        approches = {
            "tfidf-mots": lambda: make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=300)),
            "tfidf-caracteres": lambda: make_pipeline(
                TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)), LogisticRegression(max_iter=300)),
        }
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            analyser.partie_a(df, approches, construire)
            analyser.partie_b(df, approches, construire)
        texte = sortie.getvalue()
        self.assertIn("verdict", texte)
        self.assertIn("fausses_alertes", texte)
        self.assertNotIn("nan", texte.lower().replace("indistinguables", ""))

    def test_paires_donnent_deux_lignes_par_situation_et_un_resume(self):
        x = ["coupure courant bebe", "facture question detail"] * 20
        urgence = make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(x, ["haute", "basse"] * 20)
        categorie = make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(x, ["Coupure", "Facturation"] * 20)
        lignes = analyser.evaluer_paires(urgence, categorie, texte_ticket)
        self.assertEqual(len(lignes), 2 * len(analyser.SITUATIONS))
        bilan = analyser.resume_paires(lignes)
        self.assertEqual(bilan["situations"], len(analyser.SITUATIONS))
        self.assertIn("baisse_moyenne_p_haute", bilan)

    def test_les_situations_sont_inventees_et_sans_identifiant(self):
        for _nom, (_o1, t1), (_o2, t2) in analyser.SITUATIONS:
            for texte in (t1, t2):
                self.assertNotRegex(texte, r"\bC\d{6}\b|SC-\d+|@")


if __name__ == "__main__":
    unittest.main()
