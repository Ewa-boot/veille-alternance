$ErrorActionPreference = "SilentlyContinue"
Unregister-ScheduledTask -TaskName "Veille alternance 2027" -Confirm:$false
$bureau = [Environment]::GetFolderPath("Desktop")
Remove-Item (Join-Path $bureau "Alternances 2027.lnk"), (Join-Path $bureau "Actualiser les alternances.lnk")
Write-Host "Recherche automatique arretee et raccourcis supprimes." -ForegroundColor Green
