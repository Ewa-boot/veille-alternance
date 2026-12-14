"""Offres FICTIVES servant uniquement à prévisualiser le tableau de bord."""
from .models import Offre


def offres_demo(annee: int) -> list[Offre]:
    a = annee
    brut = [
        ("Alternance – Analyste SOC (H/F)", "Orange Cyberdefense", "La Défense (92)", f"{a}-09-01", "labonnealternance", 48.8919, 2.2380),
        ("Apprenti(e) Ingénieur Cloud Azure", "Société Générale", "Paris (75)", "", "francetravail", 48.8566, 2.3522),
        ("Alternant administrateur systèmes Linux", "Thales", "Vélizy-Villacoublay (78)", f"{a}-09-15", "labonnealternance", 48.7826, 2.1936),
        ("Alternance Ingénieur réseaux et télécoms", "Airbus Defence and Space", "Toulouse (31)", "", "francetravail", 43.6047, 1.4442),
        ("Apprentissage – Ingénieur DevSecOps", "Capgemini", "Lyon (69)", f"{a}-10-01", "labonnealternance", 45.764, 4.8357),
        ("Alternance Pentester junior", "BNP Paribas", "Montreuil (93)", "", "francetravail", 48.8638, 2.4485),
        (f"Alternance {a} – Technicien support informatique", "Safran", "Île-de-France", "", "francetravail", None, None),
        ("Contrat de professionnalisation – Administrateur réseau", "SNCF", "Lille (59)", f"{a}-09-01", "labonnealternance", 50.6292, 3.0573),
        ("Apprenti Ingénieur Kubernetes / OpenShift", "Crédit Agricole Group Infrastructure Platform", "Guyancourt (78)", "", "francetravail", 48.7733, 2.0739),
        ("Alternance GRC – Gouvernance cybersécurité", "TotalEnergies", "Courbevoie (92)", f"{a}-09-01", "labonnealternance", 48.8973, 2.2522),
        ("Alternance chargé(e) de clientèle – réseau d'agences", "BNP Paribas", "Nantes (44)", "", "francetravail", 47.2184, -1.5536),
        ("Alternance ingénieur infrastructure", "PME Locale", "Rennes (35)", "", "francetravail", 48.1173, -1.6778),
    ]
    return [
        Offre(source=s, source_id=f"demo-{i}", titre=f"[EXEMPLE] {t}", entreprise=e, lieu=l,
              date_debut=d, date_publication=f"{a - 1}-12-0{1 + i % 9}", url="",
              description="Offre fictive générée pour la démonstration de l'outil.",
              type_contrat="alternance", lat=lat, lon=lon)
        for i, (t, e, l, d, s, lat, lon) in enumerate(brut)
    ]
