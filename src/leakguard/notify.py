import shutil
import subprocess
import sys

from PySide6.QtWidgets import QSystemTrayIcon


def desktop_notify(tray: QSystemTrayIcon | None, title: str, message: str):
    if tray is not None and QSystemTrayIcon.isSystemTrayAvailable():
        tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Warning, 10000)
        return
    if sys.platform != "win32" and shutil.which("notify-send"):
        subprocess.run(["notify-send", "-u", "critical", title, message])
