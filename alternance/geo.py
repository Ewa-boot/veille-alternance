"""Localisation des offres sans coordonnées, à partir du nom de la ville.

Utilise l'API officielle et gratuite geo.api.gouv.fr ; les réponses sont gardées
dans data/offres.db (table "geo") pour ne jamais demander deux fois la même ville.
"""
from __future__ import annotations

import re
import time

from .filtres import norm
from .http import HttpError, request_json

URL = "https://geo.api.gouv.fr/communes"
# Les arrondissements et les libellés type « 75 - Paris 15e » ou « Paris (75) ».
RE_ARRONDISSEMENT = re.compile(r"\b(paris|lyon|marseille)\s*(\d{1,2})\s*(e|er|eme)?\b")
PAYS_ETRANGERS = re.compile(
    r"\b(germany|allemagne|deutschland|spain|espagne|espana|italy|italie|italia|uk|united kingdom|"
    r"royaume-uni|england|belgium|belgique|netherlands|pays-bas|poland|pologne|india|inde|usa|"
    r"united states|etats-unis|canada|china|chine|morocco|maroc|tunisia|tunisie|portugal|romania|"
    r"roumanie|switzerland|suisse|luxembourg|singapore|brazil|bresil|mexico|mexique)\b")


def villes_possibles(lieu: str) -> list[tuple[str, str | None]]:
    """[(nom de ville, code département ou None)] à essayer, du plus probable au moins probable."""
    if not lieu:
        return []
    texte = norm(lieu)
    if PAYS_ETRANGERS.search(texte):
        return []
    m = RE_ARRONDISSEMENT.search(texte)
    if m:
        return [(m.group(1), None)]
    dep = None
    if (cp := re.search(r"\b(\d{5})\b", texte)):
        dep = cp.group(1)[:3] if cp.group(1).startswith("97") else cp.group(1)[:2]
    elif (md := re.search(r"\b(\d{2}|2[ab]|97\d)\b", texte)):
        dep = md.group(1)
    res = []
    for morceau in re.split(r"[,;/|()]| - ", texte):
        morceau = re.sub(r"\b\d{2,5}\b", " ", morceau)
        morceau = re.sub(r"\b(france|fr|ile-de-france|idf|cedex|remote|teletravail|hybride)\b", " ", morceau)
        morceau = re.sub(r"\s+", " ", morceau).strip(" -")
        if len(morceau) >= 3 and morceau not in [v for v, _ in res]:
            res.append((morceau, dep))
    return res[:2]


def chercher(ville: str, dep: str | None, timeout=10):
    params = {"nom": ville, "fields": "centre,codeDepartement", "boost": "population", "limit": 5}
    data = request_json(URL, params=params, timeout=timeout, retries=1) or []
    for c in data:
        if norm(c.get("nom", "")) != ville:
            continue  # on n'accepte qu'un nom identique (évite « Paris » → « Cormeilles-en-Parisis »)
        if dep and c.get("codeDepartement") != dep.upper():
            continue
        coord = (c.get("centre") or {}).get("coordinates") or []
        if len(coord) == 2:
            return coord[1], coord[0]
    return None


def localiser(offres, base, log, max_requetes=80, pause=0.05) -> int:
    """Complète lat/lon des offres qui n'en ont pas. Renvoie le nombre d'offres localisées."""
    faites, localisees, panne = 0, 0, False
    for o in offres:
        if o.lat is not None and o.lon is not None:
            continue
        for ville, dep in villes_possibles(o.lieu):
            cle = f"{ville}|{dep or ''}"
            pos = base.geo_lire(cle)
            if pos is None:
                if panne or faites >= max_requetes:
                    break
                try:
                    trouve = chercher(ville, dep)
                except HttpError as e:
                    log(f"  ! localisation indisponible : {e}")
                    panne = True
                    break
                faites += 1
                pos = trouve or (None, None)
                base.geo_ecrire(cle, *pos)
                time.sleep(pause)
            if pos[0] is not None:
                o.lat, o.lon = pos
                localisees += 1
                break
    if localisees or faites:
        log(f"  Localisation : {localisees} offre(s) placée(s) sur la carte ({faites} ville(s) recherchée(s)).")
    return localisees
