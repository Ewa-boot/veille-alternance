"""API officielle « La bonne alternance » (api.apprentissage.beta.gouv.fr).

Agrège les offres d'alternance de France Travail, des partenaires et des
entreprises. Jeton gratuit : https://api.apprentissage.beta.gouv.fr (créer un
compte puis générer un jeton) -> variable LBA_API_TOKEN.
"""
import os
import time

from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g, non_configuree

URL = "https://api.apprentissage.beta.gouv.fr/api/job/v1/search"
# Codes ROME informatique M1801 à M1810 (admin SI, support, direction SI,
# réseaux télécoms, études & dev, conseil, exploitation…) + I1401 (maintenance
# informatique). Les offres réseau/cyber/cloud sont souvent classées en M1805 :
# le filtre par domaine écarte ensuite le développement pur.
ROMES = ["M1801", "M1802", "M1803", "M1804", "M1805", "M1806", "M1807", "M1810", "I1401"]


def _parse(j):
    ident = g(j, "identifier", "id") or g(j, "identifier", "partner_job_id")
    titre = g(j, "offer", "title")
    if not ident or not titre:
        return None
    types = g(j, "contract", "type", defaut=[])
    return Offre(
        source="labonnealternance",
        source_id=str(ident),
        titre=titre,
        entreprise=g(j, "workplace", "brand") or g(j, "workplace", "name") or "",
        raison_sociale=g(j, "workplace", "legal_name", defaut=""),
        url=g(j, "apply", "url", defaut=""),
        lieu=g(j, "workplace", "location", "address", defaut=""),
        description=g(j, "offer", "description", defaut=""),
        date_publication=str(g(j, "offer", "publication", "creation", defaut=""))[:10],
        date_debut=str(g(j, "contract", "start", defaut=""))[:10],
        type_contrat="alternance " + (", ".join(types) if isinstance(types, list) else str(types)),
        lon=_coord(j, 0), lat=_coord(j, 1),
    )


def _coord(j, i):
    """geopoint GeoJSON : coordinates = [longitude, latitude]."""
    v = g(j, "workplace", "location", "geopoint", "coordinates", i)
    return float(v) if isinstance(v, (int, float)) else None


LIMITE_API = 150  # l'API renvoie au plus 150 offres par requête et par source


def collecter(cfg, log, regles):
    jeton = os.environ.get("LBA_API_TOKEN")
    if not jeton:
        raise non_configuree("variable LBA_API_TOKEN absente (jeton gratuit sur api.apprentissage.beta.gouv.fr)")
    entetes = {"Authorization": f"Bearer {jeton}"}
    centre = regles.get("centre")
    romes = cfg.get("romes") or ROMES
    departements = (centre or {}).get("departements", [])

    # L'API plafonne chaque réponse : on découpe donc la recherche en petites
    # requêtes (un métier x un département, puis un métier x le rayon) pour
    # ne pas perdre les offres des grands groupes situés hors de Paris intra-muros.
    requetes = []
    for rome in romes:
        for dep in departements:
            requetes.append((f"{rome} dép. {dep}", {"romes": rome, "departements": dep}))
        if centre:
            requetes.append((f"{rome} rayon", {
                "romes": rome, "latitude": centre["lat"], "longitude": centre["lon"],
                "radius": min(int(regles.get("rayon_collecte_km", 100)), 200)}))
        else:
            requetes.append((f"{rome} France", {"romes": rome}))

    offres, saturees, erreurs = {}, [], 0
    for nom, params in requetes:
        try:
            data = request_json(URL, params=params, headers=entetes)
        except HttpError as e:
            erreurs += 1
            if erreurs <= 3:
                log(f"  ! {nom} : {e}")
            continue
        jobs = g(data, "jobs", defaut=[])
        if len(jobs) >= LIMITE_API:
            saturees.append(nom)
        for j in jobs:
            o = _parse(j)
            if o:
                offres[o.cle] = o
        time.sleep(0.1)
    log(f"  {len(requetes)} requêtes ({len(romes)} métiers x {len(departements)} départements + rayon) : "
        f"{len(offres)} offres distinctes")
    if saturees:
        log(f"  (limite de {LIMITE_API} atteinte pour : {', '.join(saturees[:6])}{'…' if len(saturees) > 6 else ''})")
    if erreurs > 3:
        log(f"  ! {erreurs} requêtes en erreur au total")
    return list(offres.values())
