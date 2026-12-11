import threading
import time
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal

from .checks.dnscheck import system_resolvers
from .controls import Controls
from .checks.ipv6check import ipv6_status
from .checks.public_ip import public_ipv4
from .checks.route import default_interface

FAST_TICK = 0.25


@dataclass
class Snapshot:
    state: str = "checking"  # protected | leaking | blocked | reconnecting | monitoring
    armed: bool = False
    blocking: bool = False
    ks_mode: str = "off"
    mode: str = "auto-block"
    exit_ip: str | None = None
    expected_ip: str | None = None
    interface: str | None = None
    expected_interface: str | None = None
    dns_on: bool = False
    dns_ok: bool = True
    dns_detail: str = ""
    ipv6_addrs: list = field(default_factory=list)
    ipv6_egress: str | None = None
    checked: float = 0.0
    problems: list = field(default_factory=list)


class Monitor(QObject):
    """Two independent loops.

    Fast loop (no network I/O, twice a second): tracks the internet-facing
    interface, handles arm/disarm requests, keeps the UI live. It can never
    be stalled by a slow HTTP call.

    Net loop (own thread): verifies the exit IP. On a wrong IP through the
    tunnel it escalates guard -> full in the same pass; when the expected IP
    is back it de-escalates. Protection itself never depends on this loop:
    while armed, guard rules already drop everything outside the tunnel.
    """

    snapshot = Signal(object)
    alert = Signal(str, str)
    error = Signal(str)
    log = Signal(str)

    def __init__(self, config, history, killswitch, controls=None):
        super().__init__()
        self.config = config
        self.history = history
        self.killswitch = killswitch
        self.controls = controls or Controls()

        self.expected_ip = None
        self.guard_iface = None

        self._armed = False
        self._running = True
        self._wake = self.controls.wake
        self._net_wake = threading.Event()

        self._net = {
            "exit": None, "checked": 0.0,
            "dns_on": False, "dns_ok": True, "dns_detail": "",
            "v6_addrs": [], "v6_egress": None,
        }
        self._leak_event = None
        self._tunnel_event = None
        self._tunnel_down_since = None
        self._fw_failed = False
        self._dns_notified = False
        self._last_match = False

    # ---------- external API ----------

    def request_arm(self):
        self.controls.send("arm")

    def request_disarm(self):
        self.controls.send("disarm")

    def request_clear_block(self):
        self.controls.send("clear")

    def restore(self, state: dict):
        self._armed = True
        self.expected_ip = state.get("expected_ip")
        self.guard_iface = state.get("interface")
        self.log.emit(
            "Resumed with protection rules still active from the previous run "
            f"(expected exit IP {self.expected_ip or 'unknown'})."
        )

    def stop(self):
        self._running = False
        self.controls.wake.set()
        self._net_wake.set()

    # ---------- loops ----------

    def run(self):
        threading.Thread(target=self._net_loop, daemon=True).start()
        while self._running:
            try:
                self._fast_tick()
            except Exception as e:
                self.error.emit(str(e))
            self._wake.wait(FAST_TICK)
            self._wake.clear()

    def _net_loop(self):
        while self._running:
            try:
                self._net_check()
            except Exception as e:
                self.error.emit(str(e))
            fast = (
                self.killswitch.mode == "full"
                or (self._armed and self.expected_ip is None)
                or (self._armed and not self._last_match)
            )
            interval = 1 if fast else max(1, int(self.config["poll_interval"]))
            self._net_wake.wait(interval)
            self._net_wake.clear()

    # ---------- fast path ----------

    def _fast_tick(self):
        self._handle_requests()
        self._reconcile_mode()
        cur = self.config["manual_interface"] or default_interface()
        self._track_tunnel(cur)
        self.snapshot.emit(self._build_snapshot(cur))

    def _push(self):
        """Send the UI a snapshot right now.

        Called from the network thread after anything that changes what the
        user should be seeing. Without it the UI only found out on the next
        fast tick, and before that on the next *network* poll - so the screen
        lagged seconds behind a firewall change that had already happened.
        """
        try:
            cur = self.config["manual_interface"] or default_interface()
            self.snapshot.emit(self._build_snapshot(cur))
        except Exception:
            pass

    def _handle_requests(self):
        for command in self.controls.take():
            self._run_command(command)

    def _run_command(self, command: str):
        if command == "disarm":
            self._armed = False
            self.expected_ip = None
            self.guard_iface = None
            self._close_leak()
            try:
                self.killswitch.clear()
            except Exception as e:
                self.error.emit(f"Couldn't remove firewall rules: {e}")
            self.history.log("disarmed", "protection rules removed")
            self.log.emit("Disarmed - all firewall rules removed.")

        elif command == "clear":
            if self._armed:
                self.log.emit("Clear block: accepting the current connection as the new baseline.")
                self._do_arm()
            else:
                try:
                    self.killswitch.clear()
                    self.log.emit("Leftover firewall rules cleared.")
                except Exception as e:
                    self.error.emit(f"Couldn't remove firewall rules: {e}")

        elif command == "arm":
            self._do_arm()

    def _do_arm(self):
        iface = self.config["manual_interface"] or default_interface()
        self.guard_iface = iface
        self.expected_ip = None
        self._armed = True
        self._fw_failed = False
        self._dns_notified = False
        self._last_match = False
        self._close_leak()

        if self.config["mode"] == "auto-block":
            try:
                self.killswitch.apply("guard", iface, None)
                self.log.emit(
                    f"Armed on {iface}. Everything outside this tunnel is now "
                    "blocked at the firewall. Verifying exit IP..."
                )
            except Exception as e:
                self._fw_failed = True
                self.error.emit(
                    f"Couldn't install protection rules: {e}. Running in "
                    "detection-only mode - check elevation."
                )
                self.log.emit(f"Firewall rules FAILED: {e}")
        else:
            if self.killswitch.mode != "off":
                try:
                    self.killswitch.clear()
                except Exception:
                    pass
            self.log.emit(f"Armed on {iface} in monitor-only mode - no blocking.")
        self.history.log("armed", f"interface {iface}")
        self._net_wake.set()

    def _reconcile_mode(self):
        want = self.config["mode"]
        ks = self.killswitch
        if want == "monitor" and ks.mode != "off":
            try:
                ks.clear()
                self.log.emit("Switched to monitor-only: protection rules removed.")
            except Exception as e:
                self.error.emit(f"Couldn't remove firewall rules: {e}")
        elif (
            want == "auto-block"
            and self._armed
            and ks.mode == "off"
            and not self._fw_failed
        ):
            try:
                ks.apply("guard", self.guard_iface, self.expected_ip)
                self.log.emit("Auto-block re-enabled: guard rules installed.")
            except Exception as e:
                self._fw_failed = True
                self.error.emit(f"Couldn't install protection rules: {e}")

    def _track_tunnel(self, cur: str | None):
        if not (self._armed and self.guard_iface):
            return
        if cur != self.guard_iface and self._tunnel_event is None:
            self._tunnel_event = self.history.open_event(
                "tunnel-drop", f"internet path left {self.guard_iface}"
            )
            self._tunnel_down_since = time.time()
            self.log.emit(
                f"Internet path changed: {self.guard_iface} -> {cur or 'none'}. "
                "Outside-tunnel traffic is already blocked by the guard rules."
            )
            self._net_wake.set()
        elif cur == self.guard_iface and self._tunnel_event is not None:
            gap = time.time() - self._tunnel_down_since
            self.history.close_event(self._tunnel_event)
            self.history.log("tunnel-restored", f"{cur} back after {gap:.1f}s")
            self.log.emit(f"Tunnel {cur} is back after {gap:.1f}s.")
            self._tunnel_event = None
            self._net_wake.set()

    # ---------- network verification ----------

    def _net_check(self):
        timeout = float(self.config["http_timeout"])
        exit_ip = public_ipv4(timeout)
        v6_addrs, v6_egress = ipv6_status(timeout)
        dns_on = bool(self.config["dns_leak_detection"])
        dns_ok, dns_detail = self._dns_state(dns_on)

        self._net.update(
            exit=exit_ip, checked=time.time(), dns_on=dns_on,
            dns_ok=dns_ok, dns_detail=dns_detail,
            v6_addrs=v6_addrs, v6_egress=v6_egress,
        )

        if not self._armed:
            self._push()
            return

        if dns_on and not dns_ok and not self._dns_notified:
            self._dns_notified = True
            self.history.log("dns", dns_detail)
            self.alert.emit("DNS configuration warning", dns_detail)
            self.log.emit(f"DNS warning: {dns_detail}")

        cur = self.config["manual_interface"] or default_interface()
        ks = self.killswitch

        if self.expected_ip is None:
            if exit_ip and (cur == self.guard_iface or ks.mode == "off"):
                self.expected_ip = exit_ip
                if ks.mode != "off":
                    ks.apply(ks.mode, self.guard_iface, exit_ip)
                self.history.log("armed", f"exit IP {exit_ip} on {self.guard_iface}")
                self.log.emit(f"Baseline exit IP confirmed: {exit_ip}.")
                self._last_match = True
            self._push()
            return

        if exit_ip is None:
            self._last_match = False
            self._push()
            return

        if exit_ip == self.expected_ip:
            self._last_match = True
            self._close_leak()
            if ks.mode == "full":
                self._deescalate(cur)
            elif ks.mode == "guard" and cur and cur != self.guard_iface:
                self._repoint_guard(cur)
            self._push()
            return

        # wrong exit IP
        self._last_match = False
        if self.config["mode"] == "monitor":
            if self._leak_event is None:
                self._leak_event = self.history.open_event(
                    "leak", f"exit IP changed to {exit_ip}"
                )
                self.log.emit(f"LEAK: exit IP changed to {exit_ip} (monitor-only, not blocking).")
                self.alert.emit(
                    "Privacy leak detected",
                    f"Expected {self.expected_ip}, now {exit_ip}. Monitor-only "
                    "mode is on - traffic is NOT blocked.",
                )
            self._push()
            return

        if ks.mode == "guard" and cur == self.guard_iface:
            self._escalate(exit_ip)
        elif ks.mode == "off" and not self._fw_failed:
            self._escalate(exit_ip)
        self._push()
        # guard + different iface: tunnel is down, the wrong IP is only what
        # our own whitelisted sensor sees - user traffic is already sealed.

    def _dns_state(self, dns_on: bool):
        resolvers = system_resolvers()
        manual = self.config["expected_dns_ip"]
        if not dns_on:
            return True, f"detection off · resolvers: {', '.join(resolvers) or 'n/a'}"
        if not manual:
            return True, (
                "no VPN DNS IP set - enter it in Settings, or set your system "
                "DNS to a dead address and leave detection off"
            )
        ok = manual in resolvers
        return ok, (
            f"using {', '.join(resolvers) or 'no resolver'} (expected {manual})"
        )

    def _escalate(self, seen_ip: str):
        if self._leak_event is None:
            self._leak_event = self.history.open_event(
                "leak", f"exit IP changed to {seen_ip}"
            )
            self.log.emit(f"Exit IP changed to {seen_ip} - locking down.")
            self._push()
        try:
            self.killswitch.apply("full", self.guard_iface, self.expected_ip)
        except Exception as e:
            if not self._fw_failed:
                self._fw_failed = True
                self.history.log("error", f"lockdown failed: {e}")
                self.error.emit(
                    f"Lockdown failed: {e}. Traffic is NOT fully blocked - "
                    "check elevation."
                )
            return
        self._close_leak()
        self._push()
        self.history.log("kill-switch", f"lockdown: exit IP {seen_ip}, expected {self.expected_ip}")
        self.log.emit("Kill-switch LOCKDOWN - all outbound traffic blocked.")
        self.alert.emit(
            "Kill-switch engaged - traffic blocked",
            f"Expected exit IP {self.expected_ip}, observed {seen_ip}. All "
            "outbound traffic is blocked until the expected IP returns.",
        )

    def _deescalate(self, cur: str | None):
        iface = cur or self.guard_iface
        try:
            self.killswitch.apply("guard", iface, self.expected_ip)
        except Exception as e:
            self.error.emit(f"Couldn't lift the lockdown: {e}")
            return
        self.guard_iface = iface
        self._push()
        self.history.log("kill-switch", f"lockdown lifted: exit IP back to {self.expected_ip}")
        self.log.emit(f"Exit IP back to {self.expected_ip} - traffic restored.")
        self.alert.emit(
            "Traffic restored", f"Exit IP is back to {self.expected_ip}."
        )

    def _repoint_guard(self, cur: str):
        try:
            self.killswitch.apply("guard", cur, self.expected_ip)
        except Exception as e:
            self.error.emit(f"Couldn't update guard rules: {e}")
            return
        old, self.guard_iface = self.guard_iface, cur
        self.history.log("tunnel-restored", f"guard moved {old} -> {cur}, same exit IP")
        self.log.emit(f"Tunnel came back as {cur} with the same exit IP - guard updated.")

    # ---------- snapshot ----------

    def _build_snapshot(self, cur: str | None) -> Snapshot:
        n = self._net
        snap = Snapshot(
            armed=self._armed,
            mode=self.config["mode"],
            ks_mode=self.killswitch.mode,
            blocking=self.killswitch.blocking,
            exit_ip=n["exit"],
            expected_ip=self.expected_ip,
            interface=cur,
            expected_interface=self.guard_iface,
            dns_on=n["dns_on"],
            dns_ok=n["dns_ok"],
            dns_detail=n["dns_detail"],
            ipv6_addrs=n["v6_addrs"],
            ipv6_egress=n["v6_egress"],
            checked=n["checked"],
        )

        if not self._armed:
            snap.state = "monitoring"
            return snap

        if self._leak_event is not None:
            snap.state = "leaking"
            snap.problems.append("exit IP does not match the armed baseline")
        elif snap.blocking:
            snap.state = "blocked"
        elif self._fw_failed and snap.mode == "auto-block":
            snap.state = "leaking"
            snap.problems.append("firewall rules could not be installed")
        elif cur != self.guard_iface:
            snap.state = "reconnecting"
            snap.problems.append("tunnel is down - outside traffic is blocked")
        elif self.expected_ip is None or not self._last_match:
            snap.state = "reconnecting"
        else:
            snap.state = "protected"
        return snap

    def _close_leak(self):
        if self._leak_event is not None:
            self.history.close_event(self._leak_event)
            self._leak_event = None
