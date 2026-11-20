# servo_demo/ui/log_panel.py
"""
Event log display and session data export panel.
Exports timestamped telemetry records and performance metric summaries to CSV.
"""
from __future__ import annotations
import csv
import time
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QFileDialog, QMessageBox, QGroupBox
)
from PySide6.QtCore import Slot

from servo_demo.models.telemetry import TelemetrySample, CSV_HEADERS
from constants import PRIMARY_COLOR, ACCENT_COLOR


class LogPanel(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._samples: list[TelemetrySample] = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        group = QGroupBox("Event Log & Data Export")
        grp_layout = QVBoxLayout(group)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet(
            "background-color: #2c3e50; color: #ecf0f1; font-family: Consolas, monospace; font-size: 13px;"
        )
        grp_layout.addWidget(self.txt_log)

        btn_row = QHBoxLayout()
        self.btn_export = QPushButton("Export Telemetry to CSV")
        self.btn_export.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; font-weight: bold; padding: 6px;")
        self.btn_export.clicked.connect(self._on_export_csv)
        btn_row.addWidget(self.btn_export)

        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_clear_log.clicked.connect(self.clear_log)
        btn_row.addWidget(self.btn_clear_log)

        self.lbl_record_count = QLabel("Recorded Samples: 0")
        btn_row.addWidget(self.lbl_record_count)
        btn_row.addStretch()

        grp_layout.addLayout(btn_row)
        layout.addWidget(group)

    def log_event(self, level: str, message: str):
        ts = time.strftime("%H:%M:%S")
        color = "#ecf0f1"
        if level == "ERROR" or level == "FAULT":
            color = "#e74c3c"
        elif level == "WARN":
            color = "#f39c12"
        elif level == "SUCCESS":
            color = "#2ecc71"
        elif level == "TX":
            color = "#3498db"
        elif level == "RX":
            color = "#1abc9c"

        html = f"<span style='color:#7f8c8d'>[{ts}]</span> <b style='color:{color}'>[{level}]</b> {message}"
        self.txt_log.append(html)

    def add_telemetry_sample(self, sample: TelemetrySample):
        self._samples.append(sample)
        if len(self._samples) % 10 == 0:
            self.lbl_record_count.setText(f"Recorded Samples: {len(self._samples):,}")

    def clear_log(self):
        self.txt_log.clear()
        self._samples.clear()
        self.lbl_record_count.setText("Recorded Samples: 0")

    def _on_export_csv(self):
        if not self._samples:
            QMessageBox.information(self, "Export CSV", "No telemetry samples recorded in this session.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Export Session Telemetry", "servo_session.csv", "CSV Files (*.csv)")
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(CSV_HEADERS)
                for s in self._samples:
                    writer.writerow(s.to_csv_row())

            self.log_event("SUCCESS", f"Telemetry exported successfully: {path}")
            QMessageBox.information(self, "Export Complete", f"Exported {len(self._samples)} samples to:\n{path}")
        except Exception as e:
            self.log_event("ERROR", f"Export failed: {e}")
            QMessageBox.critical(self, "Export Failed", f"Could not write CSV:\n{e}")
