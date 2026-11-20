# servo_demo/ui/plot_panel.py
"""
Real-time pyqtgraph plotting panel.
Displays Target vs Actual Angle, and a synchronized Position Error trace.
Supports pause, autoscale, and rolling history windows.
"""
from __future__ import annotations
import collections
import numpy as np
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox, QComboBox
)
from PySide6.QtCore import Qt
import pyqtgraph as pg

from constants import PRIMARY_COLOR, ACCENT_COLOR


class PlotPanel(QWidget):
    def __init__(self, history_seconds: int = 30, parent: QWidget | None = None):
        super().__init__(parent)
        self.history_s = history_seconds
        self.is_paused = False
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Controls Toolbar
        tb = QHBoxLayout()
        self.btn_pause = QPushButton("Pause Display")
        self.btn_pause.setCheckable(True)
        self.btn_pause.toggled.connect(self._on_pause_toggled)
        tb.addWidget(self.btn_pause)

        self.btn_clear = QPushButton("Clear Plot")
        self.btn_clear.clicked.connect(self.clear_data)
        tb.addWidget(self.btn_clear)

        tb.addWidget(QLabel("Time Window:"))
        self.combo_window = QComboBox()
        self.combo_window.addItems(["10s", "30s", "60s", "All"])
        self.combo_window.setCurrentText("30s")
        self.combo_window.currentIndexChanged.connect(self._on_window_changed)
        tb.addWidget(self.combo_window)

        tb.addStretch()
        layout.addLayout(tb)

        # Plot Widget Configuration
        pg.setConfigOptions(antialias=True)
        self.plot_widget = pg.GraphicsLayoutWidget()
        self.plot_widget.setBackground('w')
        layout.addWidget(self.plot_widget)

        # Upper plot: Target vs Actual
        self.p_angle = self.plot_widget.addPlot(row=0, col=0)
        self.p_angle.showGrid(x=True, y=True, alpha=0.3)
        self.p_angle.setLabel('left', 'Angle', units='deg')
        self.p_angle.setLabel('bottom', 'Time', units='s')
        self.p_angle.addLegend()

        self.curve_target = self.p_angle.plot(
            pen=pg.mkPen(color='#e74c3c', width=2, style=Qt.DashLine),
            name="Target Angle"
        )
        self.curve_actual = self.p_angle.plot(
            pen=pg.mkPen(color=PRIMARY_COLOR, width=2),
            name="Actual Angle"
        )

        # Lower plot: Position Error
        self.p_error = self.plot_widget.addPlot(row=1, col=0)
        self.p_error.showGrid(x=True, y=True, alpha=0.3)
        self.p_error.setLabel('left', 'Error', units='deg')
        self.p_error.setLabel('bottom', 'Time', units='s')
        self.p_error.setXLink(self.p_angle)

        self.curve_error = self.p_error.plot(
            pen=pg.mkPen(color='#e67e22', width=1.5),
            name="Position Error"
        )

        # Zero line for error
        self.zero_line = pg.InfiniteLine(pos=0, angle=0, pen=pg.mkPen(color='#7f8c8d', style=Qt.DotLine))
        self.p_error.addItem(self.zero_line)

        # In-memory buffer
        self.times = collections.deque(maxlen=3000)
        self.targets = collections.deque(maxlen=3000)
        self.actuals = collections.deque(maxlen=3000)
        self.errors = collections.deque(maxlen=3000)

    def _on_pause_toggled(self, checked: bool):
        self.is_paused = checked
        self.btn_pause.setText("Resume Display" if checked else "Pause Display")

    def _on_window_changed(self):
        txt = self.combo_window.currentText()
        if txt == "10s":
            self.history_s = 10
        elif txt == "30s":
            self.history_s = 30
        elif txt == "60s":
            self.history_s = 60
        else:
            self.history_s = 999999

    def add_point(self, t: float, target_deg: float, actual_deg: float, error_deg: float):
        self.times.append(t)
        self.targets.append(target_deg)
        self.actuals.append(actual_deg)
        self.errors.append(error_deg)

        if not self.is_paused and len(self.times) > 1:
            t_arr = np.array(self.times)
            tgt_arr = np.array(self.targets)
            act_arr = np.array(self.actuals)
            err_arr = np.array(self.errors)

            self.curve_target.setData(t_arr, tgt_arr)
            self.curve_actual.setData(t_arr, act_arr)
            self.curve_error.setData(t_arr, err_arr)

            # Auto-scroll X
            if self.history_s < 999999:
                latest = t_arr[-1]
                self.p_angle.setXRange(max(0, latest - self.history_s), latest, padding=0.02)

    def clear_data(self):
        self.times.clear()
        self.targets.clear()
        self.actuals.clear()
        self.errors.clear()
        self.curve_target.setData([], [])
        self.curve_actual.setData([], [])
        self.curve_error.setData([], [])
