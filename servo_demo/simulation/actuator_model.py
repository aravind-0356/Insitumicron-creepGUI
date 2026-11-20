# servo_demo/simulation/actuator_model.py
"""
Simulated STM32 Closed-Loop Motor Controller.
Emulates the STM32's internal PID + Velocity Feedforward control loop
commanding a velocity-mode servo actuator with encoder feedback.
"""
import math

class ActuatorModel:
    def __init__(self, cpr: int = 10000, max_rpm: float = 3000.0):
        self.cpr = cpr
        self.max_rpm = max_rpm
        
        # Simulated motor physics state
        self.position_deg = 0.0
        self.velocity_rpm = 0.0
        
        # STM32 PID gains
        self.kp = 1.2
        self.ki = 0.05
        self.kd = 0.01
        self.integral_err = 0.0
        self.last_err = 0.0

    def reset(self, initial_pos_deg: float = 0.0):
        self.position_deg = initial_pos_deg
        self.velocity_rpm = 0.0
        self.integral_err = 0.0
        self.last_err = 0.0

    def step(self, dt: float, target_deg: float, feedforward_rpm: float = 0.0) -> float:
        """
        Runs one step of the STM32 closed-loop PID+FF algorithm and plant update.
        """
        if dt <= 0:
            return self.position_deg

        err = target_deg - self.position_deg
        
        # Integral with anti-windup clamping
        self.integral_err += err * dt
        self.integral_err = max(-500.0, min(500.0, self.integral_err))
        
        # Derivative
        deriv = (err - self.last_err) / dt if dt > 0 else 0.0
        self.last_err = err

        # STM32 Control Output: Commanded RPM = PID + FF
        pid_output_rpm = (self.kp * err) + (self.ki * self.integral_err) + (self.kd * deriv)
        cmd_rpm = pid_output_rpm + feedforward_rpm
        
        # Motor hardware clamp (up to ±3000 RPM)
        cmd_rpm = max(-self.max_rpm, min(self.max_rpm, cmd_rpm))

        # Motor acceleration lag (simulating physical inertia and drive velocity loop)
        accel_limit = 4000.0 * dt  # RPM/s
        if cmd_rpm > self.velocity_rpm:
            self.velocity_rpm = min(cmd_rpm, self.velocity_rpm + accel_limit)
        else:
            self.velocity_rpm = max(cmd_rpm, self.velocity_rpm - accel_limit)

        # Integrate angle
        deg_per_s = self.velocity_rpm * 360.0 / 60.0
        self.position_deg += deg_per_s * dt

        return self.position_deg
