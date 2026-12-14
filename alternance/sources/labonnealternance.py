"""API officielle « La bonne alternance » (api.apprentissage.beta.gouv.fr).

Agrège les offres d'alternance de France Travail, des partenaires et des
entreprises. Jeton gratuit : https://api.apprentissage.beta.gouv.fr (créer un
compte puis générer un jeton) -> variable LBA_API_TOKEN.
"""
import os
import time
from collections import Counter

from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g, non_configuree

URL = "https://api.apprentissage.beta.gouv.fr/api/job/v1/search"
# Codes ROME 4.0 (ceux qu'utilise La bonne alternance), groupés par famille comme sur
# son site. Une requête par famille : l'API accepte une liste de codes séparés par des virgules.
ROMES = {
    "Systèmes & réseaux": "M1801,M1802,M1816,M1822,M1827,M1830,M1843,M1854,M1876,M1879",
    "Cybersécurité": "M1812,M1817,M1819,M1833,M1844,M1856,M1866,M1882,M1883,M1884",
    "Support": "I1401,I1403,I1404,I1406,M1810,M1869,M1874",
    "Dév/DevOps/cloud": "M1805,M1855,M1861,M1834"
}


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
PAUSE = 1.1       # la passerelle accepte 60 requêtes par minute et par clé


def collecter(cfg, log, regles):
    # Tolère les erreurs de copier-coller : espaces, guillemets, « LBA_API_TOKEN= » ou « Bearer » devant
    jeton = (os.environ.get("LBA_API_TOKEN") or "").strip().strip('"').strip("'")
    for prefixe in ("LBA_API_TOKEN=", "Bearer "):
        if jeton.startswith(prefixe):
            jeton = jeton[len(prefixe):].strip()
    if not jeton:
        raise non_configuree("variable LBA_API_TOKEN absente (jeton gratuit sur api.apprentissage.beta.gouv.fr)")
    entetes = {"Authorization": f"Bearer {jeton}"}
    centre = regles.get("centre")
    romes = cfg.get("romes") or ROMES
    if isinstance(romes, list):  # ancien format : une liste de codes
        romes = {c: c for c in romes}
    departements = (centre or {}).get("departements", [])

    # L'API plafonne chaque réponse : on découpe donc la recherche en petites
    # requêtes (un métier x un département, puis un métier x le rayon) pour
    # ne pas perdre les offres des grands groupes situés hors de Paris intra-muros.
    requetes = []
    for famille, codes in romes.items():
        for dep in departements:
            requetes.append((f"{famille} dép. {dep}", {"romes": codes, "departements": dep}))
        if centre:
            requetes.append((f"{famille} rayon", {
                "romes": codes, "latitude": centre["lat"], "longitude": centre["lon"],
                "radius": min(int(regles.get("rayon_collecte_km", 100)), 200)}))
        else:
            requetes.append((f"{famille} France", {"romes": codes}))

    offres, saturees, erreurs = {}, [], 0
    par_source, avertissements, entreprises_spontanees = Counter(), Counter(), 0
    for i, (nom, params) in enumerate(requetes):
        if i:
            time.sleep(PAUSE)
        try:
            data = request_json(URL, params=params, headers=entetes)
        except HttpError as e:
            erreurs += 1
            if erreurs <= 3:
                log(f"  ! {nom} : {e}")
            continue
        jobs = g(data, "jobs", defaut=[])
        entreprises_spontanees += len(g(data, "recruiters", defaut=[]))
        for w in g(data, "warnings", defaut=[]):
            avertissements[f"{w.get('code')} : {w.get('message')}"] += 1
        if len(jobs) >= LIMITE_API:
            saturees.append(nom)
        for j in jobs:
            o = _parse(j)
            if o and o.cle not in offres:
                offres[o.cle] = o
                par_source[g(j, "identifier", "partner_label", defaut="?")] += 1
    log(f"  {len(requetes)} requêtes ({len(romes)} familles de métiers x {len(departements)} départements + rayon) : "
        f"{len(offres)} offres distinctes")
    if par_source:
        log("  origine des offres : " + ", ".join(f"{k} {v}" for k, v in par_source.most_common()))
    log(f"  (et {entreprises_spontanees} entreprises pour candidature spontanée, non comptées comme offres)")
    for texte, n in avertissements.most_common(5):
        log(f"  avertissement de l'API ({n} fois) : {texte}")
    if saturees:
        log(f"  (limite de {LIMITE_API} atteinte pour : {', '.join(saturees[:6])}{'…' if len(saturees) > 6 else ''})")
    if erreurs > 3:
        log(f"  ! {erreurs} requêtes en erreur au total")
    return list(offres.values())
