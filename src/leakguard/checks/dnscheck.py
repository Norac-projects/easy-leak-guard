import random
import re
import socket
import struct
import subprocess
import sys

WHOAMI_HOST = "whoami.akamai.net"


def system_resolvers() -> list[str]:
    if sys.platform == "win32":
        return _windows_resolvers()
    return _linux_resolvers()


def _linux_resolvers() -> list[str]:
    servers = []
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "nameserver":
                    servers.append(parts[1])
    except OSError:
        pass
    return servers


def _windows_resolvers() -> list[str]:
    r = subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "Get-DnsClientServerAddress -AddressFamily IPv4 | "
            "ForEach-Object { $_.ServerAddresses }",
        ],
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    servers = []
    for line in (r.stdout or "").splitlines():
        ip = line.strip()
        if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ip) and ip not in servers:
            servers.append(ip)
    return servers


def query_a(server: str, host: str, timeout: float = 3) -> str | None:
    if ":" in server:
        return None
    tid = random.randint(0, 0xFFFF)
    header = struct.pack(">HHHHHH", tid, 0x0100, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode() for p in host.split(".")) + b"\x00"
    packet = header + qname + struct.pack(">HH", 1, 1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(packet, (server, 53))
        data, _ = sock.recvfrom(512)
    except OSError:
        return None
    finally:
        sock.close()

    if len(data) < 12 or struct.unpack(">H", data[:2])[0] != tid:
        return None
    ancount = struct.unpack(">H", data[6:8])[0]
    idx = 12
    while idx < len(data) and data[idx] != 0:
        idx += data[idx] + 1
    idx += 5
    try:
        for _ in range(ancount):
            if data[idx] & 0xC0 == 0xC0:
                idx += 2
            else:
                while data[idx] != 0:
                    idx += data[idx] + 1
                idx += 1
            rtype, _, _, rdlen = struct.unpack(">HHIH", data[idx:idx + 10])
            idx += 10
            if rtype == 1 and rdlen == 4:
                return socket.inet_ntoa(data[idx:idx + 4])
            idx += rdlen
    except (IndexError, struct.error):
        return None
    return None


def dns_egress_ip(timeout: float = 3) -> tuple[str | None, str | None]:
    """Ask the configured resolver who it is, as seen from the outside.

    Returns (egress_ip, resolver_used). The egress IP is what authoritative
    servers on the internet see your DNS queries coming from - the whole
    point of the check. If it stops matching the baseline recorded at arm
    time, DNS is no longer going out through the tunnel.
    """
    for server in system_resolvers():
        ip = query_a(server, WHOAMI_HOST, timeout)
        if ip:
            return ip, server
    return None, None
