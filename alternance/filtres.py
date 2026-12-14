"""Règles de filtrage : alternance, domaine (système/réseau/cyber/cloud), année, groupe."""
from __future__ import annotations

import math
import re
import unicodedata

from .models import Offre


def norm(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[’'`´]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _motif(mots: list[str]) -> re.Pattern:
    """Un mot finissant par * est un préfixe ; sinon le pluriel en s est accepté."""
    parts = []
    for m in mots:
        m = norm(m)
        if m.endswith("*"):
            parts.append(r"\b" + re.escape(m[:-1]))
        else:
            parts.append(r"\b" + re.escape(m) + r"s?\b")
    return re.compile("|".join(parts))


DOMAINES: dict[str, list[str]] = {
    "cyber": [
        "cyber*", "securite informatique", "securite des systemes*", "securite des si",
        "securite si", "securite operationnelle", "securite des reseaux", "ssi", "rssi",
        "soc", "siem", "pentest*", "test d intrusion", "tests d intrusion", "grc", "iam",
        "gestion des identites", "cert", "csirt", "forensic*", "vulnerabilit*", "devsecops",
        "security", "infosec", "ebios", "iso 27001", "pki", "edr", "xdr",
    ],
    "reseau": [
        "reseau*", "network*", "telecom*", "lan", "wan", "sd-wan", "sdwan", "routage",
        "routing", "switching", "cisco", "firewall*", "pare-feu", "voip", "noc", "wifi",
        "fortinet", "palo alto", "ccna",
    ],
    "systeme": [
        "administrat* systeme*", "administrat* si", "admin sys", "sysadmin", "ingenieur systeme*",
        "technicien systeme*", "systemes et reseaux", "systeme et reseau", "systemes & reseaux",
        "systeme* d exploitation", "linux", "windows server", "active directory", "virtualis*",
        "vmware", "infrastructure*", "infra", "exploitation informatique", "production informatique",
        "ansible", "datacenter", "data center", "poste de travail", "support informatique",
        "technicien* informatique", "system administrator", "system engineer", "it support",
        "it operations", "intune", "sccm", "itsm",
    ],
    "cloud": [
        "cloud*", "aws", "azure", "gcp", "google cloud", "kubernetes", "k8s", "docker",
        "devops", "terraform", "finops", "openshift", "iaas", "paas", "sre",
        "site reliability",
    ],
}

# Expressions à retirer avant de chercher « réseau » (faux positifs fréquents
# dans les banques, la distribution, le marketing…).
_FAUX_RESEAU = re.compile(
    r"reseaux? (commercial|commerciaux|d agences?|bancaires?|de distribution|de vente|"
    r"sociaux|social|de franchise|de magasins?|de partenaires|d entreprises|electriques?|"
    r"d eau|de chaleur|ferre|routier)"
)

_MOTIFS = {d: _motif(m) for d, m in DOMAINES.items()}

_ALTERNANCE = re.compile(
    r"\b(alternan\w*|apprenti(?!ssage automatique)\w*|contrat (de )?pro(fessionnalisation)?\b|"
    r"work[ -]?study|apprenticeship|apprentice)"
)

_ANNEE_PASSEE_CTX = r"(rentree|septembre|sept|octobre|debut|demarrage|a partir d|des|start\w*)\D{{0,20}}{a}\b"


def distance_km(lat1, lon1, lat2, lon2) -> float:
    """Distance à vol d'oiseau (formule de haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def classer_domaines(titre: str, description: str = "") -> list[str]:
    """Classe d'abord sur le titre ; si rien, sur la description avec au moins
    deux occurrences pour éviter le bruit."""
    t = _FAUX_RESEAU.sub(" ", norm(titre))
    trouves = [d for d, m in _MOTIFS.items() if m.search(t)]
    if trouves:
        return trouves
    desc = _FAUX_RESEAU.sub(" ", norm(description)[:4000])
    return [d for d, m in _MOTIFS.items() if len(m.findall(desc)) >= 2]


def est_alternance(o: Offre) -> bool:
    return bool(_ALTERNANCE.search(norm(f"{o.titre} {o.type_contrat} {o.description}")))


def statut_annee(o: Offre, annee: int) -> str:
    debut = (o.date_debut or "")[:4]
    if debut.isdigit():
        return "oui" if int(debut) == annee else "non"
    texte = norm(f"{o.titre} {o.description}")
    if re.search(rf"\b{annee}\b", texte):
        return "oui"
    if re.search(_ANNEE_PASSEE_CTX.format(a=annee - 1), texte):
        return "non"
    return "inconnu"


class Annuaire:
    """Liste des groupes cibles (CAC 40 + autres grands groupes) avec leurs alias."""

    def __init__(self, entreprises: list[dict]):
        self.entreprises = entreprises
        self._motifs = []
        for e in entreprises:
            alias = [e["nom"], *e.get("alias", [])]
            motif = re.compile("|".join(r"\b" + re.escape(norm(a)) + r"\b" for a in alias))
            self._motifs.append((motif, e))

    def trouver(self, *noms: str) -> dict | None:
        texte = norm(" ".join(n for n in noms if n))
        if not texte:
            return None
        for motif, e in self._motifs:
            if motif.search(texte):
                return e
        return None


def enrichir(o: Offre, annuaire: Annuaire, regles: dict) -> bool:
    """Calcule groupe / domaines / année. Renvoie True si l'offre est retenue."""
    return evaluer(o, annuaire, regles) is None


def evaluer(o: Offre, annuaire: Annuaire, regles: dict) -> str | None:
    """Comme enrichir, mais renvoie la raison du rejet (ou None si l'offre est retenue)."""
    if not o.groupe:
        e = annuaire.trouver(o.entreprise, o.raison_sociale)
        if e:
            o.groupe, o.cac40 = e["nom"], bool(e.get("cac40"))
    else:
        e = annuaire.trouver(o.groupe)
        o.cac40 = bool(e and e.get("cac40"))

    if not o.groupe and not regles.get("garder_hors_groupes", False):
        return "entreprise hors liste des grands groupes"
    if not est_alternance(o):
        return "pas une alternance"
    o.domaines = classer_domaines(o.titre, o.description)
    if not o.domaines:
        return "hors système / réseau / cyber / cloud"
    o.annee = statut_annee(o, int(regles.get("annee_cible", 2027)))
    if o.annee == "non":
        return "démarrage hors année cible"
    if regles.get("mode_annee") == "strict" and o.annee != "oui":
        return "année non précisée (mode strict)"
    centre = regles.get("centre")
    if centre and o.lat is not None and o.lon is not None:
        o.distance_km = round(distance_km(centre["lat"], centre["lon"], o.lat, o.lon), 1)
        if o.distance_km > regles.get("rayon_collecte_km", 100):
            return f"à plus de {regles.get('rayon_collecte_km', 100)} km de {centre['nom']}"
    return None
