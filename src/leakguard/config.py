import json
import os
import sys
from pathlib import Path

DEFAULTS = {
    "poll_interval": 2,
    "http_timeout": 2,
    "recovery_interval": 1,
    "mode": "auto-block",  # "auto-block" or "monitor"
    "dark_mode": True,
    "extra_allowed_ips": [],
    "manual_interface": "",
    "dns_leak_detection": False,
    "expected_dns_ip": "",
    "allow_lan": True,
    "autostart": False,
}


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    d = base / "EasyLeakGuard"
    d.mkdir(parents=True, exist_ok=True)
    return d


class Config:
    def __init__(self):
        self.path = config_dir() / "config.json"
        self.data = dict(DEFAULTS)
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text()))
            except (OSError, json.JSONDecodeError):
                pass

    def save(self):
        try:
            self.path.write_text(json.dumps(self.data, indent=2))
        except OSError:
            pass

    def __getitem__(self, key):
        return self.data.get(key, DEFAULTS.get(key))

    def __setitem__(self, key, value):
        self.data[key] = value
        self.save()
