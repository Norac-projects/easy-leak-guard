import ctypes
import os
import sys


def current_os() -> str:
    return "windows" if sys.platform == "win32" else "linux"


def is_elevated() -> bool:
    if current_os() == "windows":
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def elevation_hint() -> str:
    if current_os() == "windows":
        return "Right-click the app and choose \"Run as administrator\"."
    return "Relaunch with: sudo python main.py (or sudo ./EasyLeakGuard)"


def get_backend():
    if current_os() == "windows":
        from .windows import WindowsFirewall
        return WindowsFirewall()
    from .linux import LinuxFirewall
    return LinuxFirewall()
