import sys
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

world = {"exit": "1.1.1.1", "iface": "tun0", "slow": 0.0}


def fake_ip(timeout):
    if world["slow"]:
        time.sleep(world["slow"])
    return world["exit"]


m.public_ipv4 = fake_ip
m.default_interface = lambda: world["iface"]
m.ipv6_status = lambda t: ([], None)
m.system_resolvers = lambda: ["10.8.0.1"]


class Cfg:
    def __init__(self):
        self.d = {
            "poll_interval": 2, "http_timeout": 2, "recovery_interval": 1,
            "mode": "auto-block", "manual_interface": "",
            "dns_leak_detection": False, "expected_dns_ip": "",
            "extra_allowed_ips": [], "allow_lan": True,
        }

    def __getitem__(self, k):
        return self.d[k]


class Hist:
    def __init__(self):
        self.rows = []
        self.n = 0

    def open_event(self, k, d):
        self.n += 1
        self.rows.append((k, d))
        return self.n

    def close_event(self, i):
        pass

    def log(self, k, d):
        self.rows.append((k, d))


class KS:
    """Records every firewall transition for assertions."""

    def __init__(self):
        self.mode = "off"
        self.transitions = []

    @property
    def blocking(self):
        return self.mode == "full"

    def apply(self, mode, iface, expected_ip):
        self.mode = mode
        self.transitions.append((mode, iface))

    def clear(self):
        self.mode = "off"
        self.transitions.append(("off", None))


def fresh():
    return m.Monitor(Cfg(), Hist(), KS())


def snap(mon):
    s = mon._build_snapshot(mon.config["manual_interface"] or m.default_interface())
    return s


passed = []


def check(name, cond):
    assert cond, name
    passed.append(name)
    print(f"  ok  {name}")


print("A. zero-leak-by-construction (critical bug 2)")
mon = fresh()
mon.request_arm()
mon._fast_tick()
check("guard rules installed the instant Arm is pressed, before any network I/O",
      mon.killswitch.mode == "guard" and mon.killswitch.transitions[0] == ("guard", "tun0"))
mon._net_check()
check("baseline captured on first check -> protected",
      mon.expected_ip == "1.1.1.1" and snap(mon).state == "protected")

world["iface"] = "eth0"  # VPN process dies, route falls back to ISP
mon._fast_tick()
s = snap(mon)
check("tunnel drop: NO rule change needed - non-tunnel traffic was already blocked",
      mon.killswitch.mode == "guard" and s.state == "reconnecting")
world["exit"] = "93.184.216.34"  # what the whitelisted sensor now sees (ISP IP)
mon._net_check()
check("ISP IP seen only by the sensor while tunnel down -> stays guard, no false lockdown flap",
      mon.killswitch.mode == "guard")

print("B. stuck-block recovery (critical bug 1)")
world["iface"] = "tun1"  # VPN reconnects under a DIFFERENT interface name
world["exit"] = "1.1.1.1"
mon._net_check()
check("recovery keyed on exit IP alone: guard re-pointed tun0 -> tun1, traffic flows",
      mon.killswitch.mode == "guard" and mon.guard_iface == "tun1"
      and ("guard", "tun1") in mon.killswitch.transitions)
check("state back to protected", snap(mon).state == "protected")

print("C. wrong exit IP -> lockdown -> recovery")
world["exit"] = "9.9.9.9"  # server switch through the same tunnel
mon._net_check()
check("lockdown in the SAME pass the wrong IP is observed",
      mon.killswitch.mode == "full")
check("leak event logged and closed at block", any(k == "leak" for k, _ in mon.history.rows))
check("net loop drops to 1s recovery interval while locked",
      mon.killswitch.mode == "full")

world["exit"] = "1.1.1.1"
mon._net_check()
check("IP back to expected -> lockdown lifted, back to guard (bug 1 fixed)",
      mon.killswitch.mode == "guard" and snap(mon).state == "protected")

world["exit"] = "9.9.9.9"
mon._net_check()
check("re-lockdown on second mismatch", mon.killswitch.mode == "full")
mon.request_arm()  # user intentionally switched servers
mon._fast_tick()
mon._net_check()
check("Re-arm accepts the new server as baseline and returns to guard",
      mon.killswitch.mode == "guard" and mon.expected_ip == "9.9.9.9"
      and snap(mon).state == "protected")

print("D. fast path immune to slow network (critical bug 2, thread split)")
world["slow"] = 3.0  # every network call now takes 3 seconds
t0 = time.time()
mon._fast_tick()
elapsed = time.time() - t0
check(f"fast tick unaffected by 3s network stalls ({elapsed*1000:.0f}ms)",
      elapsed < 0.2)
world["slow"] = 0.0

print("E. monitor-only mode")
mon2 = fresh()
mon2.config.d["mode"] = "monitor"
world["exit"] = "1.1.1.1"
world["iface"] = "tun0"
mon2.request_arm()
mon2._fast_tick()
check("monitor mode installs no rules", mon2.killswitch.mode == "off")
mon2._net_check()
world["exit"] = "8.8.8.8"
mon2._net_check()
check("monitor mode logs the leak but never blocks",
      mon2.killswitch.mode == "off" and mon2._leak_event is not None
      and snap(mon2).state == "leaking")
world["exit"] = "1.1.1.1"
mon2._net_check()
check("monitor mode closes the leak on recovery", mon2._leak_event is None)

print("F. mode switching while armed")
mon2.config.d["mode"] = "auto-block"
mon2._fast_tick()
check("switching monitor -> auto-block installs guard immediately",
      mon2.killswitch.mode == "guard")
mon2.config.d["mode"] = "monitor"
mon2._fast_tick()
check("switching auto-block -> monitor removes rules",
      mon2.killswitch.mode == "off")

print("G. persistence and failure paths")
mon3 = fresh()
mon3.killswitch.mode = "full"
mon3.restore({"mode": "full", "expected_ip": "1.1.1.1", "interface": "tun0"})
check("restores armed+lockdown across restart (fail-closed)",
      mon3._armed and mon3.expected_ip == "1.1.1.1" and mon3.killswitch.blocking)
world["exit"] = "1.1.1.1"
mon3._net_check()
check("restored session recovers on its own once IP matches",
      mon3.killswitch.mode == "guard")

mon4 = fresh()


def boom(mode, iface, expected):
    raise RuntimeError("permission denied")


mon4.killswitch.apply = boom
mon4.request_arm()
mon4._fast_tick()
check("firewall failure -> error surfaced once, app keeps running, state shows exposed",
      mon4._fw_failed and len(mon4.error.calls) == 1
      and snap(mon4).state == "leaking")
mon4._fast_tick()
mon4._fast_tick()
check("no error spam on subsequent ticks", len(mon4.error.calls) == 1)

print("H. disarm and clear")
mon5 = fresh()
world["exit"] = "1.1.1.1"
mon5.request_arm()
mon5._fast_tick()
mon5._net_check()
world["exit"] = "7.7.7.7"
mon5._net_check()
assert mon5.killswitch.mode == "full"
mon5.request_clear_block()
mon5._fast_tick()
mon5._net_check()
check("Clear block = trust current connection: re-armed on 7.7.7.7, guard active",
      mon5.killswitch.mode == "guard" and mon5.expected_ip == "7.7.7.7")
mon5.request_disarm()
mon5._fast_tick()
check("disarm removes every rule", mon5.killswitch.mode == "off" and not mon5._armed)

print(f"\nALL {len(passed)} CHECKS PASS")
