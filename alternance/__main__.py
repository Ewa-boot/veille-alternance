"""Veille des offres d'alternance (systèmes, réseaux, cyber, cloud) dans les grands groupes.

Usage :
    python -m alternance collecter      # interroge les sources, met à jour la base et le rapport
    python -m alternance rapport        # régénère le rapport depuis la base
    python -m alternance sources        # indique quelles sources sont prêtes
    python -m alternance demo           # rapport d'exemple (données fictives)
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from . import alerte, courriel, detection, filtres, geo
from .models import Offre
from .rapport import exporter_csv, generer_html
from .sources import SOURCES, SourceNonConfiguree
from .stockage import Base

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "sortie"


_journal = None    # sortie/journal.txt : déroulement de la dernière recherche
_silencieux = False


def log(msg: str) -> None:
    if _journal:
        _journal.write(msg + "\n")
        _journal.flush()
    if not _silencieux and sys.stdout:  # pythonw n'a pas de console
        print(msg, flush=True)


def envoyer_alerte(titre: str, corps: str, page: Path) -> None:
    try:
        alerte.notifier(titre, corps, page)
        log(f"Alerte envoyée : {titre}")
    except Exception as e:  # une alerte ratée ne doit pas faire échouer la recherche
        log(f"! Alerte impossible à afficher : {e}")


def envoyer_mail(nouvelles: list[dict]) -> bool:
    if not nouvelles:
        log("Aucune nouvelle offre : pas d'e-mail.")
        return False
    if not courriel.configure():
        log("! E-mail non configuré (MAIL_EXPEDITEUR / MAIL_MOT_DE_PASSE manquants).")
        return False
    try:
        courriel.envoyer(courriel.construire(nouvelles, os.environ.get("SITE_URL", "")))
        log(f"E-mail envoyé ({len(nouvelles)} nouvelle(s) offre(s)).")
        return True
    except Exception as e:
        log(f"! Envoi de l'e-mail impossible : {e}")
        return False


def charger_env(chemin: Path) -> None:
    """Lit un fichier .env (CLE=valeur) sans écraser les variables déjà définies."""
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            k, v = ligne.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def charger_config(chemin: Path) -> dict:
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def preparer_entreprises(cfg: dict, base: Base, forcer=False) -> list[dict]:
    """Ajoute aux entreprises les sites carrières détectés (détection relancée s'ils sont périmés)."""
    from datetime import date, timedelta
    entreprises = cfg["entreprises"]
    connus = base.ats_charger()
    limite = (date.today() - timedelta(days=cfg.get("detection_auto_jours", 7))).isoformat()
    a_tester = [e for e in entreprises if not e.get("ats")
                and (forcer or e["nom"] not in connus or connus[e["nom"]]["date"] < limite)]
    if a_tester:
        log("\n▶ sites carrières")
        res = detection.detecter(a_tester, log, budget_s=cfg.get("detection_budget_s", 600))
        if any(r.get("ats") or r.get("pages") for r in res.values()):
            base.ats_enregistrer(res)
            connus.update(res)
        else:  # aucun site joignable : sans doute une panne réseau, on réessaiera à la prochaine recherche
            log("  ! aucun site carrières joignable : nouvelle tentative à la prochaine recherche.")
    trouves = [f"{n} ({detection.decrire(i.get('ats'))})" for n, i in connus.items() if i.get("ats")]
    if trouves and not a_tester:
        log(f"\nSites carrières lus directement : {', '.join(sorted(trouves))}")
    return detection.fusionner(entreprises, connus)


def collecter(cfg: dict, noms: list[str] | None, base: Base | None = None) -> list[Offre]:
    entreprises = cfg["entreprises"]
    sites = [n for n in ("workday", "smartrecruiters")
             if (n in noms if noms else cfg["sources"].get(n, {}).get("actif", True))]
    if base is not None and sites:
        try:
            entreprises = preparer_entreprises(cfg, base)
        except Exception as e:  # la détection ne doit jamais empêcher la recherche
            log(f"  ! détection des sites carrières impossible : {e}")
    annuaire = filtres.Annuaire(entreprises)
    retenues: dict[str, Offre] = {}
    for nom, module in SOURCES.items():
        scfg = cfg["sources"].get(nom, {})
        if noms and nom not in noms:
            continue
        if not noms and not scfg.get("actif", True):
            continue
        log(f"\n▶ {nom}")
        try:
            if nom in ("workday", "smartrecruiters"):
                brutes = module.collecter(scfg, log, entreprises)
            else:
                brutes = module.collecter(scfg, log, cfg)
        except SourceNonConfiguree as e:
            log(f"  ignorée : {e}")
            continue
        except Exception as e:  # une source en panne ne doit pas bloquer les autres
            log(f"  ERREUR : {e}")
            continue
        if base is not None and cfg.get("geolocaliser", True):
            try:
                geo.localiser(brutes, base, log, max_requetes=cfg.get("geolocalisation_max", 80))
            except Exception as e:
                log(f"  ! localisation impossible : {e}")
        gardees, rejets = [], Counter()
        for o in brutes:
            raison = filtres.evaluer(o, annuaire, cfg)
            if raison:
                rejets[raison] += 1
            else:
                gardees.append(o)
                retenues[o.cle] = o
        log(f"  → {len(gardees)} retenue(s) sur {len(brutes)}")
        for raison, n in rejets.most_common():
            log(f"     écartées : {n:4d}  {raison}")
    return list(retenues.values())


def produire_rapport(cfg: dict, offres: list[dict], nom: str = "alternances", demo=False) -> Path:
    html = SORTIE / f"{nom}.html"
    generer_html(offres, cfg["entreprises"], html, annee=cfg["annee_cible"], demo=demo,
                 centre=(cfg.get("centre") or {}).get("nom", ""),
                 rayon=cfg.get("rayon_defaut_km", 30), rayon_max=cfg.get("rayon_collecte_km", 100))
    exporter_csv(offres, SORTIE / f"{nom}.csv")
    return html


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m alternance", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commande", choices=["collecter", "rapport", "sources", "demo", "tester-alerte",
                                        "tester-mail", "envoyer-mail", "detecter"])
    p.add_argument("--config", default=str(RACINE / "config.json"))
    p.add_argument("--source", action="append", choices=list(SOURCES),
                   help="limiter à une source (répétable)")
    p.add_argument("--strict", action="store_true",
                   help=f"ne garder que les offres où l'année cible est explicitement indiquée")
    p.add_argument("--rayon", type=int, metavar="KM",
                   help="rayon de collecte autour du centre (Paris par défaut), en km")
    p.add_argument("--ouvrir", action="store_true", help="ouvrir le rapport dans le navigateur")
    p.add_argument("--alerte", action="store_true",
                   help="afficher une notification quand de nouvelles offres sont trouvées")
    p.add_argument("--mail", action="store_true",
                   help="envoyer un e-mail quand de nouvelles offres sont trouvées")
    p.add_argument("--site", action="store_true",
                   help="préparer aussi la version en ligne (index.html, icônes) dans sortie/")
    p.add_argument("--silencieux", action="store_true",
                   help="écrire le déroulement dans sortie/journal.txt au lieu de l'écran")
    a = p.parse_args(argv)

    global _journal, _silencieux
    _silencieux = a.silencieux
    if a.commande == "collecter":
        SORTIE.mkdir(exist_ok=True)
        _journal = open(SORTIE / "journal.txt", "w", encoding="utf-8")
        log(f"Recherche du {datetime.now():%d/%m/%Y à %H:%M}")
    charger_env(RACINE / ".env")
    cfg = charger_config(Path(a.config))
    if a.strict:
        cfg["mode_annee"] = "strict"
    if a.rayon:
        cfg["rayon_collecte_km"] = a.rayon
        cfg["rayon_defaut_km"] = min(cfg.get("rayon_defaut_km", 30), a.rayon)
    base = Base(RACINE / "data" / "offres.db")

    if a.commande == "sources":
        etat = {
            "labonnealternance": "prête" if os.environ.get("LBA_API_TOKEN") else "LBA_API_TOKEN manquant",
            "francetravail": "prête" if os.environ.get("FT_CLIENT_ID") and os.environ.get("FT_CLIENT_SECRET")
            else "FT_CLIENT_ID / FT_CLIENT_SECRET manquants",
        }
        ents = detection.fusionner(cfg["entreprises"], base.ats_charger())
        for ats in ("workday", "smartrecruiters"):
            n = [e["nom"] for e in ents if (e.get("ats") or {}).get("type") == ats]
            etat[ats] = f"{len(n)} entreprise(s) : {', '.join(n)}" if n else "aucune entreprise configurée"
        for k, v in etat.items():
            actif = cfg["sources"].get(k, {}).get("actif", True)
            log(f"{k:18} {'' if actif else '[désactivée] '}{v}")
        return 0

    if a.commande == "detecter":
        preparer_entreprises(cfg, base, forcer=True)
        return 0

    if a.commande in ("tester-mail", "envoyer-mail"):
        if a.commande == "tester-mail":
            nouvelles = [{"groupe": "Test", "titre": "Les alertes par e-mail fonctionnent",
                          "lieu": "Paris", "domaines": ["cyber"], "url": os.environ.get("SITE_URL", "")}]
        else:
            fichier = SORTIE / "nouvelles.json"
            nouvelles = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else []
        return 0 if envoyer_mail(nouvelles) or not nouvelles else 1

    if a.commande == "tester-alerte":
        envoyer_alerte("Les alertes fonctionnent",
                       "Vous serez prévenu(e) ici à chaque nouvelle offre d'alternance.",
                       SORTIE / "alternances.html")
        return 0

    if a.commande == "demo":
        from .demo import offres_demo
        annuaire = filtres.Annuaire(cfg["entreprises"])
        offres = [o for o in offres_demo(cfg["annee_cible"]) if filtres.enrichir(o, annuaire, cfg)]
        html = produire_rapport(cfg, [o.to_dict() for o in offres], "demo", demo=True)
        log(f"Rapport d'exemple : {html}")
    else:
        if a.commande == "collecter":
            offres = collecter(cfg, a.source, base)
            nouvelles = base.enregistrer(offres)
            log(f"\n✔ {len(offres)} offre(s) retenue(s), dont {len(nouvelles)} nouvelle(s).")
            (SORTIE / "nouvelles.json").write_text(
                json.dumps([o.to_dict() for o in nouvelles], ensure_ascii=False), encoding="utf-8")
        html = produire_rapport(cfg, base.charger(cfg.get("masquer_apres_jours")))
        if a.site:
            from .site import preparer_site
            log(f"Site    : {preparer_site(html, SORTIE) / 'index.html'}")
        log(f"Rapport : {html}\nCSV     : {html.with_suffix('.csv')}")
        if a.commande == "collecter" and a.alerte and nouvelles:
            envoyer_alerte(*alerte.textes(nouvelles), html)
        if a.commande == "collecter" and a.mail and nouvelles:
            envoyer_mail([o.to_dict() for o in nouvelles])
    if a.ouvrir:
        webbrowser.open(html.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
