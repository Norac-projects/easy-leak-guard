import re

import psutil

TUNNEL_PATTERN = re.compile(
    r"(tun|tap|wg|ppp|wintun|wireguard|openvpn|nordlynx|proton|mullvad|tailscale)",
    re.IGNORECASE,
)


def tunnel_interfaces() -> list[tuple[str, bool]]:
    found = []
    for name, st in psutil.net_if_stats().items():
        if TUNNEL_PATTERN.search(name):
            found.append((name, st.isup))
    return found


def active_tunnels() -> list[str]:
    return [name for name, up in tunnel_interfaces() if up]
