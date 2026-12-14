import json
import unittest
from pathlib import Path

from alternance import filtres
from alternance.models import Offre
from alternance.sources import francetravail, labonnealternance

CFG = json.loads((Path(__file__).parent.parent / "config.json").read_text(encoding="utf-8"))
ANNUAIRE = filtres.Annuaire(CFG["entreprises"])


def offre(titre, entreprise="Thales", description="", debut=""):
    return Offre(source="t", source_id=titre, titre=titre, entreprise=entreprise,
                 description=description, date_debut=debut)


class TestFiltres(unittest.TestCase):
    def test_domaines(self):
        self.assertEqual(filtres.classer_domaines("Alternance Analyste SOC"), ["cyber"])
        self.assertIn("cloud", filtres.classer_domaines("Apprenti ingénieur Cloud AWS"))
        self.assertIn("reseau", filtres.classer_domaines("Alternant administrateur réseaux"))
        self.assertIn("systeme", filtres.classer_domaines("Alternance administrateur systèmes Linux"))
        self.assertEqual(filtres.classer_domaines("Alternance conseiller réseau d'agences"), [])
        self.assertEqual(filtres.classer_domaines("Alternance community manager réseaux sociaux"), [])
        self.assertEqual(filtres.classer_domaines("Alternance chargé de communication sociétale"), [])

    def test_alternance(self):
        self.assertTrue(filtres.est_alternance(offre("Apprenti(e) ingénieur sécurité")))
        self.assertTrue(filtres.est_alternance(offre("Work-study - Cloud engineer")))
        self.assertFalse(filtres.est_alternance(offre("Ingénieur apprentissage automatique")))
        self.assertFalse(filtres.est_alternance(offre("Stage ingénieur réseau")))

    def test_annee(self):
        self.assertEqual(filtres.statut_annee(offre("x", debut="2027-09-01"), 2027), "oui")
        self.assertEqual(filtres.statut_annee(offre("x", debut="2026-09-01"), 2027), "non")
        self.assertEqual(filtres.statut_annee(offre("Alternance rentrée 2027"), 2027), "oui")
        self.assertEqual(filtres.statut_annee(offre("x", description="Démarrage septembre 2026"), 2027), "non")
        self.assertEqual(filtres.statut_annee(offre("x", description="Fondée en 2026"), 2027), "inconnu")
        self.assertEqual(filtres.statut_annee(offre("Alternance 2026-2027"), 2027), "oui")

    def test_groupes(self):
        self.assertEqual(ANNUAIRE.trouver("ORANGE CYBERDEFENSE")["nom"], "Orange")
        self.assertEqual(ANNUAIRE.trouver("L'OREAL")["nom"], "L'Oréal")
        self.assertEqual(ANNUAIRE.trouver("Axians Cloud Builder")["nom"], "Vinci")
        self.assertEqual(ANNUAIRE.trouver("CA-GIP")["nom"], "Crédit Agricole")
        self.assertIsNone(ANNUAIRE.trouver("Accordéon Services"))
        self.assertIsNone(ANNUAIRE.trouver("Totalement Informatique"))

    def test_pipeline(self):
        o = offre("Alternance ingénieur cybersécurité", entreprise="THALES SIX GTS FRANCE")
        self.assertTrue(filtres.enrichir(o, ANNUAIRE, CFG))
        self.assertEqual((o.groupe, o.cac40, o.annee), ("Thales", True, "inconnu"))
        self.assertFalse(filtres.enrichir(offre("Alternance ingénieur réseau", "PME"), ANNUAIRE, CFG))
        strict = dict(CFG, mode_annee="strict")
        self.assertFalse(filtres.enrichir(offre("Alternance SOC"), ANNUAIRE, strict))


class TestDistance(unittest.TestCase):
    def test_haversine(self):
        self.assertAlmostEqual(filtres.distance_km(48.8566, 2.3522, 45.764, 4.8357), 392, delta=5)

    def test_rayon(self):
        regles = dict(CFG, rayon_collecte_km=50)
        proche = offre("Alternance SOC"); proche.lat, proche.lon = 48.89, 2.24  # La Défense
        loin = offre("Alternance SOC"); loin.lat, loin.lon = 45.76, 4.84       # Lyon
        sans = offre("Alternance SOC")
        self.assertTrue(filtres.enrichir(proche, ANNUAIRE, regles))
        self.assertLess(proche.distance_km, 15)
        self.assertFalse(filtres.enrichir(loin, ANNUAIRE, regles))
        self.assertTrue(filtres.enrichir(sans, ANNUAIRE, regles))
        self.assertIsNone(sans.distance_km)


class TestAlerte(unittest.TestCase):
    def test_textes(self):
        from alternance import alerte
        offres = [offre(f"Alternance SOC {i}") for i in range(5)]
        for o in offres:
            o.groupe = "Thales"
        titre, corps = alerte.textes(offres)
        self.assertEqual(titre, "5 nouvelles offres d'alternance")
        self.assertIn("Thales · Alternance SOC 0", corps)
        self.assertIn("… et 2 autres", corps)
        self.assertEqual(alerte.textes(offres[:1])[0], "1 nouvelle offre d'alternance")

    def test_xml_valide(self):
        import xml.dom.minidom
        from pathlib import Path
        from alternance import alerte
        xml.dom.minidom.parseString(alerte._xml_windows('3 offres <&> "x"', "A & B", Path("/tmp/a b.html")))


class TestCourriel(unittest.TestCase):
    def test_construire(self):
        import os
        from unittest import mock
        from alternance import courriel
        offres = [{"groupe": "Thales", "titre": f"Alternance SOC <{i}>", "url": "https://exemple.org/o",
                   "lieu": "Vélizy", "distance_km": 14.2, "domaines": ["cyber"], "cac40": True} for i in range(35)]
        with mock.patch.dict(os.environ, {"MAIL_EXPEDITEUR": "moi@exemple.org", "MAIL_MOT_DE_PASSE": "x"}):
            m = courriel.construire(offres, "https://site.exemple/")
        self.assertEqual(m["To"], "moi@exemple.org")
        self.assertIn("35 nouvelles offres", m["Subject"])
        html = m.get_body(("html",)).get_content()
        self.assertIn("Alternance SOC &lt;0&gt;", html)
        self.assertIn("… et 5 autres", html)
        self.assertIn("https://site.exemple/", html)


class TestSite(unittest.TestCase):
    def test_png(self):
        from alternance.site import _png
        png = _png(32)
        self.assertTrue(png.startswith(b"\x89PNG"))


class TestParseurs(unittest.TestCase):
    def test_lba(self):
        o = labonnealternance._parse({
            "identifier": {"id": "abc"}, "offer": {"title": "Alternance SOC", "description": "d",
                                                   "publication": {"creation": "2026-12-01T10:00:00Z"}},
            "workplace": {"name": "THALES", "brand": None, "legal_name": "THALES SA",
                          "location": {"address": "Paris", "geopoint": {"type": "Point", "coordinates": [2.35, 48.85]}}},
            "contract": {"start": "2027-09-01T00:00:00Z", "type": ["Apprentissage"]},
            "apply": {"url": "https://exemple.org/o"}})
        self.assertEqual((o.entreprise, o.date_debut, o.date_publication), ("THALES", "2027-09-01", "2026-12-01"))
        self.assertEqual((o.lat, o.lon), (48.85, 2.35))
        self.assertIsNone(labonnealternance._parse({"identifier": {}}))

    def test_ft(self):
        o = francetravail._parse({"id": "123ABC", "intitule": "Apprenti réseau",
                                  "entreprise": {"nom": "ORANGE"}, "lieuTravail": {"libelle": "75 - Paris"},
                                  "dateCreation": "2026-12-10T08:00:00.000Z", "natureContrat": "Contrat apprentissage"})
        self.assertIsNone(o.lat)
        self.assertEqual(o.url, "https://candidat.francetravail.fr/offres/recherche/detail/123ABC")
        self.assertEqual(o.entreprise, "ORANGE")


if __name__ == "__main__":
    unittest.main()
