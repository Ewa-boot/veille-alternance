# Programme la recherche automatique des offres et cree les raccourcis sur le Bureau.
$ErrorActionPreference = "Stop"
$dossier = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$nomTache = "Veille alternance 2027"
$debut = "09:00"      # premiere recherche de la journee
$fin = "18:00"        # derniere recherche de la journee
$intervalle = 1       # en heures

# Trouver Python (et sa version sans fenetre, pythonw.exe)
$py = $null
foreach ($cmd in @("python", "py")) {
    try { $py = (& $cmd -c "import sys; print(sys.executable)" 2>$null | Select-Object -First 1).Trim() } catch {}
    if ($py -and (Test-Path $py)) { break } else { $py = $null }
}
if (-not $py) {
    Write-Host "Python est introuvable. Installez-le depuis python.org puis relancez planifier.bat." -ForegroundColor Red
    exit 1
}
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
if (-not (Test-Path $pyw)) { $pyw = $py }

# Tache planifiee : tous les jours de $debut a $fin, toutes les $intervalle h,
# et des que possible si le PC etait eteint a l'heure prevue
$action = New-ScheduledTaskAction -Execute $pyw -Argument "-m alternance collecter --silencieux --alerte" -WorkingDirectory $dossier
$declencheurs = New-ScheduledTaskTrigger -Daily -At $debut
$duree = ([datetime]$fin - [datetime]$debut) + (New-TimeSpan -Minutes 1)
$declencheurs.Repetition = (New-ScheduledTaskTrigger -Once -At $debut -RepetitionInterval (New-TimeSpan -Hours $intervalle) -RepetitionDuration $duree).Repetition
$reglages = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName $nomTache -Action $action -Trigger $declencheurs -Settings $reglages `
    -Description "Recherche les nouvelles offres d'alternance (systemes, reseaux, cyber, cloud)." -Force | Out-Null

# Raccourcis sur le Bureau
$bureau = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell
$r = $ws.CreateShortcut((Join-Path $bureau "Alternances 2027.lnk"))
$r.TargetPath = Join-Path $dossier "sortie\alternances.html"
$r.Description = "Ouvrir le tableau de bord des alternances"
$r.Save()
$r = $ws.CreateShortcut((Join-Path $bureau "Actualiser les alternances.lnk"))
$r.TargetPath = Join-Path $dossier "lancer.bat"
$r.WorkingDirectory = $dossier
$r.IconLocation = "shell32.dll,238"
$r.Description = "Chercher les nouvelles offres maintenant"
$r.Save()

Write-Host ""
Write-Host "C'est en place !" -ForegroundColor Green
Write-Host "- Recherche automatique toutes les $intervalle h, de $debut a $fin, en arriere-plan."
Write-Host "- Une notification Windows vous previent des qu'il y a de nouvelles offres."
Write-Host "- Sur le Bureau : 'Alternances 2027' (voir les offres) et 'Actualiser les alternances' (chercher maintenant)."
Write-Host ""
& $py -m alternance tester-alerte | Out-Null
Write-Host "Une notification de test vient de s'afficher en bas a droite de l'ecran."
Write-Host ""
Write-Host "Premiere recherche en cours (environ 1 minute)..."
& $py -m alternance collecter --alerte | Select-Object -Last 4
