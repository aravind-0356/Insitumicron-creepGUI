# servo_demo/models/motion_params.py
"""
Motion parameter dataclass with input validation.
All values in user-visible units (degrees, RPM).
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class MotionParams:
    """
    Validated motion parameters for a single move or tracking session.

    Raises ValueError on construction if any parameter is out of range.
    """
    target_deg: float = 0.0          # Total target angle in degrees (multi-turn)
    relative: bool = True            # True = incremental from current; False = absolute

    max_velocity_rpm: float = 500.0  # Peak velocity for this move
    acceleration: float = 200.0      # Acc register value (drive units)
    deceleration: float = 200.0      # Dec register value (drive units)

    timeout_s: float = 30.0
    settling_tolerance_deg: float = 0.5
    settling_time_s: float = 0.3

    max_rpm_limit: float = 3000.0   # Hardware ceiling — do not exceed

    def __post_init__(self):
        self._validate()

    def _validate(self):
        if not (-360_000.0 <= self.target_deg <= 360_000.0):
            raise ValueError(
                f"target_deg={self.target_deg} exceeds ±360000° (±1000 rev) range"
            )
        if not (0 < self.max_velocity_rpm <= self.max_rpm_limit):
            raise ValueError(
                f"max_velocity_rpm={self.max_velocity_rpm} must be in "
                f"(0, {self.max_rpm_limit}]"
            )
        if self.acceleration < 0 or self.deceleration < 0:
            raise ValueError("acceleration and deceleration must be ≥ 0")
        if self.timeout_s <= 0:
            raise ValueError(f"timeout_s={self.timeout_s} must be positive")
        if self.settling_tolerance_deg < 0:
            raise ValueError("settling_tolerance_deg must be ≥ 0")
        if self.settling_time_s < 0:
            raise ValueError("settling_time_s must be ≥ 0")

    @classmethod
    def from_config(cls, cfg: dict, **overrides) -> "MotionParams":
        """Build defaults from servo_config.json dict."""
        motion = cfg.get("motion", {})
        drive  = cfg.get("drive", {})
        kwargs = {
            "max_velocity_rpm": motion.get("default_velocity_rpm", 500.0),
            "acceleration":     motion.get("default_acc", 200.0),
            "deceleration":     motion.get("default_dec", 200.0),
            "timeout_s":        motion.get("motion_timeout_s", 30.0),
            "settling_tolerance_deg": motion.get("settling_tolerance_deg", 0.5),
            "settling_time_s":  motion.get("settling_time_s", 0.3),
            "max_rpm_limit":    drive.get("max_rpm", 3000.0),
        }
        kwargs.update(overrides)
        return cls(**kwargs)
