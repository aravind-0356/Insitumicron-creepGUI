# servo_demo/ui/tracking_panel.py
"""
Simulated Tracking Input Panel.
Selects tracking scenarios (Constant, Step, Ramp, Sine, Sequence, CSV Import),
sets simulation rates, and controls start/stop of continuous target tracking.
"""
from __future__ import annotations
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QComboBox, QFileDialog, QStackedWidget
)
from PySide6.QtGui import QDoubleValidator
from PySide6.QtCore import Signal

from servo_demo.simulation.target_generator import TargetConfig, Scenario
from constants import PRIMARY_COLOR, ACCENT_COLOR


class TrackingPanel(QWidget):
    start_tracking_requested = Signal(TargetConfig)
    stop_tracking_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        group = QGroupBox("Simulated Camera Tracking Scenarios")
        grp_layout = QVBoxLayout(group)

        # Scenario selection
        sel_row = QHBoxLayout()
        sel_row.addWidget(QLabel("Scenario:"))
        self.combo_scenario = QComboBox()
        self.combo_scenario.addItems([
            "Sinusoidal Motion",
            "Step Target",
            "Ramp (Constant Velocity)",
            "Constant Target",
            "CSV Target File"
        ])
        self.combo_scenario.currentIndexChanged.connect(self._on_scenario_changed)
        sel_row.addWidget(self.combo_scenario)
        grp_layout.addLayout(sel_row)

        # Stacked parameters
        self.stack = QStackedWidget()

        # 0: Sine
        w_sine = QWidget()
        l_sine = QHBoxLayout(w_sine)
        l_sine.setContentsMargins(0, 0, 0, 0)
        l_sine.addWidget(QLabel("Amplitude (°):"))
        self.txt_sine_amp = QLineEdit("45.0")
        self.txt_sine_amp.setValidator(QDoubleValidator(0.1, 3600.0, 2))
        l_sine.addWidget(self.txt_sine_amp)
        l_sine.addWidget(QLabel("Freq (Hz):"))
        self.txt_sine_freq = QLineEdit("0.1")
        self.txt_sine_freq.setValidator(QDoubleValidator(0.01, 10.0, 3))
        l_sine.addWidget(self.txt_sine_freq)
        self.stack.addWidget(w_sine)

        # 1: Step
        w_step = QWidget()
        l_step = QHBoxLayout(w_step)
        l_step.setContentsMargins(0, 0, 0, 0)
        l_step.addWidget(QLabel("From (°):"))
        self.txt_step_from = QLineEdit("0.0")
        l_step.addWidget(self.txt_step_from)
        l_step.addWidget(QLabel("To (°):"))
        self.txt_step_to = QLineEdit("90.0")
        l_step.addWidget(self.txt_step_to)
        l_step.addWidget(QLabel("Step Time (s):"))
        self.txt_step_time = QLineEdit("2.0")
        l_step.addWidget(self.txt_step_time)
        self.stack.addWidget(w_step)

        # 2: Ramp
        w_ramp = QWidget()
        l_ramp = QHBoxLayout(w_ramp)
        l_ramp.setContentsMargins(0, 0, 0, 0)
        l_ramp.addWidget(QLabel("Rate (°/s):"))
        self.txt_ramp_rate = QLineEdit("30.0")
        l_ramp.addWidget(self.txt_ramp_rate)
        l_ramp.addWidget(QLabel("Max (°):"))
        self.txt_ramp_max = QLineEdit("360.0")
        l_ramp.addWidget(self.txt_ramp_max)
        self.stack.addWidget(w_ramp)

        # 3: Constant
        w_const = QWidget()
        l_const = QHBoxLayout(w_const)
        l_const.setContentsMargins(0, 0, 0, 0)
        l_const.addWidget(QLabel("Angle (°):"))
        self.txt_const_angle = QLineEdit("45.0")
        l_const.addWidget(self.txt_const_angle)
        self.stack.addWidget(w_const)

        # 4: CSV
        w_csv = QWidget()
        l_csv = QHBoxLayout(w_csv)
        l_csv.setContentsMargins(0, 0, 0, 0)
        self.lbl_csv_path = QLabel("No CSV Selected")
        self.lbl_csv_path.setStyleSheet("color: #7f8c8d; font-style: italic;")
        l_csv.addWidget(self.lbl_csv_path)
        self.btn_browse_csv = QPushButton("Browse...")
        self.btn_browse_csv.clicked.connect(self._browse_csv)
        l_csv.addWidget(self.btn_browse_csv)
        self.csv_path = ""
        self.stack.addWidget(w_csv)

        grp_layout.addWidget(self.stack)

        # Control buttons
        btn_box = QHBoxLayout()
        self.btn_start = QPushButton("Start Tracking")
        self.btn_start.setStyleSheet(f"background-color: {ACCENT_COLOR}; color: white; font-weight: bold; padding: 8px;")
        self.btn_start.clicked.connect(self._on_start)
        btn_box.addWidget(self.btn_start)

        self.btn_stop = QPushButton("Stop Tracking")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._on_stop)
        btn_box.addWidget(self.btn_stop)

        grp_layout.addLayout(btn_box)
        layout.addWidget(group)

    def _on_scenario_changed(self, idx: int):
        self.stack.setCurrentIndex(idx)

    def _browse_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Tracking CSV", "", "CSV Files (*.csv)")
        if path:
            self.csv_path = path
            self.lbl_csv_path.setText(path)

    def _on_start(self):
        idx = self.combo_scenario.currentIndex()
        cfg = TargetConfig()
        if idx == 0:
            cfg.scenario = Scenario.SINE
            cfg.sine_amplitude_deg = float(self.txt_sine_amp.text() or "45.0")
            cfg.sine_frequency_hz = float(self.txt_sine_freq.text() or "0.1")
        elif idx == 1:
            cfg.scenario = Scenario.STEP
            cfg.step_from_deg = float(self.txt_step_from.text() or "0.0")
            cfg.step_to_deg = float(self.txt_step_to.text() or "90.0")
            cfg.step_time_s = float(self.txt_step_time.text() or "2.0")
        elif idx == 2:
            cfg.scenario = Scenario.RAMP
            cfg.ramp_rate_deg_s = float(self.txt_ramp_rate.text() or "30.0")
            cfg.ramp_max_deg = float(self.txt_ramp_max.text() or "360.0")
        elif idx == 3:
            cfg.scenario = Scenario.CONSTANT
            cfg.constant_deg = float(self.txt_const_angle.text() or "45.0")
        elif idx == 4:
            cfg.scenario = Scenario.CSV_IMPORT
            cfg.csv_path = self.csv_path

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.start_tracking_requested.emit(cfg)

    def _on_stop(self):
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.stop_tracking_requested.emit()

    def set_tracking_active(self, active: bool):
        self.btn_start.setEnabled(not active)
        self.btn_stop.setEnabled(active)
