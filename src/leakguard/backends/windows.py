import subprocess

import psutil

from .base import FirewallBackend

RULE_PREFIX = "EasyLeakGuard"


def _ps(script: str):
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def _q(name: str) -> str:
    return "'" + name.replace("'", "''") + "'"


class WindowsFirewall(FirewallBackend):
    name = "windows firewall"

    def apply(self, mode, tunnel_iface, allowed_ips, allow_lan):
        cmds = [
            f"Get-NetFirewallRule -DisplayName '{RULE_PREFIX}*' "
            "-ErrorAction SilentlyContinue | Remove-NetFirewallRule",
            f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} DHCP' "
            "-Direction Outbound -Protocol UDP -RemotePort 67 -Action Allow | Out-Null",
            f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} Loopback' "
            "-Direction Outbound -RemoteAddress 127.0.0.1 -Action Allow | Out-Null",
        ]
        if mode == "guard" and tunnel_iface:
            cmds.append(
                f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} Tunnel' "
                f"-Direction Outbound -InterfaceAlias {_q(tunnel_iface)} "
                "-Action Allow | Out-Null"
            )
        if allowed_ips:
            ips = ",".join(f"'{ip}'" for ip in allowed_ips)
            cmds.append(
                f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} Endpoints' "
                f"-Direction Outbound -RemoteAddress {ips} -Action Allow | Out-Null"
            )
        if mode == "guard" and allow_lan:
            cmds.append(
                f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} LAN' "
                "-Direction Outbound -RemoteAddress LocalSubnet -Action Allow | Out-Null"
            )
        if mode == "full":
            for proto in ("UDP", "TCP"):
                cmds.append(
                    f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} DNS' "
                    f"-Direction Outbound -Protocol {proto} -RemotePort 53 "
                    "-Action Allow | Out-Null"
                )
        else:
            # Windows: Block beats Allow, so scope the DNS block to every
            # interface except the tunnel - queries can only leave through it.
            others = [n for n in psutil.net_if_stats() if n != tunnel_iface]
            if others:
                aliases = ",".join(_q(n) for n in others)
                for proto in ("UDP", "TCP"):
                    cmds.append(
                        f"New-NetFirewallRule -DisplayName '{RULE_PREFIX} NoDNS' "
                        f"-Direction Outbound -Protocol {proto} -RemotePort 53 "
                        f"-InterfaceAlias {aliases} -Action Block | Out-Null"
                    )
        cmds.append("Set-NetFirewallProfile -All -DefaultOutboundAction Block")
        r = _ps("; ".join(cmds))
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip() or "firewall change failed (missing admin?)")

    def unblock(self):
        _ps(
            "; ".join(
                [
                    "Set-NetFirewallProfile -All -DefaultOutboundAction Allow",
                    f"Get-NetFirewallRule -DisplayName '{RULE_PREFIX}*' "
                    "-ErrorAction SilentlyContinue | Remove-NetFirewallRule",
                ]
            )
        )

    def active(self):
        r = _ps(
            "@(Get-NetFirewallProfile | "
            "Where-Object { $_.DefaultOutboundAction -eq 'Block' }).Count"
        )
        try:
            return int((r.stdout or "0").strip()) > 0
        except ValueError:
            return False
