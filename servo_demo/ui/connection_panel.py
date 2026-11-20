# servo_demo/ui/connection_panel.py
"""
Connection and Operating Mode Panel for the Servo Demo.
Allows switching between Simulation Mode and Hardware Mode,
port selection, connect/disconnect, and status visualization.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QGroupBox, QRadioButton, QButtonGroup, QFrame
)
from PySide6.QtCore import Signal, Slot, Qt

from constants import PRIMARY_COLOR, ACCENT_COLOR


class ConnectionPanel(QWidget):
    mode_changed = Signal(bool)          # True = Hardware, False = Simulation
    connect_requested = Signal(str, int) # port, baud
    disconnect_requested = Signal()
    refresh_ports_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        group = QGroupBox("Operating Mode & Hardware Connection")
        grp_layout = QVBoxLayout(group)
        grp_layout.setSpacing(10)

        # Mode Selection
        mode_box = QHBoxLayout()
        self.btn_group = QButtonGroup(self)
        self.radio_sim = QRadioButton("Simulation Mode (No Hardware)")
        self.radio_hw = QRadioButton("Hardware Mode (STM32 + Leadshine)")
        self.radio_sim.setChecked(True)
        self.btn_group.addButton(self.radio_sim)
        self.btn_group.addButton(self.radio_hw)
        self.radio_sim.toggled.connect(self._on_mode_toggled)

        mode_box.addWidget(self.radio_sim)
        mode_box.addWidget(self.radio_hw)
        mode_box.addStretch()
        grp_layout.addLayout(mode_box)

        # Hardware connection row
        hw_row = QHBoxLayout()
        hw_row.addWidget(QLabel("COM Port:"))
        self.combo_port = QComboBox()
        self.combo_port.setMinimumWidth(120)
        hw_row.addWidget(self.combo_port)

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setFixedWidth(90)
        self.btn_refresh.clicked.connect(self.refresh_ports_requested.emit)
        hw_row.addWidget(self.btn_refresh)

        hw_row.addWidget(QLabel("Baud:"))
        self.combo_baud = QComboBox()
        self.combo_baud.addItems(["115200", "57600", "9600"])
        self.combo_baud.setFixedWidth(100)
        hw_row.addWidget(self.combo_baud)

        self.btn_connect = QPushButton("Connect")
        self.btn_connect.setFixedWidth(110)
        self.btn_connect.clicked.connect(self._toggle_connection)
        hw_row.addWidget(self.btn_connect)

        grp_layout.addLayout(hw_row)

        # Status Line
        status_row = QHBoxLayout()
        self.lbl_mode_indicator = QLabel("MODE: SIMULATION")
        self.lbl_mode_indicator.setStyleSheet(
            f"font-weight: bold; color: {PRIMARY_COLOR}; background-color: #e8f4f8; padding: 4px 8px; border-radius: 4px;"
        )
        status_row.addWidget(self.lbl_mode_indicator)

        self.lbl_link_status = QLabel("Link: Ready (Simulated)")
        self.lbl_link_status.setStyleSheet("color: #27ae60; font-weight: bold;")
        status_row.addWidget(self.lbl_link_status)

        status_row.addStretch()
        grp_layout.addLayout(status_row)

        layout.addWidget(group)
        self._update_hw_controls_enabled(False)

    def _on_mode_toggled(self, sim_checked: bool):
        is_hw = not sim_checked
        self._update_hw_controls_enabled(is_hw)
        if is_hw:
            self.lbl_mode_indicator.setText("MODE: HARDWARE")
            self.lbl_mode_indicator.setStyleSheet(
                "font-weight: bold; color: #d35400; background-color: #fef5e7; padding: 4px 8px; border-radius: 4px;"
            )
            self.lbl_link_status.setText("Link: Disconnected")
            self.lbl_link_status.setStyleSheet("color: #7f8c8d; font-weight: bold;")
        else:
            self.lbl_mode_indicator.setText("MODE: SIMULATION")
            self.lbl_mode_indicator.setStyleSheet(
                f"font-weight: bold; color: {PRIMARY_COLOR}; background-color: #e8f4f8; padding: 4px 8px; border-radius: 4px;"
            )
            self.lbl_link_status.setText("Link: Ready (Simulated)")
            self.lbl_link_status.setStyleSheet("color: #27ae60; font-weight: bold;")

        self.mode_changed.emit(is_hw)

    def _update_hw_controls_enabled(self, enabled: bool):
        self.combo_port.setEnabled(enabled)
        self.combo_baud.setEnabled(enabled)
        self.btn_refresh.setEnabled(enabled)
        self.btn_connect.setEnabled(enabled)

    def _toggle_connection(self):
        if self.btn_connect.text() == "Connect":
            port = self.combo_port.currentText()
            baud = int(self.combo_baud.currentText())
            self.connect_requested.emit(port, baud)
        else:
            self.disconnect_requested.emit()

    def set_connection_status(self, connected: bool, message: str):
        if connected:
            self.btn_connect.setText("Disconnect")
            self.btn_connect.setStyleSheet("background-color: #c0392b; color: white;")
            self.lbl_link_status.setText(f"Link: {message}")
            self.lbl_link_status.setStyleSheet("color: #27ae60; font-weight: bold;")
        else:
            self.btn_connect.setText("Connect")
            self.btn_connect.setStyleSheet("")
            self.lbl_link_status.setText(f"Link: {message}")
            self.lbl_link_status.setStyleSheet("color: #c0392b; font-weight: bold;")

    def set_available_ports(self, ports: list[str]):
        curr = self.combo_port.currentText()
        self.combo_port.clear()
        self.combo_port.addItems(ports)
        if curr in ports:
            self.combo_port.setCurrentText(curr)
