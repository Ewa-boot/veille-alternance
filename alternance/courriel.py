"""Alerte par e-mail : liste des nouvelles offres, avec un lien vers chaque annonce.

Variables (fichier .env en local, « secrets » GitHub en ligne) :
  MAIL_EXPEDITEUR     adresse qui envoie (ex. une adresse Gmail)
  MAIL_MOT_DE_PASSE   mot de passe d'application (Gmail : myaccount.google.com/apppasswords)
  MAIL_DESTINATAIRE   facultatif, par défaut l'expéditeur lui-même
  SMTP_SERVEUR / SMTP_PORT   facultatifs, par défaut smtp.gmail.com / 465
  SITE_URL            facultatif, adresse du tableau de bord en ligne
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

NOMS = {"systeme": "Système", "reseau": "Réseau", "cyber": "Cyber", "cloud": "Cloud"}
COULEURS = {"systeme": "#b7791f", "reseau": "#1f8a5c", "cyber": "#c2185b", "cloud": "#1e6fd9"}
MAX_OFFRES = 30


def configure() -> bool:
    return bool(os.environ.get("MAIL_EXPEDITEUR") and os.environ.get("MAIL_MOT_DE_PASSE"))


def _ligne_texte(o: dict) -> str:
    lieu = o.get("lieu") or "lieu non précisé"
    if o.get("distance_km") is not None:
        lieu += f" ({round(o['distance_km'])} km)"
    return f"- {o.get('groupe') or o.get('entreprise')} · {o.get('titre')}\n  {lieu}\n  {o.get('url') or ''}"


def _carte_html(o: dict) -> str:
    lieu = escape(o.get("lieu") or "Lieu non précisé")
    if o.get("distance_km") is not None:
        lieu += f" · {round(o['distance_km'])} km"
    debut = f"Début {escape(o['date_debut'])}" if o.get("date_debut") else ""
    tags = "".join(
        f'<span style="display:inline-block;font-size:12px;font-weight:600;padding:2px 9px;margin:0 4px 4px 0;'
        f'border-radius:99px;color:{COULEURS.get(d, "#555")};border:1px solid {COULEURS.get(d, "#555")}">{NOMS.get(d, d)}</span>'
        for d in o.get("domaines", []))
    titre = escape(o.get("titre", ""))
    url = o.get("url") or ""
    lien = (f'<a href="{escape(url)}" style="color:#1b1f3b;text-decoration:none">{titre}</a>'
            if url.startswith("http") else titre)
    cac = (' <span style="font-size:10px;font-weight:700;color:#4b5bd6;border:1px solid #4b5bd6;'
           'border-radius:4px;padding:0 4px">CAC 40</span>') if o.get("cac40") else ""
    bouton = (f'<a href="{escape(url)}" style="display:inline-block;margin-top:8px;font-size:13px;font-weight:600;'
              f'color:#fff;background:#4b5bd6;padding:7px 14px;border-radius:8px;text-decoration:none">Voir l\'offre →</a>'
              if url.startswith("http") else "")
    return f"""<tr><td style="padding:14px 16px;border:1px solid #e6e8f0;border-radius:12px;background:#fff">
      <div style="font-size:13px;color:#5b6170;font-weight:600">{escape(o.get('groupe') or o.get('entreprise') or '')}{cac}</div>
      <div style="font-size:16px;font-weight:700;margin:4px 0 8px">{lien}</div>
      <div>{tags}</div>
      <div style="font-size:13px;color:#5b6170">📍 {lieu}{' · ' + debut if debut else ''}</div>
      {bouton}
    </td></tr><tr><td style="height:10px"></td></tr>"""


def construire(nouvelles: list[dict], site_url: str = "") -> EmailMessage:
    n = len(nouvelles)
    sujet = f"🔔 {n} nouvelle{'s' if n > 1 else ''} offre{'s' if n > 1 else ''} d'alternance"
    premieres = nouvelles[:MAX_OFFRES]
    reste = n - len(premieres)

    texte = [sujet, ""] + [_ligne_texte(o) for o in premieres]
    if reste:
        texte.append(f"\n… et {reste} autre(s).")
    if site_url:
        texte.append(f"\nToutes les offres : {site_url}")

    bouton_site = (f'<p style="text-align:center;margin:22px 0 6px"><a href="{escape(site_url)}" style="display:inline-block;'
                   f'font-weight:700;color:#fff;background:linear-gradient(90deg,#5b6cff,#22b8a7);background-color:#4b5bd6;'
                   f'padding:12px 22px;border-radius:10px;text-decoration:none">Ouvrir le tableau de bord</a></p>'
                   if site_url else "")
    html = f"""<!DOCTYPE html><html lang="fr"><body style="margin:0;background:#f3f4f8;font-family:Segoe UI,Roboto,Arial,sans-serif;color:#1b1f3b">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:24px 12px">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px">
    <tr><td style="padding:22px 20px;border-radius:14px;background:#0f1320;color:#fff">
      <div style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#38d6c5;font-weight:700">Veille alternance</div>
      <div style="font-size:22px;font-weight:800;margin-top:6px">{n} nouvelle{'s' if n > 1 else ''} offre{'s' if n > 1 else ''}</div>
      <div style="font-size:14px;color:#aab2c5;margin-top:4px">Systèmes, réseaux, cyber &amp; cloud · grands groupes</div>
    </td></tr>
    <tr><td style="height:14px"></td></tr>
    {''.join(_carte_html(o) for o in premieres)}
    {f'<tr><td style="font-size:14px;color:#5b6170;text-align:center">… et {reste} autre{"s" if reste > 1 else ""}</td></tr>' if reste else ''}
    <tr><td>{bouton_site}</td></tr>
  </table></td></tr></table></body></html>"""

    m = EmailMessage()
    m["Subject"] = sujet
    m["From"] = f"Veille alternance <{os.environ['MAIL_EXPEDITEUR']}>"
    m["To"] = os.environ.get("MAIL_DESTINATAIRE") or os.environ["MAIL_EXPEDITEUR"]
    m.set_content("\n".join(texte))
    m.add_alternative(html, subtype="html")
    return m


def envoyer(message: EmailMessage) -> None:
    serveur = os.environ.get("SMTP_SERVEUR", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(serveur, port, context=ssl.create_default_context(), timeout=60) as s:
        s.login(os.environ["MAIL_EXPEDITEUR"], os.environ["MAIL_MOT_DE_PASSE"].replace(" ", ""))
        s.send_message(message)
