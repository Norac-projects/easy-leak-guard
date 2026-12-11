import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, backends
from ..monitor import Snapshot
from ..notify import desktop_notify
from .about import AboutTab
from .log_panel import LogPanel
from .settings import SettingsTab
from .theme import DARK, GRAY, GREEN, LIGHT, RED, STATE_COLORS, STATE_TEXT, YELLOW
from .timeline import TimelineTab
from .widgets import BigIndicator, StatusLight


def _tray_icon(color: str) -> QIcon:
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(color))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, 28, 28)
    p.end()
    return QIcon(pix)


class MainWindow(QMainWindow):
    def __init__(self, config, history, monitor, killswitch, controls=None):
        super().__init__()
        self.config = config
        self.history = history
        self.monitor = monitor
        self.killswitch = killswitch
        self.controls = controls or monitor.controls

        self.setWindowTitle(APP_NAME)
        self.resize(780, 760)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(_tray_icon(GRAY), self)
            self.tray.setToolTip(APP_NAME)
            self.tray.show()

        central = QWidget()
        root = QVBoxLayout(central)

        self.banner = QLabel()
        self.banner.setObjectName("banner")
        self.banner.setWordWrap(True)
        if not backends.is_elevated():
            self.banner.setText(
                "Running WITHOUT elevated permissions - leaks are detected but the "
                "kill-switch cannot block traffic. " + backends.elevation_hint()
            )
        else:
            self.banner.hide()
        root.addWidget(self.banner)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_status_tab(), "Status")
        self.tabs.addTab(TimelineTab(history), "Timeline")
        self.tabs.addTab(SettingsTab(config, self.apply_theme), "Settings")
        self.tabs.addTab(AboutTab(), "About")
        root.addWidget(self.tabs)

        self.setCentralWidget(central)
        self.apply_theme()

        self.log_panel.seed(history)
        monitor.snapshot.connect(self.on_snapshot)
        monitor.alert.connect(self.on_alert)
        monitor.error.connect(self.on_error)
        monitor.log.connect(self.log_panel.append)

    def _build_status_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)

        elev = "elevated" if backends.is_elevated() else "not elevated"
        self.sysline = QLabel(
            f"OS: {backends.current_os()}  ·  firewall: "
            f"{self.killswitch.backend.name}  ·  {elev}"
        )
        self.sysline.setObjectName("sysLine")
        self.sysline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.sysline)

        self.indicator = BigIndicator()
        self.status_text = QLabel("CHECKING...")
        self.status_text.setObjectName("statusText")
        self.status_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mode_text = QLabel()
        self.mode_text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ind_box = QVBoxLayout()
        ind_box.addWidget(self.indicator, alignment=Qt.AlignmentFlag.AlignCenter)
        ind_box.addWidget(self.status_text)
        ind_box.addWidget(self.mode_text)
        lay.addLayout(ind_box)

        self.light_exit = StatusLight("Exit IP")
        self.light_dns = StatusLight("DNS path")
        self.light_ipv6 = StatusLight("IPv6")
        self.light_tunnel = StatusLight("Tunnel")
        for w in (self.light_exit, self.light_dns, self.light_ipv6, self.light_tunnel):
            lay.addWidget(w)

        self.arm_btn = QPushButton("Arm - lock in current exit IP")
        self.arm_btn.setObjectName("armButton")
        self.arm_btn.clicked.connect(self._on_arm)
        self.disarm_btn = QPushButton("Disarm")
        self.disarm_btn.clicked.connect(self._confirm_disarm)
        self.clear_btn = QPushButton("Clear block")
        self.clear_btn.clicked.connect(self._on_clear)

        btns = QHBoxLayout()
        btns.addStretch(1)
        btns.addWidget(self.arm_btn)
        btns.addWidget(self.disarm_btn)
        btns.addWidget(self.clear_btn)
        btns.addStretch(1)
        lay.addLayout(btns)

        self.log_panel = LogPanel()
        lay.addWidget(self.log_panel)
        lay.addStretch(1)
        return tab

    def _on_arm(self):
        self.log_panel.append("Arm requested...")
        self.status_text.setText("ARMING...")
        self.controls.send("arm")

    def _on_clear(self):
        self.log_panel.append("Clear block requested...")
        self.controls.send("clear")

    def _confirm_disarm(self):
        ok = QMessageBox.question(
            self,
            "Disarm",
            "Disarm the guard? Leaks will no longer trigger the kill-switch, and any "
            "active block will be lifted.",
        )
        if ok == QMessageBox.StandardButton.Yes:
            self.log_panel.append("Disarm requested...")
            self.controls.send("disarm")

    def apply_theme(self):
        QApplication.instance().setStyleSheet(
            DARK if self.config["dark_mode"] else LIGHT
        )

    def on_snapshot(self, snap: Snapshot):
        color = STATE_COLORS.get(snap.state, GRAY)
        self.indicator.set_color(color)
        self.indicator.setText(
            {"blocked": "TRAFFIC\nBLOCKED", "leaking": "!"}.get(snap.state, "")
        )
        self.status_text.setText(STATE_TEXT.get(snap.state, snap.state.upper()))

        mode = "auto-block" if snap.mode == "auto-block" else "monitor-only"
        rules = {
            "off": "no firewall rules",
            "guard": "guard rules active (tunnel-only traffic)",
            "full": "FULL LOCKDOWN",
        }[snap.ks_mode]
        age = time.time() - snap.checked if snap.checked else None
        fresh = "verifying..." if age is None else f"verified {age:.0f}s ago"
        self.mode_text.setText(f"Kill-switch: {mode}  ·  {rules}  ·  {fresh}")

        self._update_exit(snap)
        self._update_dns(snap)
        self._update_ipv6(snap)
        self._update_tunnel(snap)

        self.arm_btn.setText(
            "Re-arm - lock in current exit IP" if snap.armed
            else "Arm - lock in current exit IP"
        )
        self.disarm_btn.setEnabled(snap.armed)
        self.clear_btn.setEnabled(snap.blocking or snap.state == "leaking")

        if self.tray:
            self.tray.setIcon(_tray_icon(color))
            self.tray.setToolTip(
                f"{APP_NAME} - {STATE_TEXT.get(snap.state, snap.state)}".replace(
                    "\n", " "
                )
            )

    def _update_exit(self, snap):
        if snap.exit_ip is None:
            self.light_exit.set(RED if snap.blocking else YELLOW, "checking...")
        elif snap.armed and snap.expected_ip and snap.exit_ip != snap.expected_ip:
            self.light_exit.set(RED, f"{snap.exit_ip}  (expected {snap.expected_ip})")
        else:
            suffix = f"  (expected {snap.expected_ip})" if snap.expected_ip else ""
            self.light_exit.set(GREEN, snap.exit_ip + suffix)

    def _update_dns(self, snap):
        if not snap.dns_on:
            self.light_dns.set(GRAY, snap.dns_detail or "detection off")
        elif snap.dns_ok:
            self.light_dns.set(GREEN, snap.dns_detail)
        else:
            self.light_dns.set(RED, snap.dns_detail)

    def _update_ipv6(self, snap):
        if not snap.ipv6_addrs:
            self.light_ipv6.set(GREEN, "no global IPv6 (nothing to leak)")
        elif snap.ipv6_egress:
            leak = snap.armed and snap.ipv6_egress != getattr(
                self.monitor, "expected_ipv6", None
            )
            self.light_ipv6.set(RED if leak else YELLOW, f"live egress {snap.ipv6_egress}")
        else:
            self.light_ipv6.set(
                YELLOW, f"{len(snap.ipv6_addrs)} global address(es)"
            )

    def _update_tunnel(self, snap):
        if snap.interface and (not snap.armed or snap.interface == snap.expected_interface):
            self.light_tunnel.set(GREEN, f"internet via {snap.interface}")
        elif snap.armed and snap.interface != snap.expected_interface:
            self.light_tunnel.set(
                YELLOW,
                f"down - now {snap.interface or 'none'} "
                f"(guarding {snap.expected_interface}, outside traffic blocked)",
            )
        else:
            self.light_tunnel.set(
                YELLOW, f"interface: {snap.interface or 'unknown'}"
            )

    def on_alert(self, title: str, message: str):
        desktop_notify(self.tray, title, message)

    def on_error(self, message: str):
        if self.tray:
            desktop_notify(self.tray, APP_NAME, message)
        self.statusBar().showMessage(message, 15000)
