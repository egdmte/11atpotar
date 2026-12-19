"""Central configuration. Tune values here, not in the modules."""
from dataclasses import dataclass


@dataclass
class Config:
    loop_hz: float = 20.0
    dry_run: bool = True            # True = commands are only logged, motors never touched
    enable_driving: bool = False    # False = planner always says STOP, even with real motors.
                                    # Turn on only when perception can be trusted (main.py --drive)
    camera_type: str = "fake"      # "fake" | "usb" | "csi"
    camera_index: int = 0
    frame_width: int = 640
    frame_height: int = 480
    max_speed: float = 0.8          # x max_duty = driving power (0.8 x 0.5 = 40 %). Motors need ~30 % to turn
    safe_distance_m: float = 0.5
    steering_pid: tuple = (0.8, 0.0, 0.1)   # Kp, Ki, Kd - TODO tune

    # --- Motors: 2x BTS7960, one board per rear wheel (BCM GPIO numbers) ---
    # Wiring per board: RPWM, LPWM -> pins below; R_EN, L_EN -> their own pins (both must be on);
    # VCC -> Pi 3.3V, GND -> Pi GND (common with battery GND).
    # 12/13/18/19 are the Pi 5 hardware-PWM pins, kept free for a later upgrade.
    left_rpwm: int = 12
    left_lpwm: int = 13
    left_r_en: int = 5
    left_l_en: int = 16
    right_rpwm: int = 18
    right_lpwm: int = 19
    right_r_en: int = 6
    right_l_en: int = 26
    invert_left: bool = True      # left motor turned backwards on the car
    invert_right: bool = True     # right motor turned backwards on the car
    pwm_hz: int = 1000              # BTS7960 handles up to ~25 kHz; lgpio software PWM prefers lower
    max_duty: float = 0.5           # hard cap on motor power, 0..1. Raise slowly (was 0.4 until 2026-12-19).
    steering_gain: float = 1.0      # how strongly steering differs left/right wheels
    command_timeout_s: float = 0.5  # no command for this long -> motors stop

