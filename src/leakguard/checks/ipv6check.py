import socket

import psutil

from .public_ip import public_ipv6


def global_ipv6_addresses() -> list[tuple[str, str]]:
    found = []
    for iface, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family != socket.AF_INET6:
                continue
            ip = a.address.split("%")[0].lower()
            if ip.startswith(("fe80", "::1", "fd", "fc")):
                continue
            found.append((iface, ip))
    return found


def ipv6_status(timeout: float = 4) -> tuple[list[tuple[str, str]], str | None]:
    addrs = global_ipv6_addresses()
    egress = public_ipv6(timeout) if addrs else None
    return addrs, egress
