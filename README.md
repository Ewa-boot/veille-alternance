# Veille alternance 2027 — Systèmes, réseaux, cybersécurité, cloud

Outil qui collecte les offres d'alternance (apprentissage et contrat pro) des
**entreprises du CAC 40 et d'autres grands groupes**, ne garde que celles en
**système, réseau, cybersécurité ou cloud** pour la **rentrée 2027**, et les
présente dans un tableau de bord HTML filtrable, avec un export CSV pour Excel.

Il n'a besoin que de Python 3.9 ou plus récent, sans aucune autre installation.

> **Version en ligne (téléphone + e-mail, sans PC allumé)** : voir `GUIDE-EN-LIGNE.md`.

## 1. Démarrage rapide

```bash
python -m alternance demo --ouvrir        # aperçu avec des données fictives
```

1. Copiez `.env.example` en `.env`.
2. Renseignez au moins une des deux clés gratuites (section 2).
3. Lancez :

```bash
python -m alternance sources              # vérifie quelles sources sont prêtes
python -m alternance collecter --ouvrir   # collecte, puis ouvre le rapport
```

Les résultats sont écrits dans `sortie/alternances.html` et `sortie/alternances.csv`.
L'historique est gardé dans `data/offres.db`. Le tableau de bord signale les
offres **NOUVEAU**, c'est-à-dire celles apparues depuis moins de 7 jours.

## 2. Sources

| Source | Ce qu'elle couvre | Accès |
|---|---|---|
| **La bonne alternance** (API officielle de l'État) | Offres d'alternance de France Travail, des partenaires (Hellowork, etc.) et des entreprises | Jeton gratuit sur https://api.apprentissage.beta.gouv.fr → `LBA_API_TOKEN` |
| **France Travail – Offres d'emploi v2** | Contrats d'apprentissage (E2) et de professionnalisation (FS) | Application gratuite sur https://francetravail.io → `FT_CLIENT_ID`, `FT_CLIENT_SECRET` |
| **Workday** (sites carrières de nombreux grands groupes) | Les offres publiées directement sur le site carrières | Sans clé, à configurer pour chaque entreprise (section 3) |
| **SmartRecruiters** | Pareil | Sans clé, à configurer pour chaque entreprise (section 3) |

Si une source n'est pas configurée, elle est simplement ignorée.

## 3. Relier le site carrières d'une entreprise

Ouvrez le site carrières de l'entreprise et regardez l'URL d'une offre :

- **Workday** : `https://XXX.wd3.myworkdayjobs.com/fr-FR/SITE/job/...`
  ```json
  "ats": {"type": "workday", "host": "XXX.wd3.myworkdayjobs.com", "tenant": "XXX", "site": "SITE"}
  ```
  Le `tenant` correspond souvent au début du `host`. Pour le vérifier, ouvrez
  les outils développeur du navigateur (onglet Réseau) et cherchez la requête
  `/wday/cxs/<tenant>/<site>/jobs`.
- **SmartRecruiters** : `https://jobs.smartrecruiters.com/IDENTIFIANT/...`
  ```json
  "ats": {"type": "smartrecruiters", "id": "IDENTIFIANT"}
  ```

Ajoutez aussi `"site_carrieres": "https://..."` : le lien apparaîtra dans la
section « Sites carrières » du rapport.

## 4. Zone de recherche : Paris par défaut

- Le tableau de bord s'ouvre sur les offres situées **à 30 km au plus de Paris**.
  Le curseur « Autour de Paris » permet d'élargir le rayon jusqu'à 100 km.
- Les offres sans adresse précise (par exemple « Île-de-France ») restent affichées.
  Décochez « Inclure les offres sans adresse précise » pour les masquer.
- Pour aller au-delà de 100 km, relancez la collecte avec un rayon plus grand :
  `python -m alternance collecter --rayon 200 --ouvrir`
- Pour changer de ville ou modifier les valeurs par défaut, éditez dans `config.json`
  `centre` (nom, latitude, longitude, code INSEE de la commune), `rayon_defaut_km`
  et `rayon_collecte_km`.

## 5. Réglages (`config.json`)

- `annee_cible` : 2027.
- `mode_annee` : `large` (par défaut) garde les offres qui mentionnent 2027 **ou**
  qui ne précisent pas d'année. Les offres qui démarrent en 2026 sont écartées.
  `strict` (ou l'option `--strict`) ne garde que celles où 2027 est explicite.
- `entreprises` : 40 groupes du CAC 40 et 18 autres grands groupes (EDF, SNCF,
  Sopra Steria, Atos, BPCE, OVHcloud…). Chaque groupe a des **alias** qui
  servent à reconnaître ses filiales (Orange Cyberdefense, Axians pour Vinci,
  CA-GIP pour le Crédit Agricole…). La composition du CAC 40 change : mettez la
  liste à jour au besoin.
- `garder_hors_groupes` : passez à `true` pour garder aussi les autres entreprises.
- `masquer_apres_jours` : une offre qui n'a pas été revue depuis N jours est
  considérée comme expirée et n'apparaît plus.
- Mots-clés par domaine : dictionnaire `DOMAINES` dans `alternance/filtres.py`.

## 6. Mise à jour automatique (Windows)

Double-cliquez **une seule fois** sur **`planifier.bat`**. Cela :
- programme une recherche automatique **toutes les heures de 9 h à 18 h**. Elle tourne en
  arrière-plan, sans fenêtre, et se lance au démarrage du PC s'il était éteint à l'heure prévue ;
- affiche une **notification Windows** dès que de nouvelles offres sont trouvées. Le bouton
  « Voir les offres » de la notification ouvre le tableau de bord ;
- crée deux raccourcis sur le Bureau : **Alternances 2027** (voir les offres) et
  **Actualiser les alternances** (lancer une recherche tout de suite).

Si la page reste ouverte, elle se recharge seule après une recherche et garde vos filtres.
Le déroulement de la dernière recherche est enregistré dans `sortie/journal.txt`.
Pour tout arrêter : **`deplanifier.bat`**. Pour changer les horaires : `outils/planifier.ps1`
(lignes `$debut`, `$fin`, `$intervalle`), puis relancez `planifier.bat`.
Pour tester la notification : `python -m alternance tester-alerte`.

Sous Linux ou macOS, ajoutez avec `crontab -e` :
`0 9-18 * * * cd /chemin/veille-alternance && python3 -m alternance collecter --silencieux --alerte`

## 7. Tests

```bash
python -m unittest -v
```

## Limites

- L'outil ne récupère pas d'offres sur LinkedIn ni sur Indeed, qui interdisent la
  collecte automatique. Le rapport donne à la place, pour chaque groupe, des
  liens de recherche prêts à l'emploi (Google, LinkedIn, Indeed).
- Beaucoup d'offres n'indiquent pas de date de début. Elles apparaissent avec
  la mention « non précisé » : vérifiez la date sur l'annonce.
- Les offres pour la rentrée 2027 sont surtout publiées entre janvier et
  juin 2027. Lancez une collecte régulièrement.
