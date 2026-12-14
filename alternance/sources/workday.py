"""Sites carrières hébergés sur Workday (URL du type xxx.wd3.myworkdayjobs.com).

Pour chaque entreprise du config.json dont "ats" vaut
{"type": "workday", "host": "...", "tenant": "...", "site": "..."}.
Voir le README pour retrouver ces trois valeurs.
"""
from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g


def collecter(cfg, log, entreprises):
    cibles = [e for e in entreprises if g(e, "ats", "type") == "workday"]
    offres = {}
    for e in cibles:
        ats = e["ats"]
        url = f"https://{ats['host']}/wday/cxs/{ats['tenant']}/{ats['site']}/jobs"
        avant = len(offres)
        try:
            for q in cfg.get("recherches", ["alternance"]):
                for decalage in range(0, 200, 20):
                    data = request_json(url, method="POST", data={
                        "appliedFacets": {}, "limit": 20, "offset": decalage, "searchText": q})
                    postes = g(data, "jobPostings", defaut=[])
                    for p in postes:
                        chemin = p.get("externalPath", "")
                        o = Offre(
                            source="workday", source_id=f"{ats['tenant']}{chemin}",
                            titre=p.get("title", ""), entreprise=e["nom"], groupe=e["nom"],
                            url=f"https://{ats['host']}/{ats['site']}{chemin}",
                            lieu=p.get("locationsText", ""), date_publication=p.get("postedOn", ""),
                        )
                        offres[o.cle] = o
                    if len(postes) < 20:
                        break
        except HttpError as err:
            log(f"  ! {e['nom']} : {err}")
        log(f"  {e['nom']} : {len(offres) - avant} offres")
    if not cibles:
        log("  (aucune entreprise configurée avec un ATS Workday)")
    return list(offres.values())
