# servo_demo/models/position_converter.py
"""
Precision position conversion for ELD2-RS7020B (10,000 counts/rev default).
"""
import math

class PositionConverter:
    def __init__(self, counts_per_rev: int = 10000, direction: int = 1):
        self.cpr = counts_per_rev
        self.direction = direction

    def revs_and_angle_to_cmd(self, revs: int, angle_deg: float) -> int:
        """cmd_target = round((N + theta/360) * P)"""
        total_deg = float(revs) * 360.0 + float(angle_deg)
        return self.degrees_to_counts(total_deg)

    def degrees_to_counts(self, deg: float) -> int:
        raw = deg * self.cpr / 360.0
        return int(round(raw)) * self.direction

    def counts_to_degrees(self, counts: int) -> float:
        return float(counts) * self.direction * 360.0 / self.cpr

    def rpm_to_deg_s(self, rpm: float) -> float:
        return rpm * 360.0 / 60.0

    def deg_s_to_rpm(self, deg_s: float) -> float:
        return deg_s * 60.0 / 360.0
