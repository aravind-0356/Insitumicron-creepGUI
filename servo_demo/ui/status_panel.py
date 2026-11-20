# servo_demo/ui/status_panel.py
"""
Actual-position, state machine, and drive status display panel.
Explicitly labels whether telemetry is Simulated or from Physical Hardware.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGroupBox, QGridLayout, QFrame
)
from PySide6.QtCore import Qt

from constants import PRIMARY_COLOR, ACCENT_COLOR


class StatusPanel(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        group = QGroupBox("System & Actuator Status Readout")
        grp_layout = QVBoxLayout(group)

        grid = QGridLayout()
        grid.setSpacing(8)

        # Source Indicator
        grid.addWidget(QLabel("Telemetry Source:"), 0, 0)
        self.lbl_source = QLabel("SIMULATED")
        self.lbl_source.setStyleSheet(f"font-weight: bold; color: {PRIMARY_COLOR};")
        grid.addWidget(self.lbl_source, 0, 1)

        # Motion State
        grid.addWidget(QLabel("Motion State:"), 0, 2)
        self.lbl_state = QLabel("READY")
        self.lbl_state.setStyleSheet("font-weight: bold; color: #27ae60;")
        grid.addWidget(self.lbl_state, 0, 3)

        # Target Angle
        grid.addWidget(QLabel("Target Angle:"), 1, 0)
        self.lbl_target = QLabel("0.00°")
        self.lbl_target.setStyleSheet("font-size: 16px; font-weight: bold;")
        grid.addWidget(self.lbl_target, 1, 1)

        # Actual Angle
        grid.addWidget(QLabel("Actual Angle:"), 1, 2)
        self.lbl_actual = QLabel("0.00°")
        self.lbl_actual.setStyleSheet("font-size: 16px; font-weight: bold; color: #2980b9;")
        grid.addWidget(self.lbl_actual, 1, 3)

        # Position Error
        grid.addWidget(QLabel("Position Error:"), 2, 0)
        self.lbl_error = QLabel("0.00°")
        self.lbl_error.setStyleSheet("font-size: 16px; font-weight: bold; color: #e67e22;")
        grid.addWidget(self.lbl_error, 2, 1)

        # Encoder Counts
        grid.addWidget(QLabel("Encoder Counts:"), 2, 2)
        self.lbl_counts = QLabel("0")
        grid.addWidget(self.lbl_counts, 2, 3)

        # Velocity Readout
        grid.addWidget(QLabel("Velocity (est.):"), 3, 0)
        self.lbl_velocity = QLabel("0.0 RPM")
        grid.addWidget(self.lbl_velocity, 3, 1)

        # Drive Status Word
        grid.addWidget(QLabel("Drive Status:"), 3, 2)
        self.lbl_drive_status = QLabel("0x0000 (Sim OK)")
        grid.addWidget(self.lbl_drive_status, 3, 3)

        grp_layout.addLayout(grid)

        # Error / Alarm Banner
        self.lbl_alarm = QLabel("Active Alarms: None")
        self.lbl_alarm.setStyleSheet("color: #27ae60; font-weight: bold; margin-top: 4px;")
        grp_layout.addWidget(self.lbl_alarm)

        layout.addWidget(group)

    def update_telemetry(self, source: str, target_deg: float, actual_deg: float,
                         error_deg: float, counts: int, state_str: str,
                         velocity_rpm: float = 0.0, drive_status: int = 0):
        self.lbl_source.setText(source)
        if source == "HARDWARE":
            self.lbl_source.setStyleSheet("font-weight: bold; color: #d35400;")
        else:
            self.lbl_source.setStyleSheet(f"font-weight: bold; color: {PRIMARY_COLOR};")

        self.lbl_state.setText(state_str)
        if state_str == "FAULT":
            self.lbl_state.setStyleSheet("font-weight: bold; color: #c0392b;")
        elif state_str in ("MOVING", "COMMANDING"):
            self.lbl_state.setStyleSheet("font-weight: bold; color: #2980b9;")
        else:
            self.lbl_state.setStyleSheet("font-weight: bold; color: #27ae60;")

        self.lbl_target.setText(f"{target_deg:.2f}°")
        self.lbl_actual.setText(f"{actual_deg:.2f}°")
        self.lbl_error.setText(f"{error_deg:.2f}°")
        self.lbl_counts.setText(f"{counts:,}")
        self.lbl_velocity.setText(f"{velocity_rpm:.1f} RPM")
        self.lbl_drive_status.setText(f"0x{drive_status:04X}")

    def set_alarm_message(self, msg: str):
        if msg:
            self.lbl_alarm.setText(f"Active Alarm: {msg}")
            self.lbl_alarm.setStyleSheet("color: #c0392b; font-weight: bold; margin-top: 4px;")
        else:
            self.lbl_alarm.setText("Active Alarms: None")
            self.lbl_alarm.setStyleSheet("color: #27ae60; font-weight: bold; margin-top: 4px;")
