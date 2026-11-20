# servo_demo/controller/state_machine.py
"""
Motion State Machine for Servo Actuator Control.
Supports both Simulation and Hardware modes.

States:
  DISCONNECTED       - No communication link
  CONNECTING         - Establishing connection
  READY              - Connected/Initialized, awaiting command
  VALIDATING_TARGET  - Checking limits and arguments
  COMMANDING         - Transmitting command to drive/sim
  MOVING             - Motion profile in progress
  SETTLING           - In tolerance window, waiting settling time
  COMPLETED          - Target reached within tolerance
  STOPPING           - Stop commanded, decelerating to standstill
  FAULT              - Error condition active (requires clear_fault)
"""
from __future__ import annotations
from enum import Enum, auto
import time
from PySide6.QtCore import QObject, Signal


class MotionState(Enum):
    DISCONNECTED = auto()
    CONNECTING = auto()
    READY = auto()
    VALIDATING_TARGET = auto()
    COMMANDING = auto()
    MOVING = auto()
    SETTLING = auto()
    COMPLETED = auto()
    STOPPING = auto()
    FAULT = auto()


class MotionStateMachine(QObject):
    state_changed = Signal(str, str)  # (old_state_name, new_state_name)
    fault_occurred = Signal(str)     # error message
    move_completed = Signal(dict)    # move statistics

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._state = MotionState.READY  # Default to READY for simulation startup
        self._is_hardware = False
        self._target_deg = 0.0
        self._settling_start: float | None = None
        self._move_start_time: float = 0.0
        self._timeout_s: float = 30.0
        self._settling_tolerance_deg: float = 0.5
        self._settling_time_s: float = 0.3
        self._fault_reason: str = ""

    @property
    def state(self) -> MotionState:
        return self._state

    @property
    def state_name(self) -> str:
        return self._state.name

    def set_hardware_mode(self, enabled: bool):
        self._is_hardware = enabled
        if enabled:
            self._transition_to(MotionState.DISCONNECTED, "Switched to hardware mode")
        else:
            self._transition_to(MotionState.READY, "Switched to simulation mode")

    def on_connected(self):
        if self._state in (MotionState.DISCONNECTED, MotionState.CONNECTING):
            self._transition_to(MotionState.READY, "Hardware connected")

    def on_disconnected(self):
        if self._is_hardware:
            self._transition_to(MotionState.DISCONNECTED, "Hardware link disconnected")

    def start_move(self, target_deg: float, timeout_s: float = 30.0,
                   tolerance_deg: float = 0.5, settling_time_s: float = 0.3) -> bool:
        if self._state not in (MotionState.READY, MotionState.COMPLETED):
            return False

        self._target_deg = target_deg
        self._timeout_s = timeout_s
        self._settling_tolerance_deg = tolerance_deg
        self._settling_time_s = settling_time_s
        self._settling_start = None

        self._transition_to(MotionState.VALIDATING_TARGET, "Validating move parameters")
        
        # Validation checks
        if not (-360_000.0 <= target_deg <= 360_000.0):
            self.trigger_fault("Target angle exceeds allowable limit")
            return False

        self._transition_to(MotionState.COMMANDING, "Submitting move command")
        self._move_start_time = time.monotonic()
        self._transition_to(MotionState.MOVING, "Actuator in motion")
        return True

    def update_feedback(self, actual_deg: float, current_time: float):
        if self._state == MotionState.MOVING:
            # Check timeout
            elapsed = current_time - self._move_start_time
            if elapsed > self._timeout_s:
                self.trigger_fault(f"Motion timeout reached ({self._timeout_s}s)")
                return

            # Check if within tolerance
            err = abs(self._target_deg - actual_deg)
            if err <= self._settling_tolerance_deg:
                self._settling_start = current_time
                self._transition_to(MotionState.SETTLING, "Entering settling window")

        elif self._state == MotionState.SETTLING:
            err = abs(self._target_deg - actual_deg)
            if err > self._settling_tolerance_deg:
                # Left settling window
                self._settling_start = None
                self._transition_to(MotionState.MOVING, "Position drifted outside tolerance")
            else:
                if self._settling_start is not None and (current_time - self._settling_start) >= self._settling_time_s:
                    duration = current_time - self._move_start_time
                    self._transition_to(MotionState.COMPLETED, "Move settled successfully")
                    self.move_completed.emit({
                        "duration_s": duration,
                        "target_deg": self._target_deg,
                        "actual_deg": actual_deg,
                        "final_error_deg": err
                    })

    def request_stop(self):
        if self._state in (MotionState.MOVING, MotionState.SETTLING, MotionState.COMMANDING):
            self._transition_to(MotionState.STOPPING, "Stop commanded")

    def on_stop_complete(self):
        if self._state == MotionState.STOPPING:
            self._transition_to(MotionState.READY, "Actuator stopped")

    def trigger_fault(self, reason: str):
        self._fault_reason = reason
        self._transition_to(MotionState.FAULT, reason)
        self.fault_occurred.emit(reason)

    def clear_fault(self):
        if self._state == MotionState.FAULT:
            self._fault_reason = ""
            dest = MotionState.DISCONNECTED if (self._is_hardware and not self.is_hardware_connected()) else MotionState.READY
            self._transition_to(dest, "Fault cleared by operator")

    def is_hardware_connected(self) -> bool:
        return self._state != MotionState.DISCONNECTED

    def _transition_to(self, new_state: MotionState, reason: str = ""):
        if self._state != new_state:
            old_name = self._state.name
            self._state = new_state
            self.state_changed.emit(old_name, new_state.name)
