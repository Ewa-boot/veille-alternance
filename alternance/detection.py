"""Détection automatique des sites carrières (Workday, SmartRecruiters) des grands groupes.

Pour chaque entreprise sans "ats" dans config.json :
  1. on lit sa page carrières (site_carrieres) et quelques liens « emploi / offres »,
     et on y cherche une adresse Workday (xxx.wdN.myworkdayjobs.com/...) ou SmartRecruiters ;
  2. on ajoute quelques candidats connus et quelques suppositions simples ;
  3. on teste chaque candidat en interrogeant réellement la plateforme :
     seul un candidat qui répond avec des offres est retenu.

Le résultat est enregistré dans data/offres.db (table "ats") et réutilisé pendant
quelques jours ; la recherche relance la détection toute seule quand il est périmé.
"""
from __future__ import annotations

import re
import time
import unicodedata
import urllib.parse

from .http import HttpError, request_json, request_text

# Candidats connus ou probables : ils sont TESTÉS avant d'être utilisés.
CANDIDATS = {
    "Airbus": [{"type": "workday", "host": "ag.wd3.myworkdayjobs.com", "tenant": "ag", "site": "Airbus"}],
    "Thales": [{"type": "workday", "host": "thales.wd3.myworkdayjobs.com", "tenant": "thales", "site": "Careers"}],
    "Sanofi": [{"type": "workday", "host": "sanofi.wd3.myworkdayjobs.com", "tenant": "sanofi",
                "site": "SanofiCareers"}],
    "Air Liquide": [{"type": "workday", "host": "airliquidehr.wd3.myworkdayjobs.com", "tenant": "airliquidehr",
                     "site": "AirLiquideExternalCareer"}],
    "Publicis Groupe": [{"type": "smartrecruiters", "id": "PublicisGroupe"}],
}

RE_WORKDAY = re.compile(
    r"([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([A-Za-z0-9_-]+)")
RE_SMARTR = re.compile(r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)")
AUTRES_ATS = {
    "SuccessFactors": r"successfactors\.(?:com|eu)|jobs\.sap\.com|career\d*\.successfactors",
    "Taleo": r"taleo\.net",
    "Greenhouse": r"greenhouse\.io",
    "Lever": r"lever\.co",
    "Cornerstone": r"csod\.com",
    "Oracle Recruiting": r"oraclecloud\.com/hcmUI/CandidateExperience",
    "iCIMS": r"icims\.com",
    "Teamtailor": r"teamtailor\.com",
    "Welcome to the Jungle": r"welcometothejungle\.com",
    "Talentsoft / Cegid": r"talent-soft\.com|talentsoft\.com|cegid",
    "Jobaffinity / Flatchr": r"jobaffinity|flatchr",
    "Phenom": r"phenompeople|cdn\.phenom",
    "Avature": r"avature\.net",
}
MOTS_LIENS = re.compile(r"job|emploi|offre|career|carriere|recrut|candidat|opportunit", re.I)
RE_HREF = re.compile(r"""href\s*=\s*["']([^"'#\s]+)""", re.I)
LIENS_MAX = 4
FAUX_SITES = {"wday", "cxs", "en-US", "fr-FR", "job", "jobs", "login", "assets"}


def _slug(nom: str) -> str:
    s = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _camel(nom: str) -> str:
    s = unicodedata.normalize("NFKD", re.sub(r"\(.*?\)", "", nom)).encode("ascii", "ignore").decode()
    return "".join(m[:1].upper() + m[1:] for m in re.split(r"[^A-Za-z0-9]+", s) if m)


def extraire(html: str) -> tuple[list[dict], list[str]]:
    """Adresses Workday / SmartRecruiters trouvées dans une page, et autres plateformes repérées."""
    trouves, vus = [], set()
    for tenant, wd, site in RE_WORKDAY.findall(html):
        if site in FAUX_SITES:
            continue
        c = {"type": "workday", "host": f"{tenant}.{wd}.myworkdayjobs.com", "tenant": tenant, "site": site}
        if (k := tuple(c.values())) not in vus:
            vus.add(k)
            trouves.append(c)
    for sid in RE_SMARTR.findall(html):
        if sid.lower() in ("company", "jobs", "api") or ("sr", sid) in vus:
            continue
        vus.add(("sr", sid))
        trouves.append({"type": "smartrecruiters", "id": sid})
    autres = [nom for nom, motif in AUTRES_ATS.items() if re.search(motif, html, re.I)]
    return trouves, autres


def liens_utiles(html: str, base: str) -> list[str]:
    """Liens du même site qui mènent probablement aux offres."""
    hote = urllib.parse.urlsplit(base).hostname or ""
    racine = ".".join(hote.split(".")[-2:])
    res = []
    for h in RE_HREF.findall(html):
        url = urllib.parse.urljoin(base, h)
        if not url.startswith("http") or url.rstrip("/") == base.rstrip("/"):
            continue
        if re.search(r"\.(pdf|jpg|png|svg|css|js)(\?|$)", url, re.I):
            continue
        h2 = urllib.parse.urlsplit(url).hostname or ""
        if (h2.endswith(racine) or "myworkdayjobs" in h2 or "smartrecruiters" in h2) \
                and MOTS_LIENS.search(url) and url not in res:
            res.append(url)
    return res[:LIENS_MAX]


def suppositions(nom: str) -> list[dict]:
    """Quelques adresses plausibles, testées ensuite (une mauvaise supposition est simplement écartée)."""
    slug, camel = _slug(nom.split("(")[0]), _camel(nom)
    premier = _slug(re.split(r"[\s(-]", nom)[0])
    res = []
    for t in dict.fromkeys([slug, premier]):
        if len(t) < 3:
            continue
        for site in ("External", "Careers", f"{t.capitalize()}Careers"):
            res.append({"type": "workday", "host": f"{t}.wd3.myworkdayjobs.com", "tenant": t, "site": site})
    for sid in dict.fromkeys([camel, f"{camel}Group", f"{camel}Groupe"]):
        res.append({"type": "smartrecruiters", "id": sid})
    return res


def tester(c: dict) -> int | None:
    """Nombre d'offres publiées sur la plateforme candidate, ou None si elle ne répond pas."""
    try:
        if c["type"] == "workday":
            url = f"https://{c['host']}/wday/cxs/{c['tenant']}/{c['site']}/jobs"
            d = request_json(url, method="POST", timeout=15, retries=0,
                             data={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""})
            if isinstance(d, dict) and "jobPostings" in d:
                return int(d.get("total") or len(d["jobPostings"]))
        else:
            d = request_json(f"https://api.smartrecruiters.com/v1/companies/{c['id']}/postings",
                             params={"limit": 1}, timeout=15, retries=0)
            if isinstance(d, dict):
                return int(d.get("totalFound") or 0)
    except (HttpError, ValueError, TypeError):
        return None
    return None


def decrire(c: dict | None) -> str:
    if not c:
        return "—"
    if c["type"] == "workday":
        return f"Workday {c['host'].split('.')[0]}/{c['site']}"
    return f"SmartRecruiters {c['id']}"


def detecter_une(e: dict, pause=0.3) -> dict:
    """Renvoie {"ats": {...} ou None, "offres": n, "autres": [...], "pages": n}."""
    candidats, autres, pages = [], [], 0
    url = (e.get("site_carrieres") or "").strip()
    if url:
        a_lire, lues = [url], set()
        while a_lire and pages < 1 + LIENS_MAX:
            u = a_lire.pop(0)
            if u in lues:
                continue
            lues.add(u)
            try:
                finale, html = request_text(u)
            except HttpError:
                continue
            pages += 1
            t, au = extraire(finale + "\n" + html)
            candidats += t
            autres += au
            if pages == 1 and not t:
                a_lire += liens_utiles(html, finale)
            time.sleep(pause)
    candidats += CANDIDATS.get(e["nom"], [])
    candidats += suppositions(e["nom"])

    testes = set()
    for c in candidats:
        cle = tuple(sorted(c.items()))
        if cle in testes:
            continue
        testes.add(cle)
        n = tester(c)
        time.sleep(pause)
        if n:  # au moins une offre publiée : c'est bien leur site carrières
            return {"ats": c, "offres": n, "autres": sorted(set(autres)), "pages": pages}
    return {"ats": None, "offres": 0, "autres": sorted(set(autres)), "pages": pages}


def detecter(entreprises: list[dict], log, budget_s=600, pause=0.3) -> dict[str, dict]:
    """Détecte les sites carrières de toutes les entreprises sans "ats" configuré."""
    debut = time.monotonic()
    res = {}
    cibles = [e for e in entreprises if not e.get("ats")]
    log(f"  Détection des sites carrières de {len(cibles)} entreprise(s)…")
    for e in cibles:
        if time.monotonic() - debut > budget_s:
            log("  (temps de détection écoulé : les autres entreprises seront testées la prochaine fois)")
            break
        try:
            r = detecter_une(e, pause=pause)
        except Exception as err:  # une entreprise qui pose problème ne bloque pas les autres
            r = {"ats": None, "offres": 0, "autres": [], "pages": 0, "erreur": str(err)[:200]}
        res[e["nom"]] = r
        if r["ats"]:
            etat = f"✔ {decrire(r['ats'])} ({r['offres']} offres en ligne)"
        elif r["autres"]:
            etat = f"– autre plateforme : {', '.join(r['autres'])}"
        elif r["pages"]:
            etat = "– plateforme non reconnue"
        else:
            etat = "– page carrières illisible"
        log(f"    {e['nom'][:26]:26} {etat}")
    ok = sum(1 for r in res.values() if r["ats"])
    log(f"  → {ok} site(s) carrières lisible(s) directement sur {len(res)} testé(s).")
    return res


def fusionner(entreprises: list[dict], detectes: dict[str, dict]) -> list[dict]:
    """Ajoute l'ATS détecté aux entreprises ; celui écrit dans config.json reste prioritaire."""
    res = []
    for e in entreprises:
        ats = e.get("ats") or (detectes.get(e["nom"]) or {}).get("ats")
        res.append(dict(e, ats=ats) if ats != e.get("ats") else e)
    return res
