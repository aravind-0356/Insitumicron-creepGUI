# servo_demo/communication/serial_worker.py
"""
Hardware Serial Link for STM32 Master Servo Controller.
Strictly communicates with real hardware over serial.
"""
from __future__ import annotations
import threading
from PySide6.QtCore import QObject, Signal
import serial
import serial.tools.list_ports


class ServoSerialWorker(QObject):
    connection_changed = Signal(bool, str)
    telemetry_received = Signal(int, int)  # actual_counts, target_counts
    p2p_completed = Signal()
    pid_acknowledged = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.ser: serial.Serial | None = None
        self._running = False
        self._connected = False
        self._lock = threading.Lock()
        self._latest_act = 0
        self._latest_tgt = 0

    def is_connected(self) -> bool:
        return self._connected

    @staticmethod
    def list_ports() -> list[str]:
        return [p.device for p in serial.tools.list_ports.comports()]

    def connect_port(self, port: str, baud: int = 115200) -> bool:
        self.disconnect_port()
        try:
            self.ser = serial.Serial(port, baud, timeout=0.1)
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            self._running = True
            self._connected = True
            threading.Thread(target=self._rx_loop, daemon=True).start()
            self.connection_changed.emit(True, f"Connected to {port}")
            print(f"[SERIAL] Connected to {port} @ {baud}")
            return True
        except Exception as e:
            self._connected = False
            self.connection_changed.emit(False, str(e))
            print(f"[SERIAL ERROR] Failed to connect {port}: {e}")
            return False

    def disconnect_port(self):
        self._running = False
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        self._connected = False
        self.connection_changed.emit(False, "Disconnected")

    def send_cmd(self, cmd: str):
        if not self._connected or not self.ser or not self.ser.is_open:
            print(f"[SERIAL] Cannot send '{cmd}': Not connected!")
            return
        with self._lock:
            try:
                packet = (cmd.strip() + "\r\n").encode("utf-8")
                self.ser.write(packet)
                self.ser.flush()
                print(f"[SERIAL TX] -> {cmd.strip()}")
            except Exception as e:
                print(f"[SERIAL TX ERROR] {e}")

    def send_p2p(self, target_counts: int, max_rpm: int):
        self.send_cmd(f"SET_P2P:{int(target_counts)}:{int(max_rpm)}")

    def send_continuous(self, vel_rpm: float):
        self.send_cmd(f"SET_CONT:{int(vel_rpm)}")

    def send_pid(self, kp: float, ki: float, kd: float):
        self.send_cmd(f"SET_PID:{kp:.2f}:{ki:.2f}:{kd:.3f}")

    def send_stop(self):
        self.send_cmd("STOP")

    def _rx_loop(self):
        while self._running and self.ser and self.ser.is_open:
            try:
                line_bytes = self.ser.readline()
                if line_bytes:
                    line = line_bytes.decode(errors="replace").strip()
                    if line.startswith("E:"):
                        try:
                            self._latest_act = int(line[2:])
                            self.telemetry_received.emit(self._latest_act, self._latest_tgt)
                        except ValueError:
                            pass
                    elif line.startswith("T:"):
                        try:
                            self._latest_tgt = int(line[2:])
                        except ValueError:
                            pass
                    elif line.startswith("OK:") or line.startswith("ERR:"):
                        print(f"[SERIAL ACK] <- {line}")
                        if "P2P COMPLETE" in line:
                            self.p2p_completed.emit()
                        elif "PID UPDATED" in line:
                            self.pid_acknowledged.emit(line)
            except Exception as e:
                print(f"[SERIAL RX ERROR] {e}")
                break
        self._connected = False
