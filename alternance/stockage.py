"""Historique des offres dans SQLite : détecte les nouvelles offres d'une collecte à l'autre."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from .models import Offre


class Base:
    def __init__(self, chemin: Path):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        self.cx = sqlite3.connect(chemin)
        self.cx.execute(
            "CREATE TABLE IF NOT EXISTS offres (cle TEXT PRIMARY KEY, data TEXT NOT NULL, "
            "premiere_vue TEXT NOT NULL, derniere_vue TEXT NOT NULL)"
        )
        # sites carrières détectés automatiquement et cache des coordonnées des villes
        self.cx.execute("CREATE TABLE IF NOT EXISTS ats (nom TEXT PRIMARY KEY, data TEXT, date TEXT NOT NULL)")
        self.cx.execute("CREATE TABLE IF NOT EXISTS geo (cle TEXT PRIMARY KEY, lat REAL, lon REAL, date TEXT NOT NULL)")
        self.cx.commit()

    # --- sites carrières détectés -------------------------------------------------
    def ats_charger(self) -> dict[str, dict]:
        """{nom de l'entreprise: {"ats": {...} ou None, "date": "AAAA-MM-JJ", ...}}"""
        res = {}
        for nom, data, d in self.cx.execute("SELECT nom, data, date FROM ats"):
            info = json.loads(data) if data else {}
            info["date"] = d
            res[nom] = info
        return res

    def ats_enregistrer(self, resultats: dict[str, dict]) -> None:
        aujourd_hui = date.today().isoformat()
        with self.cx:
            for nom, info in resultats.items():
                self.cx.execute("INSERT OR REPLACE INTO ats VALUES (?,?,?)",
                                (nom, json.dumps(info, ensure_ascii=False), aujourd_hui))

    # --- cache de géolocalisation --------------------------------------------------
    def geo_lire(self, cle: str):
        """None si inconnu ; (None, None) si déjà cherché sans succès ; sinon (lat, lon)."""
        r = self.cx.execute("SELECT lat, lon FROM geo WHERE cle=?", (cle,)).fetchone()
        return None if r is None else (r[0], r[1])

    def geo_ecrire(self, cle: str, lat, lon) -> None:
        with self.cx:
            self.cx.execute("INSERT OR REPLACE INTO geo VALUES (?,?,?,?)",
                            (cle, lat, lon, date.today().isoformat()))

    def enregistrer(self, offres: list[Offre]) -> list[Offre]:
        """Enregistre les offres et renvoie celles qui n'avaient jamais été vues."""
        aujourd_hui = date.today().isoformat()
        nouvelles = []
        with self.cx:
            for o in offres:
                existe = self.cx.execute("SELECT 1 FROM offres WHERE cle=?", (o.cle,)).fetchone()
                data = json.dumps(o.to_dict(), ensure_ascii=False)
                if existe:
                    self.cx.execute("UPDATE offres SET data=?, derniere_vue=? WHERE cle=?",
                                    (data, aujourd_hui, o.cle))
                else:
                    nouvelles.append(o)
                    self.cx.execute("INSERT INTO offres VALUES (?,?,?,?)",
                                    (o.cle, data, aujourd_hui, aujourd_hui))
        return nouvelles

    def charger(self, masquer_apres_jours: int | None = None) -> list[dict]:
        sql, args = "SELECT data, premiere_vue, derniere_vue FROM offres", ()
        if masquer_apres_jours:
            sql += " WHERE derniere_vue >= ?"
            args = ((date.today() - timedelta(days=masquer_apres_jours)).isoformat(),)
        lignes = []
        for data, premiere, derniere in self.cx.execute(sql, args):
            d = json.loads(data)
            d.update(premiere_vue=premiere, derniere_vue=derniere)
            lignes.append(d)
        return lignes
