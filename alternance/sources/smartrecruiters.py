"""Sites carrières hébergés sur SmartRecruiters (API publique, sans clé).

Pour chaque entreprise dont "ats" vaut {"type": "smartrecruiters", "id": "<Identifiant>"}
(écrit dans config.json, ou trouvé par la détection automatique).
"""
import re
import time

from ..filtres import classer_domaines
from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g

URL = "https://api.smartrecruiters.com/v1/companies/{id}/postings"
DETAILS_MAX = 60
PAUSE = 0.2


def _texte(html: str) -> str:
    t = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", html or "", flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def collecter(cfg, log, entreprises):
    cibles = [e for e in entreprises if g(e, "ats", "type") == "smartrecruiters"]
    offres = {}
    for e in cibles:
        sid = e["ats"]["id"]
        avant, lus = len(offres), 0
        try:
            postes = []
            for q in cfg.get("recherches", ["alternance"]):
                for decalage in range(0, 500, 100):
                    params = {"q": q, "limit": 100, "offset": decalage, "country": cfg.get("pays", "fr")}
                    contenu = g(request_json(URL.format(id=sid), params=params), "content", defaut=[])
                    postes += contenu
                    if len(contenu) < 100:
                        break
                    time.sleep(PAUSE)
            postes.sort(key=lambda p: not classer_domaines(p.get("name", "")))
            for p in postes:
                pid = p.get("id")
                if not pid or f"smartrecruiters:{sid}:{pid}" in offres:
                    continue
                loc = p.get("location") or {}
                o = Offre(
                    source="smartrecruiters", source_id=f"{sid}:{pid}",
                    titre=p.get("name", ""), entreprise=e["nom"], groupe=e["nom"],
                    url=f"https://jobs.smartrecruiters.com/{sid}/{pid}",
                    lieu=", ".join(x for x in [loc.get("city"), loc.get("region"), loc.get("country")] if x),
                    date_publication=str(p.get("releasedDate", ""))[:10],
                    type_contrat=g(p, "typeOfEmployment", "label", defaut=""),
                )
                if loc.get("latitude") and loc.get("longitude"):
                    try:
                        o.lat, o.lon = float(loc["latitude"]), float(loc["longitude"])
                    except (TypeError, ValueError):
                        pass
                if lus < DETAILS_MAX:
                    try:
                        d = request_json(f"{URL.format(id=sid)}/{pid}", timeout=20, retries=1) or {}
                        lus += 1
                        sections = g(d, "jobAd", "sections", defaut={})
                        o.description = _texte("\n".join(
                            g(sections, k, "text", defaut="") for k in
                            ("jobDescription", "qualifications", "additionalInformation")))[:6000]
                        o.url = d.get("postingUrl") or o.url
                        time.sleep(PAUSE)
                    except HttpError:
                        pass
                offres[o.cle] = o
        except HttpError as err:
            log(f"  ! {e['nom']} : {err}")
        log(f"  {e['nom']} : {len(offres) - avant} offres ({lus} descriptions lues)")
    if not cibles:
        log("  (aucune entreprise avec un site SmartRecruiters connu)")
    return list(offres.values())
