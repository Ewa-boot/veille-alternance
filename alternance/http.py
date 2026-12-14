"""Petit client HTTP JSON basé sur la bibliothèque standard (aucune dépendance)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "veille-alternance/1.0 (+outil personnel de recherche d'alternance)"


class HttpError(Exception):
    def __init__(self, message, statut=None):
        super().__init__(message)
        self.statut = statut


def request_json(url, *, method="GET", params=None, data=None, headers=None,
                 form=False, timeout=30, retries=2):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, doseq=True)
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    h.update(headers or {})
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            h["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            h["Content-Type"] = "application/json"

    court = url.split("?")[0]
    for tentative in range(retries + 1):
        req = urllib.request.Request(url, data=body, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                brut = r.read()
                return json.loads(brut) if brut.strip() else None
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and tentative < retries:
                attente = 2 * (tentative + 1)
                if e.code == 429:  # limite de débit : attendre ce que demande le serveur
                    try:
                        attente = max(int(e.headers.get("Retry-After", 0)), 20)
                    except ValueError:
                        attente = 20
                time.sleep(attente)
                continue
            detail = e.read()[:300].decode("utf-8", "replace")
            raise HttpError(f"HTTP {e.code} sur {court} : {detail}", e.code) from None
        except (urllib.error.URLError, TimeoutError) as e:
            if tentative < retries:
                time.sleep(2 * (tentative + 1))
                continue
            raise HttpError(f"Connexion impossible à {court} : {getattr(e, 'reason', e)}") from None
        except json.JSONDecodeError:
            raise HttpError(f"Réponse non JSON reçue de {court}") from None


NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def request_text(url, *, timeout=20, max_octets=2_000_000):
    """Télécharge une page web (HTML) et renvoie (url_finale, texte). Lève HttpError."""
    req = urllib.request.Request(url, headers={
        "User-Agent": NAVIGATEUR, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            brut = r.read(max_octets)
            jeu = r.headers.get_content_charset() or "utf-8"
            return r.geturl(), brut.decode(jeu, "replace")
    except urllib.error.HTTPError as e:
        raise HttpError(f"HTTP {e.code} sur {url}", e.code) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise HttpError(f"Connexion impossible à {url} : {getattr(e, 'reason', e)}") from None
