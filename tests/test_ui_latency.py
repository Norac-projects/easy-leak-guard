"""Measures how fast the UI learns about a firewall change.

The bug this exists to prevent: blocking happened immediately (ping died at
once) but the window kept showing the old state for seconds, because state
transitions made on the network thread only reached the UI on some later tick.
"""

import sys
import threading
import time
import types

sys.path.insert(0, "src")

qtcore = types.ModuleType("PySide6.QtCore")


class BoundSignal:
    def __init__(self):
        self.calls = []
        self.handlers = []

    def connect(self, fn):
        self.handlers.append(fn)

    def emit(self, *a):
        self.calls.append(a)
        for h in self.handlers:
            h(*a)


class Signal:
    def __init__(self, *a):
        pass

    def __get__(self, obj, owner):
        key = "_sig" + str(id(self))
        if not hasattr(obj, key):
            setattr(obj, key, BoundSignal())
        return getattr(obj, key)


class QObject:
    def __init__(self):
        pass


qtcore.QObject = QObject
qtcore.Signal = Signal
pyside = types.ModuleType("PySide6")
pyside.QtCore = qtcore
sys.modules["PySide6"] = pyside
sys.modules["PySide6.QtCore"] = qtcore
psutil = types.ModuleType("psutil")
psutil.net_if_stats = lambda: {}
psutil.net_if_addrs = lambda: {}
sys.modules["psutil"] = psutil

import leakguard.monitor as m  # noqa: E402
from leakguard.controls import Controls  # noqa: E402

world = {"exit": "1.1.1.1", "iface": "tun0", "delay": 0.0}


def fake_ip(timeout):
    time.sleep(world["delay"])
    return world["exit"]


m.public_ipv4 = fake_ip
m.default_interface = lambda: world["iface"]
m.ipv6_status = lambda t: ([], None)
m.system_resolvers = lambda: ["10.8.0.1"]


class Cfg:
    d = {
        "poll_interval": 2, "http_timeout": 2, "recovery_interval": 1,
        "mode": "auto-block", "manual_interface": "", "dns_leak_detection": False,
        "expected_dns_ip": "", "extra_allowed_ips": [], "allow_lan": True,
    }

    def __getitem__(self, k):
        return Cfg.d[k]


class Hist:
    def __init__(self):
        self.n = 0

    def open_event(self, k, d):
        self.n += 1
        return self.n

    def close_event(self, i):
        pass

    def log(self, k, d):
        pass


class KS:
    """Records the wall-clock instant the firewall actually changed."""

    def __init__(self):
        self.mode = "off"
        self.changed_at = 0.0

    @property
    def blocking(self):
        return self.mode == "full"

    def apply(self, mode, iface, expected):
        if mode != self.mode:
            self.changed_at = time.time()
        self.mode = mode

    def clear(self):
        self.mode = "off"
        self.changed_at = time.time()


passed = []


def check(name, cond):
    assert cond, name
    passed.append(name)
    print(f"  ok  {name}")


seen = []
ctl = Controls()
mon = m.Monitor(Cfg(), Hist(), KS(), ctl)
mon.snapshot.connect(lambda s: seen.append((s.state, s.ks_mode, time.time())))

worker = threading.Thread(target=mon.run, daemon=True)
worker.start()


def wait_for(pred, timeout=6):
    end = time.time() + timeout
    while not pred() and time.time() < end:
        time.sleep(0.002)
    return pred()


def first_after(t, predicate):
    for state, ks_mode, when in seen:
        if when >= t and predicate(state, ks_mode):
            return when
    return None


print("A. UI keeps refreshing on its own")
time.sleep(1.0)
check(f"snapshots arrive continuously ({len(seen)} in 1s)", len(seen) >= 3)

ctl.send("arm")
check("armed and protected", wait_for(lambda: mon.expected_ip == "1.1.1.1"))
wait_for(lambda: any(s[0] == "protected" for s in seen))

print("B. lockdown reaches the screen immediately")
world["delay"] = 0.4  # network verification is not instant
mark = time.time()
world["exit"] = "9.9.9.9"  # silent server switch
check("firewall locks down", wait_for(lambda: mon.killswitch.mode == "full"))

fw_at = mon.killswitch.changed_at
ui_at = first_after(fw_at - 0.001, lambda st, ks: ks == "full")
check("UI was told about the lockdown", ui_at is not None)
lag = (ui_at - fw_at) * 1000
check(f"UI shows blocked {lag:.0f}ms after the firewall changed", lag < 100)

ui_state = next(s for s in seen if s[2] >= fw_at and s[1] == "full")
check(f"state reads '{ui_state[0]}' not a stale value", ui_state[0] == "blocked")

print("C. recovery reaches the screen immediately")
world["exit"] = "1.1.1.1"
check("firewall lifts the lockdown", wait_for(lambda: mon.killswitch.mode == "guard"))
fw_at = mon.killswitch.changed_at
ui_at = first_after(fw_at - 0.001, lambda st, ks: ks == "guard")
check("UI was told about the recovery", ui_at is not None)
lag = (ui_at - fw_at) * 1000
check(f"UI clears blocked {lag:.0f}ms after the firewall changed", lag < 100)

print("D. tunnel drop shows up without waiting on the network")
world["delay"] = 3.0  # every network call now stalls for 3s
before = time.time()
world["iface"] = "eth0"  # VPN process dies
check("UI reports reconnecting",
      wait_for(lambda: any(s[0] == "reconnecting" and s[2] > before for s in seen), 3))
first = next(s for s in seen if s[0] == "reconnecting" and s[2] > before)
lag = (first[2] - before) * 1000
check(f"shown in {lag:.0f}ms despite a 3s network stall", lag < 500)

mon.stop()
worker.join(timeout=3)
check("worker exits cleanly", not worker.is_alive())

print(f"\nALL {len(passed)} CHECKS PASS")
