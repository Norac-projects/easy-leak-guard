import re
import socket
import subprocess
import sys
import threading
import time

import psutil

_cache = {"name": None, "at": 0.0}
_lock = threading.Lock()


def default_interface() -> str | None:
    """The interface currently carrying internet-bound traffic.

    When a VPN is up this is the tunnel, whatever it happens to be named.
    Runs on the twice-a-second UI loop, so it must not shell out: the socket
    probe below is a routing-table lookup in the kernel, sends no packets and
    costs microseconds on both platforms.
    """
    name = _by_socket()
    if name:
        return name
    return _by_command()


def _by_socket() -> str | None:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("1.1.1.1", 53))  # no packets: routing decision only
            local = sock.getsockname()[0]
        finally:
            sock.close()
    except OSError:
        return None
    if not local or local.startswith(("0.", "127.")):
        return None
    try:
        for name, addrs in psutil.net_if_addrs().items():
            for a in addrs:
                if a.family == socket.AF_INET and a.address == local:
                    return name
    except OSError:
        pass
    return None


def _by_command() -> str | None:
    """Fallback for hosts where the local address can't be mapped to a NIC.

    Cached because it spawns a process - on Windows that is PowerShell.
    """
    with _lock:
        if _cache["name"] and time.time() - _cache["at"] < 5:
            return _cache["name"]
    name = _windows_default() if sys.platform == "win32" else _linux_default()
    with _lock:
        _cache["name"] = name
        _cache["at"] = time.time()
    return name


def _linux_default() -> str | None:
    try:
        with open("/proc/net/route") as f:
            next(f)
            for line in f:
                cols = line.split()
                if len(cols) >= 4 and cols[1] == "00000000":
                    return cols[0]
    except (OSError, StopIteration):
        pass
    try:
        r = subprocess.run(
            ["ip", "route", "get", "1.1.1.1"],
            capture_output=True, text=True, timeout=3,
        )
        m = re.search(r"\bdev\s+(\S+)", r.stdout)
        if m:
            return m.group(1)
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _windows_default() -> str | None:
    try:
        r = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue "
                "| Sort-Object RouteMetric | Select-Object -First 1 "
                "-ExpandProperty InterfaceAlias",
            ],
            capture_output=True, text=True, timeout=8,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return (r.stdout or "").strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def interface_up(name: str) -> bool:
    stats = psutil.net_if_stats().get(name)
    return bool(stats and stats.isup)
