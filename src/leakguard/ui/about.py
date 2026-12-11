from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .. import __version__

ABOUT_HTML = f"""
<h2>Easy Leak Guard <small>v{__version__}</small></h2>
<p>A continuous privacy leak monitor for VPN and Tor users. Most people set up
a VPN once, assume they're covered, and never find out about the five-second
gap after their laptop woke from sleep. This app watches your real exit IP,
your DNS path, IPv6 and the tunnel itself around the clock - and can slam the
door shut the instant something changes.</p>

<h3>About us</h3>
<p>Easy Leak Guard is part of <b>Norac Projects</b> - a collection of small,
sharp tools built because we needed them ourselves and figured you might too.
No accounts, no telemetry, no cloud. Everything this app knows stays in a
local file on your machine.</p>

<p>Found a bug or have an idea? Open an issue on the GitHub repo -
we actually read them.</p>

<p>Contact us:</p>
<p>Telegram : @NoracProjects</p>
<p>Email : Norac-Projects@Proton.me


<p>MIT licensed. Use it, fork it, ship it.</p>
"""


class AboutTab(QWidget):
    def __init__(self):
        super().__init__()
        label = QLabel(ABOUT_HTML)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setAlignment(Qt.AlignmentFlag.AlignTop)
        label.setOpenExternalLinks(True)
        lay = QVBoxLayout(self)
        lay.addWidget(label)
        lay.addStretch(1)
