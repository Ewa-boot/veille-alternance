"""Prépare la version en ligne : index.html + manifeste + icônes (écran d'accueil du téléphone)."""
from __future__ import annotations

import json
import shutil
import struct
import zlib
from pathlib import Path


def _png(taille: int) -> bytes:
    """Icône carrée en dégradé (bleu -> turquoise) avec un anneau, sans dépendance."""
    lignes = []
    c = (taille - 1) / 2
    for y in range(taille):
        ligne = bytearray([0])
        for x in range(taille):
            t = (x + y) / (2 * (taille - 1))
            r, g, b = (int(124 + (56 - 124) * t), int(140 + (214 - 140) * t), int(255 + (197 - 255) * t))
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / taille
            if 0.20 < d < 0.28 or d < 0.08:
                r, g, b = 255, 255, 255
            ligne += bytes((r, g, b))
        lignes.append(bytes(ligne))
    brut = zlib.compress(b"".join(lignes), 9)

    def bloc(type_, data):
        return struct.pack(">I", len(data)) + type_ + data + struct.pack(">I", zlib.crc32(type_ + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", taille, taille, 8, 2, 0, 0, 0))
            + bloc(b"IDAT", brut) + bloc(b"IEND", b""))


def preparer_site(rapport: Path, sortie: Path) -> Path:
    """Copie le tableau de bord et ses fichiers dans sortie/site/, le dossier publié."""
    dossier = sortie / "site"
    dossier.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(rapport, dossier / "index.html")
    if rapport.with_suffix(".csv").exists():
        shutil.copyfile(rapport.with_suffix(".csv"), dossier / "alternances.csv")
    for t in (180, 192, 512):
        f = dossier / f"icone-{t}.png"
        if not f.exists():
            f.write_bytes(_png(t))
    (dossier / "manifest.webmanifest").write_text(json.dumps({
        "name": "Alternances 2027", "short_name": "Alternances",
        "start_url": ".", "display": "standalone",
        "background_color": "#0a0d14", "theme_color": "#0a0d14",
        "icons": [{"src": f"icone-{t}.png", "sizes": f"{t}x{t}", "type": "image/png"} for t in (192, 512)],
    }, ensure_ascii=False), encoding="utf-8")
    (dossier / ".nojekyll").write_text("")
    return dossier
