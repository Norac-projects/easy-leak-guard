import sys
from pathlib import Path

from . import APP_NAME
from .config import config_dir

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "EasyLeakGuard"


def _launch_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    entry = Path(__file__).resolve().parents[2] / "main.py"
    return f'"{sys.executable}" "{entry}"'


def set_autostart(enabled: bool) -> bool:
    try:
        if sys.platform == "win32":
            return _set_windows(enabled)
        return _set_linux(enabled)
    except OSError:
        return False


def is_enabled() -> bool:
    try:
        if sys.platform == "win32":
            return _get_windows()
        return _linux_desktop().exists()
    except OSError:
        return False


def _set_windows(enabled: bool) -> bool:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
    return True


def _get_windows() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, VALUE_NAME)
            return True
    except FileNotFoundError:
        return False


def _linux_desktop() -> Path:
    return Path.home() / ".config" / "autostart" / "easy-leak-guard.desktop"


def _set_linux(enabled: bool) -> bool:
    path = _linux_desktop()
    if not enabled:
        path.unlink(missing_ok=True)
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_NAME}\n"
        f"Exec={_launch_command().replace(chr(34), '')}\n"
        "X-GNOME-Autostart-enabled=true\n"
    )
    return True
