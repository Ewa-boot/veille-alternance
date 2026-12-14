"""API « Offres d'emploi v2 » de France Travail (francetravail.io).

Créer une application sur https://francetravail.io, y abonner l'API
« Offres d'emploi », puis renseigner FT_CLIENT_ID et FT_CLIENT_SECRET.
"""
import os
import time

from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g, non_configuree

URL_JETON = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
URL_RECHERCHE = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
# E2 = contrat d'apprentissage, FS = contrat de professionnalisation
NATURES = ["E2", "FS"]
TAILLE_PAGE = 150


def _parse(r):
    ident = r.get("id")
    if not ident:
        return None
    return Offre(
        source="francetravail",
        source_id=str(ident),
        titre=r.get("intitule", ""),
        entreprise=g(r, "entreprise", "nom", defaut=""),
        url=g(r, "origineOffre", "urlOrigine")
        or f"https://candidat.francetravail.fr/offres/recherche/detail/{ident}",
        lieu=g(r, "lieuTravail", "libelle", defaut=""),
        description=r.get("description", ""),
        date_publication=str(r.get("dateCreation", ""))[:10],
        type_contrat=f"{r.get('natureContrat', '')} {r.get('typeContratLibelle', '')} alternance",
        lat=_flottant(g(r, "lieuTravail", "latitude")),
        lon=_flottant(g(r, "lieuTravail", "longitude")),
    )


def _flottant(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def collecter(cfg, log, regles):
    cid, secret = os.environ.get("FT_CLIENT_ID"), os.environ.get("FT_CLIENT_SECRET")
    if not cid or not secret:
        raise non_configuree("variables FT_CLIENT_ID / FT_CLIENT_SECRET absentes (francetravail.io)")
    jeton = request_json(URL_JETON, method="POST", form=True, data={
        "grant_type": "client_credentials", "client_id": cid, "client_secret": secret,
        "scope": "api_offresdemploiv2 o2dsoffre",
    })["access_token"]
    entetes = {"Authorization": f"Bearer {jeton}"}
    centre = regles.get("centre") or {}
    geo = {}
    if centre.get("code_insee"):
        # l'API limite la distance autour d'une commune ; au-delà, le filtre
        # de distance du logiciel fait le tri à partir des coordonnées
        geo = {"commune": centre["code_insee"],
               "distance": min(int(regles.get("rayon_collecte_km", 100)), cfg.get("distance_max_api", 100))}
    offres = {}
    for mot in cfg.get("mots_cles", []):
        for nature in NATURES:
            page = 0
            while page < cfg.get("pages_max", 3):
                debut = page * TAILLE_PAGE
                params = {"motsCles": mot, "natureContrat": nature,
                          "range": f"{debut}-{debut + TAILLE_PAGE - 1}", **geo}
                try:
                    data = request_json(URL_RECHERCHE, headers=entetes, params=params)
                except HttpError as e:
                    if geo and e.statut == 400:
                        log(f"  ! recherche par commune refusée ({e}) : recherche nationale, tri par distance ensuite")
                        geo = {}
                        continue  # même page, sans critère géographique
                    log(f"  ! « {mot} » ({nature}) : {e}")
                    break
                page += 1
                resultats = g(data, "resultats", defaut=[])
                for r in resultats:
                    o = _parse(r)
                    if o:
                        offres[o.cle] = o
                time.sleep(0.25)  # limite de débit de l'API
                if len(resultats) < TAILLE_PAGE:
                    break
        log(f"  « {mot} » : cumul {len(offres)} offres")
    return list(offres.values())
