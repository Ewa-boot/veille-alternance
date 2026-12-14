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
