import json

from .checks.public_ip import CLOUDFLARE_IPS
from .config import config_dir

STATE_PATH = config_dir() / "state.json"


class KillSwitch:
    """Firewall state holder. Modes:
    off   - no rules
    guard - armed baseline: outbound only via the tunnel + whitelist
    full  - lockdown after a confirmed wrong exit IP
    """

    def __init__(self, backend, config):
        self.backend = backend
        self.config = config
        self.mode = "off"

    @property
    def blocking(self) -> bool:
        return self.mode == "full"

    def _allowed(self) -> list[str]:
        ips = list(CLOUDFLARE_IPS)
        ips += [ip for ip in (self.config["extra_allowed_ips"] or []) if ip]
        dns = self.config["expected_dns_ip"]
        if dns:
            ips.append(dns)
        seen = []
        for ip in ips:
            if ip not in seen:
                seen.append(ip)
        return seen

    def apply(self, mode: str, iface: str | None, expected_ip: str | None):
        self.backend.apply(mode, iface, self._allowed(), bool(self.config["allow_lan"]))
        self.mode = mode
        self._save(mode, iface, expected_ip)

    def clear(self):
        self.backend.unblock()
        self.mode = "off"
        try:
            STATE_PATH.unlink(missing_ok=True)
        except OSError:
            pass

    def sync(self):
        try:
            active = self.backend.active()
        except Exception:
            active = False
        if active:
            self.mode = self.load_state().get("mode", "full")
        else:
            self.mode = "off"

    def _save(self, mode, iface, expected_ip):
        try:
            STATE_PATH.write_text(
                json.dumps(
                    {"mode": mode, "interface": iface, "expected_ip": expected_ip}
                )
            )
        except OSError:
            pass

    @staticmethod
    def load_state() -> dict:
        try:
            return json.loads(STATE_PATH.read_text())
        except (OSError, json.JSONDecodeError):
            return {}
