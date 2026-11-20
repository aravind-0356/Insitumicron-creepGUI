# servo_demo/ui/target_panel.py
"""
Target-position panel: User inputs for Point-to-Point positioning.
Includes Revolutions, Angular Offset, Relative/Absolute selection,
Velocity, Acc/Dec limits, and execution controls.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QRadioButton, QButtonGroup, QGridLayout, QMessageBox
)
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtCore import Signal, Qt

from servo_demo.models.position_converter import PositionConverter
from servo_demo.models.motion_params import MotionParams
from constants import PRIMARY_COLOR, ACCENT_COLOR


class TargetPanel(QWidget):
    move_requested = Signal(MotionParams, int) # MotionParams, calculated_cmd_units
    stop_requested = Signal()
    clear_fault_requested = Signal()

    def __init__(self, converter: PositionConverter, parent: QWidget | None = None):
        super().__init__(parent)
        self.conv = converter
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        group = QGroupBox("Point-to-Point Target Position")
        grp_layout = QVBoxLayout(group)

        grid = QGridLayout()
        grid.setSpacing(8)

        # Revolutions input
        grid.addWidget(QLabel("Complete Revolutions (N):"), 0, 0)
        self.txt_revs = QLineEdit("0")
        self.txt_revs.setValidator(QIntValidator(-1000, 1000))
        self.txt_revs.textChanged.connect(self._recalculate_target)
        grid.addWidget(self.txt_revs, 0, 1)

        # Angular Offset
        grid.addWidget(QLabel("Angular Offset (θ °):"), 0, 2)
        self.txt_offset = QLineEdit("90.0")
        self.txt_offset.setValidator(QDoubleValidator(-36000.0, 36000.0, 3))
        self.txt_offset.textChanged.connect(self._recalculate_target)
        grid.addWidget(self.txt_offset, 0, 3)

        # Target Type (Rel/Abs)
        grid.addWidget(QLabel("Reference:"), 1, 0)
        ref_box = QHBoxLayout()
        self.grp_ref = QButtonGroup(self)
        self.radio_rel = QRadioButton("Relative (Incremental)")
        self.radio_abs = QRadioButton("Absolute")
        self.radio_rel.setChecked(True)
        self.grp_ref.addButton(self.radio_rel)
        self.grp_ref.addButton(self.radio_abs)
        ref_box.addWidget(self.radio_rel)
        ref_box.addWidget(self.radio_abs)
        grid.addLayout(ref_box, 1, 1, 1, 3)

        # Velocity & Acc
        grid.addWidget(QLabel("Max Velocity (RPM):"), 2, 0)
        self.txt_vel = QLineEdit("500")
        self.txt_vel.setValidator(QDoubleValidator(1.0, 3000.0, 1))
        grid.addWidget(self.txt_vel, 2, 1)

        grid.addWidget(QLabel("Acc / Dec (units):"), 2, 2)
        acc_box = QHBoxLayout()
        self.txt_acc = QLineEdit("200")
        self.txt_acc.setValidator(QIntValidator(1, 3000))
        self.txt_dec = QLineEdit("200")
        self.txt_dec.setValidator(QIntValidator(1, 3000))
        acc_box.addWidget(self.txt_acc)
        acc_box.addWidget(self.txt_dec)
        grid.addLayout(acc_box, 2, 3)

        # Timeout
        grid.addWidget(QLabel("Timeout (s):"), 3, 0)
        self.txt_timeout = QLineEdit("30.0")
        self.txt_timeout.setValidator(QDoubleValidator(1.0, 300.0, 1))
        grid.addWidget(self.txt_timeout, 3, 1)

        # Computed summary
        grid.addWidget(QLabel("Command Target:"), 3, 2)
        self.lbl_computed = QLabel("90.00° (2,500 units)")
        self.lbl_computed.setStyleSheet(f"font-weight: bold; color: {PRIMARY_COLOR};")
        grid.addWidget(self.lbl_computed, 3, 3)

        grp_layout.addLayout(grid)

        # Action Buttons
        btn_row = QHBoxLayout()
        self.btn_move = QPushButton("Execute Move")
        self.btn_move.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; font-weight: bold; padding: 10px;")
        self.btn_move.clicked.connect(self._on_execute_move)
        btn_row.addWidget(self.btn_move)

        self.btn_stop = QPushButton("Stop Motion")
        self.btn_stop.setStyleSheet("background-color: #e74c3c; color: white; font-weight: bold; padding: 10px;")
        self.btn_stop.clicked.connect(self.stop_requested.emit)
        btn_row.addWidget(self.btn_stop)

        self.btn_clear_fault = QPushButton("Clear Fault")
        self.btn_clear_fault.setStyleSheet("background-color: #f39c12; color: white; font-weight: bold; padding: 10px;")
        self.btn_clear_fault.clicked.connect(self.clear_fault_requested.emit)
        btn_row.addWidget(self.btn_clear_fault)

        grp_layout.addLayout(btn_row)
        layout.addWidget(group)

        self._recalculate_target()

    def _recalculate_target(self):
        try:
            n = int(self.txt_revs.text() or "0")
            theta = float(self.txt_offset.text() or "0.0")
            total_deg = n * 360.0 + theta
            cmd = self.conv.degrees_to_cmd(total_deg)
            self.lbl_computed.setText(f"{total_deg:.2f}° ({cmd:,} units)")
        except Exception:
            self.lbl_computed.setText("Invalid input")

    def _on_execute_move(self):
        try:
            n = int(self.txt_revs.text())
            theta = float(self.txt_offset.text())
            total_deg = n * 360.0 + theta
            cmd = self.conv.degrees_to_cmd(total_deg)
            is_rel = self.radio_rel.isChecked()
            vel = float(self.txt_vel.text())
            acc = int(self.txt_acc.text())
            dec = int(self.txt_dec.text())
            timeout = float(self.txt_timeout.text())

            params = MotionParams(
                target_deg=total_deg,
                relative=is_rel,
                max_velocity_rpm=vel,
                acceleration=acc,
                deceleration=dec,
                timeout_s=timeout,
                max_rpm_limit=3000.0
            )
            self.move_requested.emit(params, cmd)
        except Exception as e:
            QMessageBox.warning(self, "Invalid Parameters", f"Please check motion parameters:\n{e}")

    def set_motion_in_progress(self, moving: bool):
        self.btn_move.setEnabled(not moving)
        self.txt_revs.setEnabled(not moving)
        self.txt_offset.setEnabled(not moving)
        self.radio_rel.setEnabled(not moving)
        self.radio_abs.setEnabled(not moving)
