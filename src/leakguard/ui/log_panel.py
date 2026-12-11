import time

from PySide6.QtWidgets import QGroupBox, QPlainTextEdit, QVBoxLayout


class LogPanel(QGroupBox):
    def __init__(self):
        super().__init__("Activity log")
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(500)
        self.view.setFixedHeight(140)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 8)
        lay.addWidget(self.view)

    def append(self, message: str):
        stamp = time.strftime("%H:%M:%S")
        self.view.appendPlainText(f"[{stamp}] {message}")
        bar = self.view.verticalScrollBar()
        bar.setValue(bar.maximum())

    def seed(self, history):
        for kind, detail, started, _ in reversed(history.recent(20)):
            stamp = time.strftime("%H:%M:%S", time.localtime(started))
            self.view.appendPlainText(f"[{stamp}] {kind}: {detail}")
