"""Notification système quand de nouvelles offres sont trouvées.

Windows : notification native (centre de notifications), via PowerShell, sans
fenêtre. Un clic sur « Voir les offres » ouvre le tableau de bord.
macOS : osascript. Linux : notify-send. En cas d'échec, rien n'est bloqué.
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

# Identifiant d'application de PowerShell, autorisé à afficher des notifications
AUMID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
SANS_FENETRE = 0x08000000  # CREATE_NO_WINDOW


def textes(nouvelles: list, max_lignes: int = 3) -> tuple[str, str]:
    n = len(nouvelles)
    titre = f"{n} nouvelle{'s' if n > 1 else ''} offre{'s' if n > 1 else ''} d'alternance"
    lignes = [f"{o.groupe or o.entreprise} · {o.titre}" for o in nouvelles[:max_lignes]]
    if n > max_lignes:
        lignes.append(f"… et {n - max_lignes} autre{'s' if n - max_lignes > 1 else ''}")
    return titre, "\n".join(lignes)


def _xml_windows(titre: str, corps: str, page: Path) -> str:
    lien = quoteattr(page.resolve().as_uri())
    return (
        f'<toast activationType="protocol" launch={lien} scenario="reminder">'
        '<visual><binding template="ToastGeneric">'
        f"<text>{escape(titre)}</text><text>{escape(corps)}</text>"
        "</binding></visual>"
        f'<actions><action content="Voir les offres" activationType="protocol" arguments={lien}/>'
        '<action content="Plus tard" activationType="system" arguments="dismiss"/></actions>'
        '<audio src="ms-winsoundevent:Notification.Default"/></toast>'
    )


def _windows(titre: str, corps: str, page: Path) -> None:
    xml_b64 = base64.b64encode(_xml_windows(titre, corps, page).encode("utf-8")).decode()
    script = f"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{xml_b64}')))
$t = New-Object Windows.UI.Notifications.ToastNotification $x
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{AUMID}').Show($t)
"""
    commande = base64.b64encode(script.encode("utf-16-le")).decode()
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-EncodedCommand", commande],
                       capture_output=True, text=True, timeout=60, creationflags=SANS_FENETRE)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])


def notifier(titre: str, corps: str, page: Path) -> None:
    if sys.platform == "win32":
        _windows(titre, corps, page)
    elif sys.platform == "darwin":
        subprocess.run(["osascript", "-e",
                        f"display notification {quoteattr(corps)[1:-1]!r} with title {titre!r} sound name \"Glass\""],
                       capture_output=True, timeout=30)
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "Veille alternance", titre, corps], capture_output=True, timeout=30)
    else:
        raise RuntimeError("aucun système de notification disponible sur cet ordinateur")
