GREEN = "#2ecc71"
RED = "#e74c3c"
YELLOW = "#f1c40f"
GRAY = "#7f8c8d"
BLUE = "#3498db"

STATE_COLORS = {
    "protected": GREEN,
    "monitoring": BLUE,
    "reconnecting": YELLOW,
    "leaking": RED,
    "blocked": RED,
    "checking": GRAY,
}

STATE_TEXT = {
    "protected": "PROTECTED",
    "monitoring": "MONITORING\n(not armed)",
    "reconnecting": "RECONNECTING",
    "leaking": "LEAKING",
    "blocked": "BLOCKED",
    "checking": "CHECKING...",
}

DARK = """
QWidget { background-color: #14181d; color: #e8eaed; font-size: 13px; }
QTabWidget::pane { border: 1px solid #262c33; }
QTabBar::tab { background: #1b2129; padding: 8px 18px; border: none; }
QTabBar::tab:selected { background: #262c33; border-bottom: 2px solid #3498db; }
QPushButton {
    background: #262c33; border: 1px solid #3a424c;
    padding: 7px 16px; border-radius: 4px;
}
QPushButton:hover { background: #313944; }
QPushButton:disabled { color: #5c6670; }
QPushButton#armButton { background: #1e6b43; border-color: #2ecc71; font-weight: bold; }
QPushButton#armButton:hover { background: #27824f; }
QComboBox, QSpinBox, QLineEdit {
    background: #1b2129; border: 1px solid #3a424c; padding: 5px; border-radius: 4px;
}
QTableWidget { background: #1b2129; gridline-color: #262c33; }
QHeaderView::section { background: #262c33; padding: 6px; border: none; }
QLabel#banner {
    background: #7a2f24; color: #ffe0da; padding: 10px;
    border-radius: 4px; font-weight: bold;
}
QLabel#statusText { font-size: 26px; font-weight: bold; }
QLabel#uptimeLabel { font-size: 15px; color: #a8b0b8; }
QLabel#sysLine { color: #8a939c; }
"""

LIGHT = """
QWidget { background-color: #f4f5f7; color: #1c2126; font-size: 13px; }
QTabWidget::pane { border: 1px solid #d7dade; }
QTabBar::tab { background: #e6e8eb; padding: 8px 18px; border: none; }
QTabBar::tab:selected { background: #ffffff; border-bottom: 2px solid #3498db; }
QPushButton {
    background: #ffffff; border: 1px solid #c6cbd1;
    padding: 7px 16px; border-radius: 4px;
}
QPushButton:hover { background: #eef0f2; }
QPushButton#armButton { background: #d9f4e5; border-color: #2ecc71; font-weight: bold; }
QComboBox, QSpinBox, QLineEdit {
    background: #ffffff; border: 1px solid #c6cbd1; padding: 5px; border-radius: 4px;
}
QTableWidget { background: #ffffff; gridline-color: #e2e5e8; }
QHeaderView::section { background: #e6e8eb; padding: 6px; border: none; }
QLabel#banner {
    background: #fdded9; color: #8c2f22; padding: 10px;
    border-radius: 4px; font-weight: bold;
}
QLabel#statusText { font-size: 26px; font-weight: bold; }
QLabel#uptimeLabel { font-size: 15px; color: #5c6670; }
QLabel#sysLine { color: #6b7480; }
"""
