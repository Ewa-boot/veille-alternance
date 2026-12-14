"""Sites carrières hébergés sur Workday (URL du type xxx.wd3.myworkdayjobs.com).

Pour chaque entreprise dont "ats" vaut
{"type": "workday", "host": "...", "tenant": "...", "site": "..."}
(écrit dans config.json, ou trouvé par la détection automatique).
La description complète de chaque offre est lue pour mieux la classer.
"""
import re
import time

from ..filtres import classer_domaines
from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g

PAR_PAGE = 20
DETAILS_MAX = 60      # descriptions lues au maximum par entreprise et par recherche
PAUSE = 0.2


def _texte(html: str) -> str:
    t = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", html or "", flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def _details(ats, chemin):
    url = f"https://{ats['host']}/wday/cxs/{ats['tenant']}/{ats['site']}{chemin}"
    return g(request_json(url, timeout=20, retries=1), "jobPostingInfo", defaut={})


def collecter(cfg, log, entreprises):
    cibles = [e for e in entreprises if g(e, "ats", "type") == "workday"]
    offres = {}
    for e in cibles:
        ats = e["ats"]
        url = f"https://{ats['host']}/wday/cxs/{ats['tenant']}/{ats['site']}/jobs"
        avant, lus = len(offres), 0
        try:
            for q in cfg.get("recherches", ["alternance"]):
                postes = []
                for decalage in range(0, 200, PAR_PAGE):
                    data = request_json(url, method="POST", data={
                        "appliedFacets": {}, "limit": PAR_PAGE, "offset": decalage, "searchText": q})
                    page = g(data, "jobPostings", defaut=[])
                    postes += page
                    if len(page) < PAR_PAGE:
                        break
                    time.sleep(PAUSE)
                # D'abord les intitulés qui parlent déjà d'informatique, puis les autres.
                postes.sort(key=lambda p: not classer_domaines(p.get("title", "")))
                for p in postes:
                    chemin = p.get("externalPath", "")
                    cle = f"workday:{ats['tenant']}{chemin}"
                    if not chemin or cle in offres:
                        continue
                    o = Offre(
                        source="workday", source_id=f"{ats['tenant']}{chemin}",
                        titre=p.get("title", ""), entreprise=e["nom"], groupe=e["nom"],
                        url=f"https://{ats['host']}/{ats['site']}{chemin}",
                        lieu=p.get("locationsText", ""), date_publication=p.get("postedOn", ""),
                    )
                    if lus < DETAILS_MAX:
                        try:
                            d = _details(ats, chemin)
                            lus += 1
                            o.description = _texte(d.get("jobDescription", ""))[:6000]
                            o.url = d.get("externalUrl") or o.url
                            o.lieu = d.get("location") or o.lieu
                            o.type_contrat = d.get("timeType") or ""
                            # startDate = date de mise en ligne de l'annonce (pas du contrat)
                            o.date_publication = str(d.get("startDate") or "")[:10] or o.date_publication
                            time.sleep(PAUSE)
                        except HttpError:
                            pass
                    offres[o.cle] = o
        except HttpError as err:
            log(f"  ! {e['nom']} : {err}")
        log(f"  {e['nom']} : {len(offres) - avant} offres ({lus} descriptions lues)")
    if not cibles:
        log("  (aucune entreprise avec un site Workday connu)")
    return list(offres.values())
