# Mettre la veille en ligne (téléphone + alertes par e-mail)

Une fois en place, la recherche tourne **sur GitHub, toutes les heures de 9 h à 18 h**,
même quand votre PC est éteint. Le tableau de bord est un **site consultable sur votre
téléphone**, et vous recevez un **e-mail** à chaque nouvelle offre.

Comptez environ 15 minutes, à faire une seule fois.

## Étape 1 : mot de passe d'application Gmail (pour l'envoi des e-mails)
1. Ouvrez https://myaccount.google.com, puis **Sécurité**, et activez la
   **Validation en deux étapes** si ce n'est pas déjà fait.
2. Ouvrez https://myaccount.google.com/apppasswords.
3. Nom de l'application : `Veille alternance`, puis **Créer**.
4. Notez le code de 16 lettres affiché. Il n'est montré qu'une fois.

## Étape 2 : créer le compte et le dépôt GitHub
1. Créez un compte gratuit sur https://github.com.
2. Cliquez sur **+** (en haut à droite), puis **New repository**.
   - Repository name : `veille-alternance`
   - Choisissez **Public**. C'est nécessaire pour le site gratuit, et le dépôt ne contient aucun mot de passe.
   - Cliquez sur **Create repository**.

## Étape 3 : envoyer les fichiers
1. Extrayez le zip **dans un nouveau dossier**, par exemple sur le Bureau. Ce dossier ne
   doit **pas** contenir votre fichier `.env`.
2. Sur la page du dépôt, cliquez sur **uploading an existing file**.
3. Ouvrez le dossier qui contient `README.md`, sélectionnez **tout** (Ctrl+A) et glissez-le
   dans la page. Le dossier `.github` doit en faire partie.
4. Cliquez sur **Commit changes**.

> Si le dossier `.github` n'a pas été envoyé : cliquez sur **Add file**, puis **Create new
> file**, tapez le nom `.github/workflows/veille.yml`, collez le contenu du fichier du même
> nom, puis **Commit changes**.

## Étape 4 : ranger les clés secrètes
Dans le dépôt, allez dans **Settings**, puis **Secrets and variables**, **Actions**, et
cliquez sur **New repository secret**. Créez ces trois secrets :

| Name | Secret |
|---|---|
| `LBA_API_TOKEN` | votre clé La bonne alternance |
| `MAIL_EXPEDITEUR` | votre adresse Gmail |
| `MAIL_MOT_DE_PASSE` | le code de 16 lettres de l'étape 1 |

Facultatif : `MAIL_DESTINATAIRE`, si les alertes doivent partir vers une autre adresse.
Plus tard, si vous obtenez les clés France Travail : `FT_CLIENT_ID` et `FT_CLIENT_SECRET`.

Les secrets ne sont jamais visibles, ni dans le site ni dans le dépôt.

## Étape 5 : activer le site
Allez dans **Settings**, puis **Pages**, et choisissez **Source : GitHub Actions**.

## Étape 6 : première recherche
1. Ouvrez l'onglet **Actions**. Si un bouton vert le demande, autorisez les workflows.
2. Cliquez sur **Veille alternance**, puis **Run workflow**, et encore **Run workflow**.
3. Après 2 à 3 minutes, une coche verte apparaît. Vous recevez un premier e-mail avec
   toutes les offres trouvées : la première fois, elles sont toutes nouvelles.

Votre site : **https://VOTRE-NOM-GITHUB.github.io/veille-alternance/**

## Étape 7 : sur le téléphone
- **iPhone (Safari)** : ouvrez le site, puis **Partager**, puis **Sur l'écran d'accueil**.
- **Android (Chrome)** : ouvrez le site, puis **⋮**, puis **Ajouter à l'écran d'accueil**
  (ou **Installer l'application**).

L'icône « Alternances » s'ouvre alors comme une application.

## Au quotidien
- Rien à faire : recherche toutes les heures de 9 h à 18 h (heure de Paris), et un e-mail
  seulement s'il y a du nouveau.
- Pour chercher tout de suite : onglet **Actions**, puis **Veille alternance**, puis
  **Run workflow**. C'est possible aussi depuis l'application GitHub sur le téléphone.
- GitHub peut décaler une recherche de quelques minutes aux heures chargées.
- Pour tout arrêter : onglet **Actions**, puis **Veille alternance**, puis **⋯**, puis
  **Disable workflow**.
