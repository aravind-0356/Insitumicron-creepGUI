# servo_demo/models/telemetry.py
"""
Telemetry snapshot dataclass — one timestamped sample.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import time


@dataclass
class TelemetrySample:
    """
    A single timestamped telemetry snapshot.
    All position values are in degrees unless suffixed _cmd (command units) or _counts.
    'source' must be 'SIMULATION' or 'HARDWARE' — never omit this label.
    """
    timestamp: float = field(default_factory=time.monotonic)
    source: str = "SIMULATION"          # 'SIMULATION' | 'HARDWARE'
    target_deg: float = 0.0
    target_cmd: int = 0
    actual_deg: float = 0.0
    actual_counts: int = 0
    error_deg: float = 0.0
    velocity_rpm: float = 0.0           # commanded or estimated
    motion_state: str = "IDLE"
    drive_status_word: int = 0          # raw 0x6041 value; 0 if unavailable
    comm_errors: int = 0
    is_hardware: bool = False

    @classmethod
    def make(cls, source: str, target_deg: float, target_cmd: int,
             actual_deg: float, actual_counts: int, motion_state: str,
             velocity_rpm: float = 0.0, drive_status: int = 0,
             comm_errors: int = 0) -> "TelemetrySample":
        """Factory with automatic error calculation."""
        return cls(
            timestamp=time.monotonic(),
            source=source,
            target_deg=target_deg,
            target_cmd=target_cmd,
            actual_deg=actual_deg,
            actual_counts=actual_counts,
            error_deg=target_deg - actual_deg,
            velocity_rpm=velocity_rpm,
            motion_state=motion_state,
            drive_status_word=drive_status,
            comm_errors=comm_errors,
            is_hardware=(source == "HARDWARE"),
        )

    def to_csv_row(self) -> list:
        """Return a list of values matching CSV_HEADERS order."""
        return [
            f"{self.timestamp:.4f}",
            self.source,
            f"{self.target_deg:.4f}",
            self.target_cmd,
            f"{self.actual_deg:.4f}",
            self.actual_counts,
            f"{self.error_deg:.4f}",
            f"{self.velocity_rpm:.2f}",
            self.motion_state,
            f"0x{self.drive_status_word:04X}",
            self.comm_errors,
        ]


CSV_HEADERS = [
    "Timestamp_s",
    "Source",
    "Target_deg",
    "Target_cmd_units",
    "Actual_deg",
    "Actual_counts",
    "Error_deg",
    "Velocity_rpm",
    "Motion_State",
    "Drive_Status_Word",
    "Comm_Errors",
]
