# servo_demo/controller/metrics.py
"""
Performance metrics calculation for point-to-point and continuous tracking motion.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np


@dataclass
class PointToPointMetrics:
    target_deg: float = 0.0
    final_actual_deg: float = 0.0
    final_error_deg: float = 0.0
    abs_final_error_deg: float = 0.0
    peak_overshoot_deg: float = 0.0
    peak_overshoot_pct: float = 0.0
    rise_time_s: float = 0.0       # 10% to 90%
    settling_time_s: float = 0.0   # within tolerance
    duration_s: float = 0.0
    settled: bool = False


@dataclass
class TrackingMetrics:
    mean_abs_error_deg: float = 0.0
    rms_error_deg: float = 0.0
    max_abs_error_deg: float = 0.0
    in_tolerance_pct: float = 0.0
    samples_count: int = 0
    duration_s: float = 0.0


class MetricsCalculator:
    """Calculates motion control performance metrics from time series arrays."""

    @staticmethod
    def calculate_point_to_point(
        times: list[float] | np.ndarray,
        targets: list[float] | np.ndarray,
        actuals: list[float] | np.ndarray,
        tolerance_deg: float = 0.5
    ) -> PointToPointMetrics:
        t = np.asarray(times)
        tgt = np.asarray(targets)
        act = np.asarray(actuals)

        if len(t) < 2:
            return PointToPointMetrics()

        t0 = t[0]
        final_tgt = tgt[-1]
        final_act = act[-1]
        final_err = final_tgt - final_act
        abs_final_err = abs(final_err)
        duration = t[-1] - t0

        start_act = act[0]
        step_amplitude = final_tgt - start_act

        # Overshoot
        overshoot_deg = 0.0
        overshoot_pct = 0.0
        if abs(step_amplitude) > 1e-4:
            if step_amplitude > 0:
                peak = np.max(act)
                if peak > final_tgt:
                    overshoot_deg = peak - final_tgt
            else:
                peak = np.min(act)
                if peak < final_tgt:
                    overshoot_deg = final_tgt - peak
            overshoot_pct = (overshoot_deg / abs(step_amplitude)) * 100.0

        # Rise time (10% to 90%)
        rise_time = 0.0
        if abs(step_amplitude) > 1e-4:
            v10 = start_act + 0.10 * step_amplitude
            v90 = start_act + 0.90 * step_amplitude
            t10, t90 = None, None
            for ti, ai in zip(t, act):
                if step_amplitude > 0:
                    if t10 is None and ai >= v10:
                        t10 = ti
                    if t90 is None and ai >= v90:
                        t90 = ti
                        break
                else:
                    if t10 is None and ai <= v10:
                        t10 = ti
                    if t90 is None and ai <= v90:
                        t90 = ti
                        break
            if t10 is not None and t90 is not None:
                rise_time = max(0.0, t90 - t10)

        # Settling time (last time entering tolerance band and staying inside)
        errors = np.abs(act - final_tgt)
        outside_indices = np.where(errors > tolerance_deg)[0]
        settling_time = 0.0
        settled = False
        if len(outside_indices) == 0:
            settling_time = 0.0
            settled = True
        elif outside_indices[-1] < len(t) - 1:
            settling_idx = outside_indices[-1] + 1
            settling_time = t[settling_idx] - t0
            settled = True

        return PointToPointMetrics(
            target_deg=float(final_tgt),
            final_actual_deg=float(final_act),
            final_error_deg=float(final_err),
            abs_final_error_deg=float(abs_final_err),
            peak_overshoot_deg=float(overshoot_deg),
            peak_overshoot_pct=float(overshoot_pct),
            rise_time_s=float(rise_time),
            settling_time_s=float(settling_time),
            duration_s=float(duration),
            settled=settled
        )

    @staticmethod
    def calculate_tracking(
        times: list[float] | np.ndarray,
        targets: list[float] | np.ndarray,
        actuals: list[float] | np.ndarray,
        tolerance_deg: float = 0.5
    ) -> TrackingMetrics:
        t = np.asarray(times)
        tgt = np.asarray(targets)
        act = np.asarray(actuals)

        if len(t) == 0:
            return TrackingMetrics()

        errors = tgt - act
        abs_errors = np.abs(errors)

        mate = float(np.mean(abs_errors))
        rmse = float(np.sqrt(np.mean(errors ** 2)))
        maxe = float(np.max(abs_errors))
        within_tol = float(np.sum(abs_errors <= tolerance_deg) / len(t) * 100.0)
        duration = float(t[-1] - t[0]) if len(t) > 1 else 0.0

        return TrackingMetrics(
            mean_abs_error_deg=mate,
            rms_error_deg=rmse,
            max_abs_error_deg=maxe,
            in_tolerance_pct=within_tol,
            samples_count=len(t),
            duration_s=duration
        )
