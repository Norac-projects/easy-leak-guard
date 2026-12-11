from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..history import fmt_ts

KIND_LABELS = {
    "leak": "Leak",
    "kill-switch": "Kill-switch",
    "tunnel-drop": "Tunnel drop",
    "tunnel-restored": "Tunnel restored",
    "armed": "Armed",
    "disarmed": "Disarmed",
    "error": "Error",
}


class TimelineTab(QWidget):
    def __init__(self, history):
        super().__init__()
        self.history = history

        self.uptime = QLabel()
        self.uptime.setObjectName("uptimeLabel")

        export_btn = QPushButton("Export report (CSV)")
        export_btn.clicked.connect(self.export)
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh)

        top = QHBoxLayout()
        top.addWidget(self.uptime, 1)
        top.addWidget(refresh_btn)
        top.addWidget(export_btn)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Time", "Event", "Detail", "Duration"])
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.table)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(10000)
        self.refresh()

    def refresh(self):
        ratio = self.history.protected_ratio() * 100
        self.uptime.setText(f"Protected {ratio:.1f}% of the last 24 hours")

        rows = self.history.recent()
        self.table.setRowCount(len(rows))
        for i, (kind, detail, started, ended) in enumerate(rows):
            if ended and ended > started:
                dur = f"{ended - started:.1f}s"
            elif ended:
                dur = "-"
            else:
                dur = "ongoing"
            for col, text in enumerate(
                [fmt_ts(started), KIND_LABELS.get(kind, kind), detail, dur]
            ):
                self.table.setItem(i, col, QTableWidgetItem(text))
        self.table.resizeColumnToContents(0)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export leak report", "leak_report.csv", "CSV files (*.csv)"
        )
        if not path:
            return
        try:
            self.history.export_csv(path)
            QMessageBox.information(self, "Export", f"Report saved to {path}")
        except OSError as e:
            QMessageBox.warning(self, "Export failed", str(e))
