import subprocess

from .base import FirewallBackend

TABLE = "easyleakguard"

LAN_V4 = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"]


class LinuxFirewall(FirewallBackend):
    name = "nftables"

    def apply(self, mode, tunnel_iface, allowed_ips, allow_lan):
        # Declare-then-flush-then-define in a single nft transaction: the swap
        # is atomic, so there is never an instant without a drop policy.
        lines = [
            f"table inet {TABLE} {{}}",
            f"flush table inet {TABLE}",
            f"table inet {TABLE} {{",
            "  chain output {",
            "    type filter hook output priority -10; policy drop;",
            '    oifname "lo" accept',
            "    udp sport 68 udp dport 67 accept",
            "    meta l4proto icmpv6 accept",
        ]
        if mode == "guard" and tunnel_iface:
            lines.append(f'    oifname "{tunnel_iface}" accept')
        for ip in allowed_ips:
            fam = "ip6" if ":" in ip else "ip"
            lines.append(f"    {fam} daddr {ip} accept")
        if mode == "full":
            lines.append("    udp dport 53 accept")
            lines.append("    tcp dport 53 accept")
        else:
            # guard: DNS may only travel through the tunnel or whitelist,
            # both already accepted above - kill anything else on port 53
            # so resolver queries can't slip out via the LAN or the ISP.
            lines.append("    udp dport 53 drop")
            lines.append("    tcp dport 53 drop")
        if mode == "guard" and allow_lan:
            for net in LAN_V4:
                lines.append(f"    ip daddr {net} accept")
            lines.append("    ip6 daddr fe80::/10 accept")
        lines += ["  }", "}"]
        r = subprocess.run(
            ["nft", "-f", "-"],
            input="\n".join(lines),
            text=True,
            capture_output=True,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip() or "nft failed (missing root?)")

    def unblock(self):
        subprocess.run(
            ["nft", "delete", "table", "inet", TABLE],
            capture_output=True,
            text=True,
        )

    def active(self):
        r = subprocess.run(["nft", "list", "tables"], capture_output=True, text=True)
        return TABLE in (r.stdout or "")
