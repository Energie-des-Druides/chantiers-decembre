import json
import tempfile
import unittest
from pathlib import Path

try:
    from chaine import relire
except ImportError:  # requests absent
    relire = None

ENTREE = {"ticket_id": "T1", "statut": "a_valider", "categorie": "Facturation", "urgence": "basse",
          "confiance_categorie": 0.9, "confiance_urgence": 0.8, "fiches": ["KB-001", "KB-999"], "reponse": "Brouillon"}


@unittest.skipIf(relire is None, "requests non installé")
class RelireTests(unittest.TestCase):
    def test_affiche_ticket_fiches_et_brouillon(self):
        texte = relire.formater(ENTREE, {"canal": "web", "objet": "Facture", "texte": "MESSAGE-CLIENT"},
                                {"KB-001": "contenu de la fiche"})
        for attendu in ("MESSAGE-CLIENT", "contenu de la fiche", "Brouillon", "KB-999", "absente de l'export"):
            self.assertIn(attendu, texte)

    def test_ticket_introuvable_ne_plante_pas(self):
        self.assertIn("introuvable", relire.formater(ENTREE, None, {}))

    def test_lire_boite_ignore_ligne_coupee(self):
        boite = Path(tempfile.mkdtemp()) / "b.jsonl"
        boite.write_text(json.dumps(ENTREE) + "\n{coupé", encoding="utf-8")
        self.assertEqual(len(relire.lire_boite(boite)), 1)


if __name__ == "__main__":
    unittest.main()
