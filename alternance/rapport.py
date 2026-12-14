"""Génère le tableau de bord HTML (autonome, filtrable) et l'export CSV."""
from __future__ import annotations

import csv
import json
import re
from datetime import date, datetime
from pathlib import Path

COLONNES_CSV = ["groupe", "cac40", "titre", "domaines", "lieu", "distance_km", "date_debut", "annee",
                "date_publication", "premiere_vue", "source", "url", "entreprise"]


def _nettoyer(texte: str, n: int = 600) -> str:
    texte = re.sub(r"<[^>]+>", " ", texte or "")
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte[:n] + ("…" if len(texte) > n else "")


def exporter_csv(offres: list[dict], chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:  # BOM : Excel lit les accents
        w = csv.writer(f, delimiter=";")
        w.writerow(COLONNES_CSV)
        for o in offres:
            w.writerow([
                ", ".join(o.get(c) or []) if c == "domaines"
                else ("oui" if o.get(c) else "non") if c == "cac40"
                else o.get(c, "")
                for c in COLONNES_CSV
            ])


def generer_html(offres: list[dict], entreprises: list[dict], chemin: Path, *,
                 annee: int, demo: bool = False, centre: str = "Paris",
                 rayon: int = 30, rayon_max: int = 100) -> None:
    aujourd_hui = date.today().isoformat()
    lignes = [{
        "t": o.get("titre", ""), "g": o.get("groupe") or o.get("entreprise", ""),
        "e": o.get("entreprise", ""), "c": bool(o.get("cac40")), "d": o.get("domaines", []),
        "l": o.get("lieu", ""), "db": o.get("date_debut", ""), "a": o.get("annee", "inconnu"),
        "p": o.get("date_publication", ""), "pv": o.get("premiere_vue", aujourd_hui),
        "s": o.get("source", ""), "u": o.get("url", ""), "x": _nettoyer(o.get("description", "")),
        "km": o.get("distance_km"),
    } for o in offres]
    donnees = json.dumps({"offres": lignes, "annee": annee,
                          "genere": datetime.now().strftime("%d/%m/%Y à %H:%M"),
                          "aujourdhui": aujourd_hui, "demo": demo,
                          "centre": centre, "rayon": rayon, "rayonMax": rayon_max}, ensure_ascii=False)
    donnees = donnees.replace("</", "<\\/")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(GABARIT.replace("__DONNEES__", donnees).replace("__ANNEE__", str(annee)),
                      encoding="utf-8")


GABARIT = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alternances __ANNEE__ · Systèmes, réseaux, cyber, cloud</title>
<meta name="theme-color" content="#0a0d14">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Alternances">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icone-180.png">
<link rel="icon" href="icone-192.png">
<style>
:root{
  --bg:#0a0d14;--bg2:#0f1320;--panel:rgba(255,255,255,.035);--panel2:rgba(255,255,255,.06);
  --bord:rgba(255,255,255,.08);--bord2:rgba(255,255,255,.14);
  --txt:#eef1f7;--doux:#8e97ab;--faible:#5d6578;
  --accent:#7c8cff;--accent2:#38d6c5;
  --systeme:#f5b544;--reseau:#3fd59b;--cyber:#ff5c8a;--cloud:#5aa8ff;--nouveau:#ff8a3d;
  --r:16px;
}
*{box-sizing:border-box;margin:0}
html{scroll-behavior:smooth}
body{font:15px/1.55 Inter,"Segoe UI Variable","Segoe UI",system-ui,-apple-system,Roboto,sans-serif;
  color:var(--txt);background:var(--bg);min-height:100vh;-webkit-font-smoothing:antialiased}
body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
  background:
    radial-gradient(900px 500px at 10% -10%,rgba(124,140,255,.22),transparent 60%),
    radial-gradient(700px 450px at 95% 0%,rgba(56,214,197,.14),transparent 60%),
    radial-gradient(800px 600px at 50% 120%,rgba(255,92,138,.08),transparent 60%);}
body::after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:.35;
  background-image:linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px);
  background-size:44px 44px;mask-image:linear-gradient(to bottom,#000 0,transparent 520px)}
.wrap{max-width:1240px;margin:auto;padding:0 28px}
a{color:inherit}

/* En-tête */
header{padding:56px 0 30px}
.surtitre{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;font-weight:600;letter-spacing:.08em;
  text-transform:uppercase;color:var(--accent2);padding:6px 12px;border:1px solid rgba(56,214,197,.3);
  border-radius:99px;background:rgba(56,214,197,.07)}
.pulse{width:7px;height:7px;border-radius:50%;background:var(--accent2);box-shadow:0 0 0 0 rgba(56,214,197,.6);animation:pulse 2s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 8px rgba(56,214,197,0)}100%{box-shadow:0 0 0 0 rgba(56,214,197,0)}}
h1{font-size:clamp(30px,4.6vw,52px);line-height:1.08;letter-spacing:-.035em;font-weight:800;margin:18px 0 12px}
h1 .grad{background:linear-gradient(100deg,var(--accent) 0%,var(--accent2) 55%,#a7f3e7 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.intro{color:var(--doux);font-size:16.5px;max-width:640px}
.maj{color:var(--faible);font-size:13px;margin-top:10px}
.demo{margin-top:18px;padding:12px 16px;border-radius:12px;background:rgba(255,138,61,.1);border:1px solid rgba(255,138,61,.35);color:#ffc49b;font-size:14px}
.demo code{background:rgba(0,0,0,.3);padding:1px 6px;border-radius:5px}

/* Indicateurs */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:6px 0 26px}
.kpi{position:relative;overflow:hidden;padding:16px 18px;border-radius:var(--r);background:var(--panel);border:1px solid var(--bord);backdrop-filter:blur(8px)}
.kpi b{display:block;font-size:30px;font-weight:750;letter-spacing:-.03em;font-variant-numeric:tabular-nums;line-height:1.1}
.kpi span{font-size:13px;color:var(--doux)}
.kpi::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;background:var(--c,var(--accent));opacity:.85}
.kpi.principal{background:linear-gradient(135deg,rgba(124,140,255,.18),rgba(56,214,197,.08));border-color:rgba(124,140,255,.35)}

/* Filtres */
.filtres{position:sticky;top:12px;z-index:5;padding:14px;border-radius:20px;background:rgba(15,19,32,.78);
  border:1px solid var(--bord2);backdrop-filter:blur(16px) saturate(140%);box-shadow:0 18px 50px -20px rgba(0,0,0,.7)}
.ligne{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.ligne+.ligne{margin-top:10px}
.recherche{position:relative;flex:1 1 280px}
.recherche svg{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:var(--faible)}
.recherche input{width:100%;padding:11px 14px 11px 42px;font:inherit;color:var(--txt);background:var(--panel2);
  border:1px solid var(--bord);border-radius:12px;outline:none;transition:.2s}
.recherche input:focus{border-color:var(--accent);box-shadow:0 0 0 4px rgba(124,140,255,.15)}
.chip{--c:var(--accent);display:inline-flex;align-items:center;gap:7px;padding:8px 14px;border-radius:99px;cursor:pointer;
  font-size:14px;font-weight:550;color:var(--doux);border:1px solid var(--bord);background:var(--panel);user-select:none;transition:.18s}
.chip input{display:none}
.chip .pt{width:8px;height:8px;border-radius:50%;background:var(--c);opacity:.35;transition:.18s}
.chip:hover{border-color:var(--bord2);color:var(--txt)}
.chip:has(input:checked){color:var(--txt);border-color:color-mix(in srgb,var(--c) 55%,transparent);background:color-mix(in srgb,var(--c) 14%,transparent)}
.chip:has(input:checked) .pt{opacity:1;box-shadow:0 0 10px var(--c)}
.rayon{display:flex;align-items:center;gap:12px;padding:7px 16px;border-radius:99px;border:1px solid var(--bord);background:var(--panel);font-size:14px;color:var(--doux)}
.rayon b{color:var(--txt);min-width:62px;font-variant-numeric:tabular-nums}
input[type=range]{-webkit-appearance:none;appearance:none;width:110px;height:4px;border-radius:4px;
  background:linear-gradient(90deg,var(--accent) var(--p,30%),rgba(255,255,255,.12) var(--p,30%))}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:16px;height:16px;border-radius:50%;background:#fff;border:3px solid var(--accent);cursor:pointer;box-shadow:0 0 12px rgba(124,140,255,.6)}
input[type=range]::-moz-range-thumb{width:12px;height:12px;border-radius:50%;background:#fff;border:3px solid var(--accent);cursor:pointer}
select{font:inherit;font-size:14px;color:var(--txt);padding:8px 34px 8px 14px;border-radius:99px;border:1px solid var(--bord);cursor:pointer;
  background:var(--panel) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' fill='none' stroke='%238e97ab' stroke-width='2'%3E%3Cpath d='M2 4l4 4 4-4'/%3E%3C/svg%3E") no-repeat right 13px center;
  -webkit-appearance:none;appearance:none}
select option{background:var(--bg2)}
.bascule{display:inline-flex;align-items:center;gap:9px;font-size:14px;color:var(--doux);cursor:pointer;user-select:none;padding:6px 4px}
.bascule input{display:none}
.bascule i{width:34px;height:20px;border-radius:99px;background:rgba(255,255,255,.12);position:relative;transition:.2s;flex:none}
.bascule i::after{content:"";position:absolute;top:3px;left:3px;width:14px;height:14px;border-radius:50%;background:#fff;transition:.2s}
.bascule:has(input:checked){color:var(--txt)}
.bascule:has(input:checked) i{background:var(--accent)}
.bascule:has(input:checked) i::after{left:17px}
.espace{flex:1}
.btn{display:inline-flex;align-items:center;gap:8px;font:inherit;font-size:14px;font-weight:600;padding:9px 16px;border-radius:99px;cursor:pointer;
  color:#0a0d14;background:linear-gradient(100deg,var(--accent),var(--accent2));border:0;transition:.2s}
.btn:hover{filter:brightness(1.1);transform:translateY(-1px)}

/* Résultats */
.barre{display:flex;justify-content:space-between;align-items:center;margin:26px 2px 14px;color:var(--doux);font-size:14px}
.barre b{color:var(--txt)}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px;padding-bottom:70px}
.carte{position:relative;display:flex;flex-direction:column;gap:12px;padding:20px;border-radius:var(--r);background:var(--panel);
  border:1px solid var(--bord);transition:transform .2s,border-color .2s,background .2s;animation:entree .35s ease both}
.carte:hover{transform:translateY(-3px);border-color:var(--bord2);background:var(--panel2)}
.carte::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;pointer-events:none;opacity:0;transition:.25s;
  background:linear-gradient(135deg,var(--c1,var(--accent)),transparent 60%);
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.carte:hover::before{opacity:1}
@keyframes entree{from{opacity:0;transform:translateY(8px)}}
.haut{display:flex;align-items:center;gap:12px}
.logo{width:42px;height:42px;flex:none;border-radius:12px;display:grid;place-items:center;font-weight:800;font-size:15px;letter-spacing:-.02em;color:#fff;
  background:linear-gradient(135deg,hsl(var(--h) 70% 55%),hsl(calc(var(--h) + 40) 70% 40%));box-shadow:inset 0 0 0 1px rgba(255,255,255,.15)}
.ent{min-width:0}
.ent b{display:flex;align-items:center;gap:7px;font-size:14.5px}
.ent small{display:block;color:var(--faible);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cac{font-size:10.5px;font-weight:700;letter-spacing:.04em;padding:2px 7px;border-radius:6px;color:#c9d0ff;background:rgba(124,140,255,.16);border:1px solid rgba(124,140,255,.35)}
.neuf{margin-left:auto;align-self:flex-start;font-size:10.5px;font-weight:800;letter-spacing:.08em;padding:4px 9px;border-radius:99px;color:#fff;
  background:linear-gradient(100deg,#ff8a3d,#ff5c8a);box-shadow:0 4px 16px -4px rgba(255,92,138,.6)}
.titre{font-size:17.5px;font-weight:700;line-height:1.35;letter-spacing:-.01em;text-decoration:none}
.titre:hover{color:#c9d0ff}
.tags{display:flex;gap:6px;flex-wrap:wrap}
.tag{--c:var(--accent);font-size:12px;font-weight:600;padding:3px 10px;border-radius:99px;color:var(--c);
  background:color-mix(in srgb,var(--c) 13%,transparent);border:1px solid color-mix(in srgb,var(--c) 35%,transparent)}
.meta{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13.5px;color:var(--doux)}
.meta span{display:inline-flex;align-items:center;gap:6px}
.meta svg{color:var(--faible);flex:none}
.ok{color:var(--reseau)}
.bas{display:flex;align-items:center;gap:10px;margin-top:auto;padding-top:12px;border-top:1px solid var(--bord)}
.src{font-size:12px;color:var(--faible)}
.det{margin-left:auto;font:inherit;font-size:13px;color:var(--doux);background:none;border:0;cursor:pointer;padding:6px 8px;border-radius:8px}
.det:hover{color:var(--txt);background:var(--panel2)}
.voir{display:inline-flex;align-items:center;gap:6px;font-size:13.5px;font-weight:650;text-decoration:none;padding:8px 14px;border-radius:10px;
  color:var(--txt);background:rgba(124,140,255,.14);border:1px solid rgba(124,140,255,.35);transition:.2s}
.voir:hover{background:rgba(124,140,255,.28)}
.voir svg{transition:.2s}.voir:hover svg{transform:translateX(3px)}
.desc{display:none;font-size:13.5px;color:var(--doux);line-height:1.6;padding:12px 14px;border-radius:10px;background:rgba(0,0,0,.25)}
.carte.ouvert .desc{display:block}
.vide{grid-column:1/-1;text-align:center;padding:70px 20px;color:var(--doux);border:1px dashed var(--bord2);border-radius:var(--r)}
.vide b{display:block;color:var(--txt);font-size:18px;margin-bottom:6px}
footer{color:var(--faible);font-size:12.5px;text-align:center;padding:0 0 40px}
.carte,.ent{min-width:0}.ent{flex:1}
.titre{overflow-wrap:anywhere}
.rayon{white-space:nowrap}
.plusFiltres{display:none}
@media (max-width:700px){
  .wrap{padding:0 14px}header{padding:30px 0 20px}.intro{font-size:15px}
  .kpis{grid-template-columns:repeat(3,1fr);gap:8px}.kpi{padding:12px}.kpi b{font-size:22px}.kpi span{font-size:11.5px}
  .kpi.principal{grid-column:1/-1}
  .grille{grid-template-columns:1fr}.carte{padding:16px}
  .filtres{top:8px;padding:10px;border-radius:16px}
  .chip{padding:6px 11px;font-size:13px}
  .ligne.secondaire{display:none}.filtres.ouvert .ligne.secondaire{display:flex}
  .plusFiltres{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:13px;font-weight:600;color:var(--txt);
    background:var(--panel2);border:1px solid var(--bord2);border-radius:99px;padding:6px 12px;cursor:pointer}
  .rayon{flex:1 1 100%;justify-content:space-between}.rayon input{flex:1}
  select{flex:1}.espace{display:none}.btn{width:100%;justify-content:center}
}
</style>
</head>
<body>
<div class="wrap">
<header>
  <span class="surtitre"><span class="pulse"></span>Veille alternance · rentrée <span class="an"></span></span>
  <h1>Alternances <span class="grad">systèmes, réseaux,<br>cyber &amp; cloud</span></h1>
  <p class="intro">Les offres d'alternance <span class="an"></span> des groupes du CAC 40 et des grands groupes, réunies au même endroit.</p>
  <p class="maj">Mis à jour le <span id="genere"></span></p>
  <div id="demo" class="demo" hidden><b>Données d'exemple fictives.</b> Lancez <code>lancer.bat</code> pour afficher les vraies offres.</div>
</header>

<section class="kpis" id="kpis"></section>

<section class="filtres">
  <div class="ligne">
    <label class="recherche">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input type="search" id="q" placeholder="Rechercher un poste, un groupe, une ville, une techno…">
    </label>
    <label class="chip" style="--c:var(--systeme)"><input type="checkbox" class="dom" value="systeme" checked><span class="pt"></span>Système</label>
    <label class="chip" style="--c:var(--reseau)"><input type="checkbox" class="dom" value="reseau" checked><span class="pt"></span>Réseau</label>
    <label class="chip" style="--c:var(--cyber)"><input type="checkbox" class="dom" value="cyber" checked><span class="pt"></span>Cyber</label>
    <label class="chip" style="--c:var(--cloud)"><input type="checkbox" class="dom" value="cloud" checked><span class="pt"></span>Cloud</label>
    <button class="plusFiltres" id="plusFiltres" type="button">Filtres ▾</button>
  </div>
  <div class="ligne secondaire">
    <label class="rayon" id="blocRayon">Autour de <span id="centre"></span><input type="range" id="rayon" min="5" step="5"><b id="rayonVal"></b></label>
    <select id="groupe"><option value="">Tous les groupes</option></select>
    <select id="tri">
      <option value="recent">Plus récentes</option><option value="proche">Plus proches</option>
      <option value="groupe">Groupe A → Z</option><option value="debut">Date de début</option>
    </select>
    <label class="bascule"><input type="checkbox" id="cac"><i></i>CAC 40</label>
    <label class="bascule"><input type="checkbox" id="nouv"><i></i>Nouvelles</label>
    <label class="bascule"><input type="checkbox" id="an"><i></i><span class="an"></span> confirmé</label>
    <label class="bascule" id="blocSansLoc" title="Offres dont l'adresse exacte n'est pas connue"><input type="checkbox" id="sansLoc" checked><i></i>Sans adresse</label>
    <span class="espace"></span>
    <button class="btn" id="csv"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 4v11m0 0-4-4m4 4 4-4M5 20h14"/></svg>Export CSV</button>
  </div>
</section>

<div class="barre"><span id="resume"></span></div>
<main class="grille" id="grille"></main>
<footer>Sources : La bonne alternance, France Travail et sites carrières des groupes. Vérifiez toujours les informations sur l'annonce d'origine.</footer>
</div>

<script>
const D = __DONNEES__;
const NOMS = {systeme:"Système", reseau:"Réseau", cyber:"Cyber", cloud:"Cloud"};
const SOURCES = {labonnealternance:"La bonne alternance", francetravail:"France Travail", workday:"Site carrières", smartrecruiters:"Site carrières"};
const I = {
  lieu:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
  cal:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
  hor:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  fl:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>'
};
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const norm = s => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const MOIS = ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."];
const dateFr = d => /^\d{4}-\d{2}-\d{2}/.test(d||"") ? `${+d.slice(8,10)} ${MOIS[+d.slice(5,7)-1]} ${d.slice(0,4)}` : "";
const depuis = d => { if (!/^\d{4}-\d{2}-\d{2}/.test(d||"")) return "";
  const j = Math.round((Date.parse(D.aujourdhui) - Date.parse(d.slice(0,10))) / 864e5);
  return j <= 0 ? "aujourd'hui" : j === 1 ? "hier" : j < 31 ? `il y a ${j} j` : `le ${dateFr(d)}`; };
const lienSur = u => /^https?:\/\//i.test(u||"") ? u : "";
const teinte = s => [...norm(s)].reduce((h,c) => (h*31 + c.charCodeAt(0)) % 360, 7);
const initiales = s => (String(s).replace(/[^A-Za-zÀ-ÿ0-9 '\-]/g," ").split(/[\s\-']+/).filter(w => w.length > 1 || /\d/.test(w)).slice(0,2).map(w => w[0]).join("") || String(s)[0] || "?").toUpperCase();
const ilYa7j = new Date(Date.parse(D.aujourdhui) - 7*864e5).toISOString().slice(0,10);

document.querySelectorAll(".an").forEach(e => e.textContent = D.annee);
$("#genere").textContent = D.genere; $("#demo").hidden = !D.demo;
[...new Set(D.offres.map(o => o.g))].sort((a,b)=>a.localeCompare(b,"fr"))
  .forEach(g => $("#groupe").insertAdjacentHTML("beforeend", `<option>${esc(g)}</option>`));

const rg = $("#rayon");
rg.max = D.rayonMax; rg.value = Math.min(D.rayon, D.rayonMax); $("#centre").textContent = D.centre;
const majRayon = () => { $("#rayonVal").textContent = rg.value + " km"; rg.style.setProperty("--p", ((rg.value - rg.min) / (rg.max - rg.min) * 100) + "%"); };
majRayon();
if (!D.centre) { $("#blocRayon").hidden = true; $("#blocSansLoc").hidden = true; }

// Filtres mémorisés d'une ouverture à l'autre
const CLE = "veille-alternance-filtres" + (D.demo ? "-demo" : "");
function sauver(){
  try { localStorage.setItem(CLE, JSON.stringify({q:$("#q").value, doms:[...document.querySelectorAll(".dom")].map(c => c.checked),
    r:rg.value, g:$("#groupe").value, tri:$("#tri").value, cac:$("#cac").checked, nouv:$("#nouv").checked,
    an:$("#an").checked, sl:$("#sansLoc").checked})); } catch (e) {}
}
try {
  const f = JSON.parse(localStorage.getItem(CLE) || "null");
  if (f) {
    $("#q").value = f.q || ""; document.querySelectorAll(".dom").forEach((c,i) => c.checked = f.doms?.[i] ?? true);
    rg.value = Math.min(+f.r || D.rayon, D.rayonMax); majRayon();
    if ([...$("#groupe").options].some(o => o.value === f.g)) $("#groupe").value = f.g;
    if (f.tri) $("#tri").value = f.tri;
    $("#cac").checked = !!f.cac; $("#nouv").checked = !!f.nouv; $("#an").checked = !!f.an; $("#sansLoc").checked = f.sl ?? true;
  }
} catch (e) {}

// Rechargement automatique : la page relit le fichier mis à jour par la recherche automatique
const ouverture = Date.now(); let derniereAction = Date.now();
["click","keydown","input","scroll"].forEach(t => addEventListener(t, () => derniereAction = Date.now(), {passive:true}));
document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - ouverture > 5*60e3) location.reload(); });
setInterval(() => { if (Date.now() - derniereAction > 3*60e3) location.reload(); }, 10*60e3);

function filtrer(){
  const q = norm($("#q").value).split(/\s+/).filter(Boolean);
  const doms = [...document.querySelectorAll(".dom:checked")].map(c => c.value);
  const g = $("#groupe").value, an = $("#an").checked, cac = $("#cac").checked, nouv = $("#nouv").checked;
  const r = +rg.value, sansLoc = $("#sansLoc").checked;
  return D.offres.filter(o =>
    (!D.centre || (o.km == null ? sansLoc : o.km <= r)) &&
    o.d.some(d => doms.includes(d)) && (!g || o.g === g) && (!an || o.a === "oui") &&
    (!cac || o.c) && (!nouv || o.pv >= ilYa7j) &&
    q.every(m => norm([o.t,o.g,o.e,o.l,o.x].join(" ")).includes(m)));
}
const TRIS = {
  recent: (a,b) => (b.p || b.pv).localeCompare(a.p || a.pv),
  proche: (a,b) => (a.km ?? 1e9) - (b.km ?? 1e9),
  groupe: (a,b) => a.g.localeCompare(b.g, "fr"),
  debut:  (a,b) => (a.db || "9999").localeCompare(b.db || "9999"),
};

function carte(o, i){
  const u = lienSur(o.u), debut = o.db ? `Début ${dateFr(o.db)}` : (o.a === "oui" ? `Rentrée ${D.annee}` : "Début non précisé");
  const km = o.km == null ? "" : ` · ${Math.round(o.km)} km`;
  const coul = o.d[0] ? `var(--${o.d[0]})` : "var(--accent)";
  return `<article class="carte" style="--c1:${coul};animation-delay:${Math.min(i,12)*30}ms">
    <div class="haut">
      <div class="logo" style="--h:${teinte(o.g)}">${esc(initiales(o.g))}</div>
      <div class="ent"><b>${esc(o.g)}${o.c ? '<span class="cac">CAC 40</span>' : ""}</b>
        ${o.e && norm(o.e) !== norm(o.g) ? `<small>${esc(o.e)}</small>` : ""}</div>
      ${o.pv >= ilYa7j ? '<span class="neuf">NOUVEAU</span>' : ""}
    </div>
    ${u ? `<a class="titre" href="${esc(u)}" target="_blank" rel="noopener">${esc(o.t)}</a>` : `<span class="titre">${esc(o.t)}</span>`}
    <div class="tags">${o.d.map(d => `<span class="tag" style="--c:var(--${d})">${NOMS[d]}</span>`).join("")}</div>
    <div class="meta">
      <span>${I.lieu}${esc(o.l || "Lieu non précisé")}${km}</span>
      <span class="${o.db || o.a === "oui" ? "ok" : ""}">${I.cal}${debut}</span>
      ${o.p ? `<span>${I.hor}Publiée ${depuis(o.p)}</span>` : ""}
    </div>
    ${o.x ? `<div class="desc">${esc(o.x)}</div>` : ""}
    <div class="bas">
      <span class="src">${esc(SOURCES[o.s] || o.s)}</span>
      ${o.x ? '<button class="det">Détails</button>' : '<span class="espace"></span>'}
      ${u ? `<a class="voir" href="${esc(u)}" target="_blank" rel="noopener">Voir l'offre ${I.fl}</a>` : ""}
    </div>
  </article>`;
}

function afficher(){
  const l = filtrer().sort(TRIS[$("#tri").value]);
  $("#grille").innerHTML = l.length ? l.map(carte).join("")
    : `<div class="vide"><b>Aucune offre ne correspond</b>Élargissez le rayon ou retirez des filtres.</div>`;
  const par = d => l.filter(o => o.d.includes(d)).length;
  const k = [[l.length, D.centre ? `offres · ${rg.value} km autour de ${D.centre}` : "offres", "var(--accent)", "principal"],
    [l.filter(o => o.pv >= ilYa7j).length, "nouvelles cette semaine", "var(--nouveau)"],
    [new Set(l.map(o => o.g)).size, "groupes qui recrutent", "var(--accent2)"],
    ...Object.keys(NOMS).map(d => [par(d), NOMS[d], `var(--${d})`])];
  $("#kpis").innerHTML = k.map(([n,t,c,cl]) => `<div class="kpi ${cl||""}" style="--c:${c}"><b>${n}</b><span>${t}</span></div>`).join("");
  $("#resume").innerHTML = `<b>${l.length}</b> offre${l.length > 1 ? "s" : ""} sur ${D.offres.length} au total`;
  return l;
}

$("#plusFiltres").onclick = () => { const f = $(".filtres"); f.classList.toggle("ouvert");
  $("#plusFiltres").textContent = f.classList.contains("ouvert") ? "Masquer ▴" : "Filtres ▾"; };
document.addEventListener("click", e => {
  const b = e.target.closest(".det");
  if (b) { const c = b.closest(".carte"); c.classList.toggle("ouvert"); b.textContent = c.classList.contains("ouvert") ? "Masquer" : "Détails"; }
});
document.querySelectorAll("input,select").forEach(el => el.addEventListener("input", () => { if (el === rg) majRayon(); afficher(); sauver(); }));

$("#csv").onclick = () => {
  const l = afficher(), c = v => '"' + String(v ?? "").replace(/"/g,'""') + '"';
  const lignes = [["Groupe","CAC 40","Offre","Domaines","Lieu","Distance (km)","Début","Publiée","Source","Lien"].map(c).join(";"),
    ...l.map(o => [o.g, o.c?"oui":"non", o.t, o.d.map(d=>NOMS[d]).join(", "), o.l, o.km == null ? "" : Math.round(o.km), o.db, o.p, SOURCES[o.s] || o.s, o.u].map(c).join(";"))];
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["﻿" + lignes.join("\n")], {type:"text/csv"}));
  a.download = `alternances-${D.annee}.csv`; a.click();
};
afficher();
</script>
</body>
</html>
"""
