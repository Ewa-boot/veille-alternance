"""Sites carrières hébergés sur SmartRecruiters (API publique, sans clé).

Pour chaque entreprise du config.json dont "ats" vaut
{"type": "smartrecruiters", "id": "<IdentifiantEntreprise>"}
(c'est le segment après jobs.smartrecruiters.com/ dans l'URL des offres).
"""
from ..http import HttpError, request_json
from ..models import Offre
from ._outils import g

URL = "https://api.smartrecruiters.com/v1/companies/{id}/postings"


def collecter(cfg, log, entreprises):
    cibles = [e for e in entreprises if g(e, "ats", "type") == "smartrecruiters"]
    offres = {}
    for e in cibles:
        sid = e["ats"]["id"]
        avant = len(offres)
        try:
            for q in cfg.get("recherches", ["alternance"]):
                for decalage in range(0, 500, 100):
                    data = request_json(URL.format(id=sid),
                                        params={"q": q, "limit": 100, "offset": decalage})
                    contenu = g(data, "content", defaut=[])
                    for p in contenu:
                        o = Offre(
                            source="smartrecruiters", source_id=f"{sid}:{p.get('id')}",
                            titre=p.get("name", ""), entreprise=e["nom"], groupe=e["nom"],
                            url=f"https://jobs.smartrecruiters.com/{sid}/{p.get('id')}",
                            lieu=", ".join(x for x in [g(p, "location", "city"), g(p, "location", "country")] if x),
                            date_publication=str(p.get("releasedDate", ""))[:10],
                            type_contrat=g(p, "typeOfEmployment", "label", defaut=""),
                        )
                        offres[o.cle] = o
                    if len(contenu) < 100:
                        break
        except HttpError as err:
            log(f"  ! {e['nom']} : {err}")
        log(f"  {e['nom']} : {len(offres) - avant} offres")
    if not cibles:
        log("  (aucune entreprise configurée avec un ATS SmartRecruiters)")
    return list(offres.values())
