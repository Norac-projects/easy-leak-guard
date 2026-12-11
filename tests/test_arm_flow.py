"""End-to-end: the real monitor loop in a background thread, Arm clicked from
the main thread - the exact path that used to silently swallow the click."""

import sys
import threading
import time
import types

sys.path.insert(0, "src")

qtcore = types.ModuleType("PySide6.QtCore")


class BoundSignal:
    def __init__(self):
        self.calls = []

    def connect(self, fn):
        pass

    def emit(self, *a):
        self.calls.append(a)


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

m.public_ipv4 = lambda t: (time.sleep(0.3), "1.1.1.1")[1]  # realistic slow HTTP
m.default_interface = lambda: "tun0"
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
    def __init__(self):
        self.mode = "off"
        self.log = []

    @property
    def blocking(self):
        return self.mode == "full"

    def apply(self, mode, iface, expected):
        self.mode = mode
        self.log.append((mode, iface, time.time()))

    def clear(self):
        self.mode = "off"
        self.log.append(("off", None, time.time()))


def wait_for(pred, timeout=3):
    end = time.time() + timeout
    while not pred() and time.time() < end:
        time.sleep(0.005)
    return pred()


passed = []


def check(name, cond):
    assert cond, name
    passed.append(name)
    print(f"  ok  {name}")


ctl = Controls()
mon = m.Monitor(Cfg(), Hist(), KS(), ctl)
worker = threading.Thread(target=mon.run, daemon=True)
worker.start()
time.sleep(0.3)

check("no firewall rules touched before Arm", mon.killswitch.mode == "off")

clicked = time.time()
ctl.send("arm")  # exactly what MainWindow._on_arm does
check("Arm installs guard rules", wait_for(lambda: mon.killswitch.mode == "guard"))
latency = (mon.killswitch.log[0][2] - clicked) * 1000
check(f"click handled in {latency:.0f}ms despite slow network in the loop", latency < 600)
check("baseline exit IP confirmed by the net loop",
      wait_for(lambda: mon.expected_ip == "1.1.1.1", 4))
check("log panel gets the arm message",
      any("Armed on tun0" in c[0] for c in mon.log.calls))
check("UI reports protected", mon._build_snapshot("tun0").state == "protected")

ctl.send("disarm")
check("Disarm removes rules", wait_for(lambda: mon.killswitch.mode == "off"))
check("monitor no longer armed", not mon._armed)

mon.stop()
worker.join(timeout=2)
check("worker exits cleanly on stop", not worker.is_alive())

print(f"\nALL {len(passed)} CHECKS PASS")
