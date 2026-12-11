import socket

import psutil


def local_ipv4_addresses() -> list[tuple[str, str]]:
    out = []
    for iface, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family == socket.AF_INET and not a.address.startswith("127."):
                out.append((iface, a.address))
    return out
