from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import autostart

DNS_HINT = (
    "DNS leak detection is unreliable on its own - many VPNs use rotating or "
    "anycast resolver IPs, which look like leaks even when nothing is wrong.\n"
    "Best practice: set your system DNS to a dead address (e.g. 0.0.0.1) so all "
    "resolution is forced through the tunnel, then leave this off. If you do want "
    "the check, enter your VPN's DNS IP below and it will verify your system is "
    "actually using it."
)


class SettingsTab(QWidget):
    def __init__(self, config, on_theme_change):
        super().__init__()
        self.config = config
        self.on_theme_change = on_theme_change

        root = QVBoxLayout(self)
        root.addWidget(self._monitoring_group())
        root.addWidget(self._network_group())
        root.addWidget(self._dns_group())
        root.addWidget(self._whitelist_group())
        root.addWidget(self._system_group())

        save = QPushButton("Save settings")
        save.clicked.connect(self._save)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(save)
        root.addLayout(row)
        root.addStretch(1)

    def _monitoring_group(self):
        box = QGroupBox("Monitoring")
        lay = QVBoxLayout(box)

        self.interval = QSpinBox()
        self.interval.setRange(1, 300)
        self.interval.setSuffix(" s")
        self.interval.setValue(int(self.config["poll_interval"]))
        lay.addLayout(_row("Exit-IP poll interval", self.interval))

        self.mode = QComboBox()
        self.mode.addItems(["auto-block", "monitor"])
        self.mode.setCurrentText(self.config["mode"])
        lay.addLayout(_row("Kill-switch mode", self.mode))

        self.dark = QCheckBox("Dark mode")
        self.dark.setChecked(bool(self.config["dark_mode"]))
        self.dark.toggled.connect(self._live_theme)
        lay.addWidget(self.dark)
        return box

    def _network_group(self):
        box = QGroupBox("Tunnel interface")
        lay = QVBoxLayout(box)
        self.interface = QLineEdit(self.config["manual_interface"])
        self.interface.setPlaceholderText("auto-detect (leave blank)")
        lay.addLayout(_row("Interface name", self.interface))
        lay.addWidget(
            _note(
                "Leave blank and the app watches whichever interface carries your "
                "internet traffic - normally the VPN tunnel, whatever it's named. "
                "Set a name here only to pin it manually."
            )
        )
        return box

    def _dns_group(self):
        box = QGroupBox("DNS leak detection")
        lay = QVBoxLayout(box)
        self.dns_on = QCheckBox("Enable DNS leak detection")
        self.dns_on.setChecked(bool(self.config["dns_leak_detection"]))
        lay.addWidget(self.dns_on)
        self.dns_ip = QLineEdit(self.config["expected_dns_ip"])
        self.dns_ip.setPlaceholderText("your VPN's DNS IP, e.g. 10.8.0.1")
        lay.addLayout(_row("VPN DNS IP", self.dns_ip))
        lay.addWidget(_note(DNS_HINT))
        return box

    def _whitelist_group(self):
        box = QGroupBox("Allowed IPs while blocked")
        lay = QVBoxLayout(box)
        self.allowed = QPlainTextEdit()
        self.allowed.setPlaceholderText("One IP per line, e.g.\n203.0.113.5\n198.51.100.9")
        self.allowed.setPlainText("\n".join(self.config["extra_allowed_ips"] or []))
        self.allowed.setFixedHeight(90)
        lay.addWidget(self.allowed)
        self.allow_lan = QCheckBox("Allow local network (printers, NAS) while guarding")
        self.allow_lan.setChecked(bool(self.config["allow_lan"]))
        lay.addWidget(self.allow_lan)
        lay.addWidget(
            _note(
                "Add your VPN server address(es) here so the client can reconnect "
                "while everything else is blocked. Cloudflare's 1.1.1.1 is always "
                "allowed so recovery checks keep working. While armed, everything "
                "outside the tunnel and this list is blocked at all times - a "
                "tunnel drop leaks nothing, not even for a second."
            )
        )
        return box

    def _system_group(self):
        box = QGroupBox("System")
        lay = QVBoxLayout(box)
        self.autostart = QCheckBox("Start automatically when I log in")
        self.autostart.setChecked(autostart.is_enabled())
        lay.addWidget(self.autostart)
        lay.addWidget(
            _note(
                "On Linux, autostart runs in your user session - the kill-switch "
                "still needs elevation, so launch with sudo or a service for full "
                "protection at boot."
            )
        )
        return box

    def _live_theme(self, checked):
        self.config["dark_mode"] = bool(checked)
        self.on_theme_change()

    def _save(self):
        self.config["poll_interval"] = self.interval.value()
        self.config["mode"] = self.mode.currentText()
        self.config["dark_mode"] = self.dark.isChecked()
        self.config["manual_interface"] = self.interface.text().strip()
        self.config["dns_leak_detection"] = self.dns_on.isChecked()
        self.config["expected_dns_ip"] = self.dns_ip.text().strip()
        ips = [
            line.strip()
            for line in self.allowed.toPlainText().splitlines()
            if line.strip()
        ]
        self.config["extra_allowed_ips"] = ips
        self.config["allow_lan"] = self.allow_lan.isChecked()

        want_autostart = self.autostart.isChecked()
        if want_autostart != autostart.is_enabled():
            if not autostart.set_autostart(want_autostart):
                QMessageBox.warning(
                    self, "Autostart", "Couldn't update the autostart setting."
                )
                self.autostart.setChecked(autostart.is_enabled())
        self.config["autostart"] = self.autostart.isChecked()

        QMessageBox.information(self, "Settings", "Settings saved.")


def _row(label, widget):
    row = QHBoxLayout()
    lab = QLabel(label)
    lab.setFixedWidth(180)
    row.addWidget(lab)
    row.addWidget(widget, 1)
    return row


def _note(text):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setObjectName("sysLine")
    lab.setTextFormat(Qt.TextFormat.PlainText)
    return lab
