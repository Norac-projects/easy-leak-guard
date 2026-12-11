class FirewallBackend:
    name = "none"

    def apply(self, mode: str, tunnel_iface: str | None,
              allowed_ips: list[str], allow_lan: bool) -> None:
        """mode 'guard': outbound only via tunnel_iface (+ whitelist).
        mode 'full': lockdown, whitelist and reconnect traffic only."""
        raise NotImplementedError

    def unblock(self) -> None:
        raise NotImplementedError

    def active(self) -> bool:
        raise NotImplementedError
