from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from .theme import GRAY


class BigIndicator(QLabel):
    def __init__(self):
        super().__init__()
        self.setFixedSize(170, 170)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_color(GRAY)

    def set_color(self, color: str):
        self.setStyleSheet(
            f"background-color: {color}; border-radius: 85px;"
            "color: rgba(0,0,0,150); font-size: 15px; font-weight: bold;"
        )


class StatusLight(QWidget):
    def __init__(self, title: str):
        super().__init__()
        self.dot = QLabel()
        self.dot.setFixedSize(12, 12)
        self.title = QLabel(title)
        self.title.setFixedWidth(110)
        self.value = QLabel("...")
        self.value.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.addWidget(self.dot)
        lay.addWidget(self.title)
        lay.addWidget(self.value, 1)
        self.set(GRAY, "...")

    def set(self, color: str, text: str):
        self.dot.setStyleSheet(f"background-color: {color}; border-radius: 6px;")
        self.value.setText(text)
