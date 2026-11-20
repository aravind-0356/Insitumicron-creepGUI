# servo_demo/ui/main_window.py
"""
Hardware-Only STM32 Master Servo Controller GUI.
No simulation mode:
- Graphs update strictly from incoming serial telemetry packets (E: and T:).
- Single-Shot mode stops capturing/scrolling once target position is reached.
- Dedicated Stop button halts motor and freezes graph immediately.
"""
from __future__ import annotations
import collections
import time
import numpy as np

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QComboBox, QGridLayout,
    QSplitter, QMessageBox
)
from PySide6.QtGui import QIntValidator, QDoubleValidator
from PySide6.QtCore import Slot, Qt
import pyqtgraph as pg

from constants import PRIMARY_COLOR, ACCENT_COLOR
from servo_demo.models.position_converter import PositionConverter
from servo_demo.communication.serial_worker import ServoSerialWorker


class ServoDemoWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("STM32 Master Servo Controller (Hardware Link)")
        self.resize(1200, 750)

        self.conv = PositionConverter(counts_per_rev=10000)
        self.serial = ServoSerialWorker(self)

        # Motion & Graph State
        self.is_p2p_active = False
        self.is_cont_active = False
        self.target_reached = False
        
        self.current_target_deg = 0.0
        self.current_actual_deg = 0.0
        self.p2p_target_deg = 0.0
        
        self.settling_start_time = None
        self.settling_tolerance_deg = 1.0  # 1.0 degree window (matching hardware ±25 counts)
        self.settling_hold_s = 0.2         # hold for 200ms to confirm reached
        
        self.graph_start_time = None

        self._init_ui()
        self._wire_signals()
        self._refresh_ports()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)

        splitter = QSplitter(Qt.Horizontal)

        # Left Column: Pure Hardware Controls
        left_box = QWidget()
        l_layout = QVBoxLayout(left_box)
        l_layout.setContentsMargins(0, 0, 0, 0)
        l_layout.setSpacing(12)

        # 1. Hardware Connection
        grp_conn = QGroupBox("Hardware Link (STM32 USB-Serial)")
        grp_conn_layout = QVBoxLayout(grp_conn)

        hw_row = QHBoxLayout()
        hw_row.addWidget(QLabel("COM Port:"))
        self.combo_port = QComboBox()
        self.combo_port.setMinimumWidth(110)
        hw_row.addWidget(self.combo_port)
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.clicked.connect(self._refresh_ports)
        hw_row.addWidget(self.btn_refresh)
        self.btn_connect = QPushButton("Connect")
        self.btn_connect.clicked.connect(self._toggle_connect)
        hw_row.addWidget(self.btn_connect)
        grp_conn_layout.addLayout(hw_row)

        self.lbl_status = QLabel("Link: Disconnected (No Telemetry)")
        self.lbl_status.setStyleSheet("color: #c0392b; font-weight: bold;")
        grp_conn_layout.addWidget(self.lbl_status)
        l_layout.addWidget(grp_conn)

        # 2. Mode 1: Single Shot
        grp_p2p = QGroupBox("Mode 1: Single-Shot Positioning")
        p2p_layout = QGridLayout(grp_p2p)
        p2p_layout.setSpacing(8)

        p2p_layout.addWidget(QLabel("Revolutions (N):"), 0, 0)
        self.txt_revs = QLineEdit("5")
        self.txt_revs.setValidator(QIntValidator(-1000, 1000))
        p2p_layout.addWidget(self.txt_revs, 0, 1)

        p2p_layout.addWidget(QLabel("Angle Offset (θ °):"), 1, 0)
        self.txt_angle = QLineEdit("90.0")
        self.txt_angle.setValidator(QDoubleValidator(-3600.0, 3600.0, 2))
        p2p_layout.addWidget(self.txt_angle, 1, 1)

        p2p_layout.addWidget(QLabel("Velocity (RPM):"), 2, 0)
        self.txt_p2p_vel = QLineEdit("500")
        self.txt_p2p_vel.setValidator(QDoubleValidator(1, 3000, 0))
        p2p_layout.addWidget(self.txt_p2p_vel, 2, 1)

        self.btn_exec_p2p = QPushButton("Execute Single-Shot")
        self.btn_exec_p2p.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; font-weight: bold; padding: 10px;")
        self.btn_exec_p2p.clicked.connect(self._on_exec_p2p)
        p2p_layout.addWidget(self.btn_exec_p2p, 3, 0, 1, 2)
        l_layout.addWidget(grp_p2p)

        # 3. Mode 2: Continuous Tracking
        grp_cont = QGroupBox("Mode 2: Continuous Velocity Tracking")
        cont_layout = QGridLayout(grp_cont)
        cont_layout.setSpacing(8)

        cont_layout.addWidget(QLabel("Velocity (RPM):"), 0, 0)
        self.txt_cont_vel = QLineEdit("300.0")
        self.txt_cont_vel.setValidator(QDoubleValidator(-3000.0, 3000.0, 1))
        cont_layout.addWidget(self.txt_cont_vel, 0, 1)

        self.btn_start_cont = QPushButton("Start Continuous Tracking")
        self.btn_start_cont.setStyleSheet(f"background-color: {ACCENT_COLOR}; color: white; font-weight: bold; padding: 10px;")
        self.btn_start_cont.clicked.connect(self._on_start_cont)
        cont_layout.addWidget(self.btn_start_cont, 1, 0, 1, 2)
        l_layout.addWidget(grp_cont)

        # 4. Control Parameter Tuning (Live PID)
        grp_pid = QGroupBox("Control Parameter Tuning (Live PID)")
        pid_layout = QGridLayout(grp_pid)
        pid_layout.setSpacing(6)

        pid_layout.addWidget(QLabel("Kp (Proportional):"), 0, 0)
        self.txt_kp = QLineEdit("2.50")
        self.txt_kp.setValidator(QDoubleValidator(0.0, 50.0, 2))
        pid_layout.addWidget(self.txt_kp, 0, 1)

        pid_layout.addWidget(QLabel("Ki (Integral):"), 1, 0)
        self.txt_ki = QLineEdit("0.25")
        self.txt_ki.setValidator(QDoubleValidator(0.0, 20.0, 2))
        pid_layout.addWidget(self.txt_ki, 1, 1)

        pid_layout.addWidget(QLabel("Kd (Derivative):"), 2, 0)
        self.txt_kd = QLineEdit("0.01")
        self.txt_kd.setValidator(QDoubleValidator(0.0, 10.0, 3))
        pid_layout.addWidget(self.txt_kd, 2, 1)

        self.btn_apply_pid = QPushButton("Apply PID Gains")
        self.btn_apply_pid.setStyleSheet("background-color: #34495e; color: white; font-weight: bold; padding: 7px;")
        self.btn_apply_pid.clicked.connect(self._on_apply_pid)
        pid_layout.addWidget(self.btn_apply_pid, 3, 0, 1, 2)

        self.lbl_pid_status = QLabel("Active: Kp=2.50, Ki=0.25, Kd=0.01")
        self.lbl_pid_status.setStyleSheet("font-size: 11px; color: #555;")
        pid_layout.addWidget(self.lbl_pid_status, 4, 0, 1, 2)
        l_layout.addWidget(grp_pid)

        # 5. Stop Motion & Freeze Graph
        self.btn_stop = QPushButton("STOP MOTOR & GRAPH")
        self.btn_stop.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold; padding: 12px; font-size: 16px;")
        self.btn_stop.clicked.connect(self._on_stop)
        l_layout.addWidget(self.btn_stop)

        # 6. Live Readouts
        grp_readout = QGroupBox("Live Hardware Readout")
        r_layout = QGridLayout(grp_readout)
        r_layout.addWidget(QLabel("Target Position:"), 0, 0)
        self.lbl_target = QLabel("0.00°")
        self.lbl_target.setStyleSheet("font-weight: bold; font-size: 16px;")
        r_layout.addWidget(self.lbl_target, 0, 1)

        r_layout.addWidget(QLabel("Actual Encoder:"), 1, 0)
        self.lbl_actual = QLabel("0.00°")
        self.lbl_actual.setStyleSheet(f"font-weight: bold; font-size: 16px; color: {PRIMARY_COLOR};")
        r_layout.addWidget(self.lbl_actual, 1, 1)

        r_layout.addWidget(QLabel("Tracking Error:"), 2, 0)
        self.lbl_error = QLabel("0.00°")
        self.lbl_error.setStyleSheet("font-weight: bold; font-size: 16px; color: #e67e22;")
        r_layout.addWidget(self.lbl_error, 2, 1)
        l_layout.addWidget(grp_readout)

        l_layout.addStretch()
        splitter.addWidget(left_box)

        # Right Column: Real-Time Hardware Plot
        right_box = QWidget()
        r_main_layout = QVBoxLayout(right_box)
        r_main_layout.setContentsMargins(0, 0, 0, 0)

        pg.setConfigOptions(antialias=True)
        self.plot_widget = pg.GraphicsLayoutWidget()
        self.plot_widget.setBackground('w')

        # Upper plot: Target vs Actual Encoder
        self.p_pos = self.plot_widget.addPlot(row=0, col=0)
        self.p_pos.setTitle("Motor Position Tracking (Target vs. Actual Encoder)", color="#2c3e50", size="12pt")
        self.p_pos.showGrid(x=True, y=True, alpha=0.3)
        self.p_pos.setLabel('left', 'Position', units='deg')
        self.p_pos.setLabel('bottom', 'Time', units='s')
        self.p_pos.addLegend()
        self.curve_tgt = self.p_pos.plot(pen=pg.mkPen(color='#e74c3c', width=2, style=Qt.DashLine), name="Target")
        self.curve_act = self.p_pos.plot(pen=pg.mkPen(color=PRIMARY_COLOR, width=2), name="Actual Encoder")

        # Lower plot: Position Error
        self.p_err = self.plot_widget.addPlot(row=1, col=0)
        self.p_err.setTitle("Real-Time Tracking Error (Target - Actual)", color="#2c3e50", size="11pt")
        self.p_err.showGrid(x=True, y=True, alpha=0.3)
        self.p_err.setLabel('left', 'Error', units='deg')
        self.p_err.setLabel('bottom', 'Time', units='s')
        self.p_err.setXLink(self.p_pos)
        self.curve_err = self.p_err.plot(pen=pg.mkPen(color='#e67e22', width=1.5), name="Tracking Error")
        self.p_err.addItem(pg.InfiniteLine(pos=0, angle=0, pen=pg.mkPen(color='#7f8c8d', style=Qt.DotLine)))

        r_main_layout.addWidget(self.plot_widget)
        splitter.addWidget(right_box)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter)

        # Telemetry Buffers (strictly populated by serial packets)
        self.times = collections.deque(maxlen=3000)
        self.tgts = collections.deque(maxlen=3000)
        self.acts = collections.deque(maxlen=3000)
        self.errs = collections.deque(maxlen=3000)

    def _wire_signals(self):
        self.serial.connection_changed.connect(self._on_serial_conn)
        self.serial.telemetry_received.connect(self._on_telemetry_packet)
        self.serial.p2p_completed.connect(self._on_p2p_completed)
        self.serial.pid_acknowledged.connect(self._on_pid_acknowledged)

    def _refresh_ports(self):
        ports = ServoSerialWorker.list_ports()
        self.combo_port.clear()
        self.combo_port.addItems(ports)

    def _toggle_connect(self):
        if self.btn_connect.text() == "Connect":
            port = self.combo_port.currentText()
            if port:
                self.serial.connect_port(port, 115200)
        else:
            self.serial.disconnect_port()

    @Slot(bool, str)
    def _on_serial_conn(self, connected: bool, msg: str):
        if connected:
            self.btn_connect.setText("Disconnect")
            self.lbl_status.setText(f"Link: {msg}")
            self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")
        else:
            self.btn_connect.setText("Connect")
            self.lbl_status.setText("Link: Disconnected")
            self.lbl_status.setStyleSheet("color: #c0392b; font-weight: bold;")
            self._on_stop()

    def _clear_graph_data(self):
        self.times.clear()
        self.tgts.clear()
        self.acts.clear()
        self.errs.clear()
        self.curve_tgt.setData([], [])
        self.curve_act.setData([], [])
        self.curve_err.setData([], [])
        self.graph_start_time = time.monotonic()

    def _on_exec_p2p(self):
        if not self.serial.is_connected():
            QMessageBox.warning(self, "No Hardware Link", "Please connect to STM32 first.")
            return

        revs = float(self.txt_revs.text() or "0")
        offset = float(self.txt_angle.text() or "0.0")
        vel = int(float(self.txt_p2p_vel.text() or "500"))

        delta_deg = revs * 360.0 + offset
        if abs(delta_deg) < 0.01:
            QMessageBox.information(self, "Zero Move", "Please enter non-zero revolutions or angle.")
            return

        # Single-shot move is RELATIVE to current actual position
        self.p2p_target_deg = self.current_actual_deg + delta_deg
        counts = self.conv.degrees_to_counts(self.p2p_target_deg)

        self._clear_graph_data()
        self.is_p2p_active = True
        self.is_cont_active = False
        self.target_reached = False
        self.settling_start_time = None

        self.serial.send_p2p(counts, vel)
        self.lbl_status.setText(f"Single-Shot Active: Target {self.p2p_target_deg:.1f}° ({delta_deg:+.1f}° relative)")
        self.lbl_status.setStyleSheet("color: #2980b9; font-weight: bold;")

    def _on_start_cont(self):
        if not self.serial.is_connected():
            QMessageBox.warning(self, "No Hardware Link", "Please connect to STM32 first.")
            return

        vel_rpm = float(self.txt_cont_vel.text() or "300.0")
        self._clear_graph_data()
        self.is_cont_active = True
        self.is_p2p_active = False
        self.target_reached = False

        self.serial.send_continuous(vel_rpm)
        self.lbl_status.setText(f"Continuous Tracking Active @ {vel_rpm:.1f} RPM")
        self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")

    def _on_stop(self):
        self.is_p2p_active = False
        self.is_cont_active = False
        self.target_reached = False
        self.settling_start_time = None
        self.serial.send_stop()
        self.lbl_status.setText("Motor Stopped - Graph Frozen")
        self.lbl_status.setStyleSheet("color: #c0392b; font-weight: bold;")

    def _on_apply_pid(self):
        if not self.serial.is_connected():
            QMessageBox.warning(self, "No Hardware Link", "Please connect to STM32 first.")
            return
        try:
            kp = float(self.txt_kp.text() or "2.5")
            ki = float(self.txt_ki.text() or "0.25")
            kd = float(self.txt_kd.text() or "0.01")
            self.serial.send_pid(kp, ki, kd)
            self.lbl_pid_status.setText(f"Applying: Kp={kp:.2f}, Ki={ki:.2f}, Kd={kd:.3f}...")
            self.lbl_pid_status.setStyleSheet("color: #e67e22; font-size: 11px;")
        except ValueError:
            QMessageBox.warning(self, "Invalid Gains", "Please enter valid numeric gains.")

    @Slot(str)
    def _on_pid_acknowledged(self, msg: str):
        self.lbl_pid_status.setText(msg.replace("OK: ", "").strip())
        self.lbl_pid_status.setStyleSheet("color: #27ae60; font-weight: bold; font-size: 11px;")

    @Slot()
    def _on_p2p_completed(self):
        if self.is_p2p_active:
            self.target_reached = True
            self.is_p2p_active = False
            self.lbl_status.setText(f"Target Reached ({self.p2p_target_deg:.1f}°) - Stopped with Holding Torque")
            self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")

    # EVENT-DRIVEN GRAPHING: Called STRICTLY when real telemetry packet arrives
    @Slot(int, int)
    def _on_telemetry_packet(self, act_counts: int, tgt_counts: int):
        now = time.monotonic()
        if self.graph_start_time is None:
            self.graph_start_time = now

        self.current_actual_deg = self.conv.counts_to_degrees(act_counts)
        self.current_target_deg = self.conv.counts_to_degrees(tgt_counts)
        err_deg = self.current_target_deg - self.current_actual_deg

        # Update Readouts
        self.lbl_actual.setText(f"{self.current_actual_deg:.2f}°")
        self.lbl_target.setText(f"{self.current_target_deg:.2f}°")
        self.lbl_error.setText(f"{err_deg:.2f}°")

        # In Single-Shot mode: Check if position reached
        if self.is_p2p_active and not self.target_reached:
            pos_err = abs(self.p2p_target_deg - self.current_actual_deg)
            if pos_err <= self.settling_tolerance_deg:
                if self.settling_start_time is None:
                    self.settling_start_time = now
                elif (now - self.settling_start_time) >= self.settling_hold_s:
                    # Position reached: Stop capturing graph and latch state
                    self.target_reached = True
                    self.is_p2p_active = False
                    self.lbl_status.setText(f"Target Reached ({self.p2p_target_deg:.1f}°) - Graph Completed")
                    self.lbl_status.setStyleSheet("color: #27ae60; font-weight: bold;")
            else:
                self.settling_start_time = None

        # Plot only while motion is actively being tracked
        if self.is_p2p_active or self.is_cont_active:
            t = now - self.graph_start_time
            self.times.append(t)
            self.tgts.append(self.current_target_deg)
            self.acts.append(self.current_actual_deg)
            self.errs.append(err_deg)

            t_arr = np.array(self.times)
            self.curve_tgt.setData(t_arr, np.array(self.tgts))
            self.curve_act.setData(t_arr, np.array(self.acts))
            self.curve_err.setData(t_arr, np.array(self.errs))

            if len(t_arr) > 1:
                latest = t_arr[-1]
                self.p_pos.setXRange(max(0, latest - 15), latest, padding=0.02)
