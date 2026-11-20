# servo_demo/simulation/target_generator.py
"""
Target trajectory generator for servo demo tracking scenarios.

All outputs are in degrees (multi-turn capable).
Time input is in seconds (monotonic).

Scenarios:
  CONSTANT     - Fixed target angle
  STEP         - Step at t=step_time_s from from_deg to to_deg
  RAMP         - Constant angular velocity
  SINE         - Sinusoidal oscillation
  SEQUENCE     - User-defined list of (time, angle) waypoints
  CSV_IMPORT   - Loaded from CSV file with columns [time_s, angle_deg]
"""
from __future__ import annotations
import csv
import math
import os
from dataclasses import dataclass, field
from enum import Enum, auto


class Scenario(Enum):
    CONSTANT = auto()
    STEP = auto()
    RAMP = auto()
    SINE = auto()
    SEQUENCE = auto()
    CSV_IMPORT = auto()


@dataclass
class TargetConfig:
    scenario: Scenario = Scenario.CONSTANT

    # CONSTANT
    constant_deg: float = 0.0

    # STEP
    step_from_deg: float = 0.0
    step_to_deg: float = 90.0
    step_time_s: float = 2.0

    # RAMP
    ramp_start_deg: float = 0.0
    ramp_rate_deg_s: float = 30.0   # degrees per second
    ramp_max_deg: float | None = None  # None = unlimited

    # SINE
    sine_amplitude_deg: float = 45.0
    sine_frequency_hz: float = 0.1
    sine_offset_deg: float = 0.0
    sine_phase_deg: float = 0.0

    # SEQUENCE (list of [time_s, angle_deg] pairs)
    sequence: list[tuple[float, float]] = field(default_factory=list)

    # CSV_IMPORT
    csv_path: str = ""


class TargetGenerator:
    """
    Generates target angles for servo tracking scenarios.

    Usage:
        gen = TargetGenerator(TargetConfig(scenario=Scenario.SINE, sine_amplitude_deg=45))
        gen.start(t0=0.0)
        angle = gen.get_target(t=1.5)   # -> float degrees
    """

    def __init__(self, config: TargetConfig | None = None):
        self.cfg = config or TargetConfig()
        self._t0: float = 0.0
        self._csv_data: list[tuple[float, float]] = []
        self._started = False

        if self.cfg.scenario == Scenario.CSV_IMPORT:
            self._load_csv()

    def start(self, t0: float = 0.0) -> None:
        """Reset the generator time reference."""
        self._t0 = t0
        self._started = True

    def get_target(self, t: float) -> float:
        """
        Get the target angle at absolute time t (seconds).

        Args:
            t: Monotonic time in seconds.

        Returns:
            Target angle in degrees.
        """
        elapsed = t - self._t0
        scenario = self.cfg.scenario

        if scenario == Scenario.CONSTANT:
            return self._constant()
        elif scenario == Scenario.STEP:
            return self._step(elapsed)
        elif scenario == Scenario.RAMP:
            return self._ramp(elapsed)
        elif scenario == Scenario.SINE:
            return self._sine(elapsed)
        elif scenario == Scenario.SEQUENCE:
            return self._sequence(elapsed)
        elif scenario == Scenario.CSV_IMPORT:
            return self._csv_lookup(elapsed)
        return 0.0

    # ------------------------------------------------------------------
    # Scenario implementations
    # ------------------------------------------------------------------
    def _constant(self) -> float:
        return self.cfg.constant_deg

    def _step(self, elapsed: float) -> float:
        if elapsed < self.cfg.step_time_s:
            return self.cfg.step_from_deg
        return self.cfg.step_to_deg

    def _ramp(self, elapsed: float) -> float:
        angle = self.cfg.ramp_start_deg + self.cfg.ramp_rate_deg_s * elapsed
        if self.cfg.ramp_max_deg is not None:
            angle = min(angle, self.cfg.ramp_max_deg) if self.cfg.ramp_rate_deg_s >= 0 \
                    else max(angle, self.cfg.ramp_max_deg)
        return angle

    def _sine(self, elapsed: float) -> float:
        phase_rad = math.radians(self.cfg.sine_phase_deg)
        return (self.cfg.sine_offset_deg
                + self.cfg.sine_amplitude_deg
                * math.sin(2 * math.pi * self.cfg.sine_frequency_hz * elapsed + phase_rad))

    def _sequence(self, elapsed: float) -> float:
        """Linear interpolation between waypoints."""
        seq = self.cfg.sequence
        if not seq:
            return 0.0
        if elapsed <= seq[0][0]:
            return seq[0][1]
        if elapsed >= seq[-1][0]:
            return seq[-1][1]
        for i in range(len(seq) - 1):
            t0, a0 = seq[i]
            t1, a1 = seq[i + 1]
            if t0 <= elapsed <= t1:
                alpha = (elapsed - t0) / (t1 - t0) if t1 > t0 else 0.0
                return a0 + alpha * (a1 - a0)
        return seq[-1][1]

    def _csv_lookup(self, elapsed: float) -> float:
        return self._sequence_from_data(elapsed, self._csv_data)

    @staticmethod
    def _sequence_from_data(elapsed: float, data: list[tuple[float, float]]) -> float:
        if not data:
            return 0.0
        if elapsed <= data[0][0]:
            return data[0][1]
        if elapsed >= data[-1][0]:
            return data[-1][1]
        for i in range(len(data) - 1):
            t0, a0 = data[i]
            t1, a1 = data[i + 1]
            if t0 <= elapsed <= t1:
                alpha = (elapsed - t0) / (t1 - t0) if t1 > t0 else 0.0
                return a0 + alpha * (a1 - a0)
        return data[-1][1]

    def _load_csv(self) -> None:
        """Load CSV file with columns: time_s, angle_deg."""
        path = self.cfg.csv_path
        if not os.path.isfile(path):
            return
        self._csv_data = []
        try:
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) < 2:
                        continue
                    try:
                        t = float(row[0])
                        a = float(row[1])
                        self._csv_data.append((t, a))
                    except ValueError:
                        pass
            self._csv_data.sort(key=lambda x: x[0])
        except Exception:
            self._csv_data = []

    def scenario_description(self) -> str:
        """Human-readable description of current scenario."""
        c = self.cfg
        if c.scenario == Scenario.CONSTANT:
            return f"Constant {c.constant_deg:.1f}°"
        elif c.scenario == Scenario.STEP:
            return f"Step {c.step_from_deg:.1f}° → {c.step_to_deg:.1f}° at t={c.step_time_s:.1f}s"
        elif c.scenario == Scenario.RAMP:
            return f"Ramp {c.ramp_rate_deg_s:.1f}°/s from {c.ramp_start_deg:.1f}°"
        elif c.scenario == Scenario.SINE:
            return (f"Sine A={c.sine_amplitude_deg:.1f}° "
                    f"f={c.sine_frequency_hz:.3f}Hz offset={c.sine_offset_deg:.1f}°")
        elif c.scenario == Scenario.SEQUENCE:
            return f"Sequence ({len(c.sequence)} waypoints)"
        elif c.scenario == Scenario.CSV_IMPORT:
            return f"CSV: {os.path.basename(c.csv_path)} ({len(self._csv_data)} pts)"
        return "Unknown"
