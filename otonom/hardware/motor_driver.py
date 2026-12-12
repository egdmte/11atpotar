"""Motor driver implementations.

Hardware: two BTS7960 boards, one per driven rear wheel. The front wheels are
free, so the car steers by running the left and right wheels at different speeds.
"""
import logging
import threading
import time

from .base import MotorDriver
from ..types import Command

log = logging.getLogger(__name__)


def _clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def mix(throttle: float, steering: float, gain: float = 1.0) -> tuple[float, float]:
    """Differential mix: (throttle, steering) -> (left, right), each in -1..1.

    steering > 0 turns right (left wheel faster). If either side would exceed
    +-1, both are scaled down together so the turn ratio is preserved.
    """
    left = throttle + gain * steering
    right = throttle - gain * steering
    biggest = max(abs(left), abs(right), 1.0)
    return left / biggest, right / biggest


class DryRunMotorDriver(MotorDriver):
    """Logs commands instead of driving anything. Default until hardware is wired."""
    def apply(self, cmd: Command) -> None:
        log.info("DRY-RUN throttle=%.2f steering=%.2f", cmd.throttle, cmd.steering)

    def stop(self) -> None:
        log.info("DRY-RUN stop")


class BTS7960Channel:
    """One BTS7960 board driving one motor. speed in -1..1."""
    def __init__(self, rpwm: int, lpwm: int, r_en: int, l_en: int, pwm_hz: int, invert: bool = False):
        from gpiozero import DigitalOutputDevice, PWMOutputDevice  # imported lazily: Pi only
        self._fwd = PWMOutputDevice(rpwm, frequency=pwm_hz, initial_value=0)
        self._rev = PWMOutputDevice(lpwm, frequency=pwm_hz, initial_value=0)
        self._r_en = DigitalOutputDevice(r_en, initial_value=False)
        self._l_en = DigitalOutputDevice(l_en, initial_value=False)
        self._invert = invert

    def set(self, speed: float) -> None:
        speed = _clamp(speed)
        if self._invert:
            speed = -speed
        self._r_en.on()   # both halves must be enabled for either direction
        self._l_en.on()
        # Only one direction pin is ever driven; the other is forced to 0.
        if speed >= 0:
            self._rev.value = 0.0
            self._fwd.value = speed
        else:
            self._fwd.value = 0.0
            self._rev.value = -speed

    def stop(self) -> None:
        self._fwd.value = 0.0
        self._rev.value = 0.0
        self._r_en.off()
        self._l_en.off()

    def close(self) -> None:
        self.stop()
        for d in (self._fwd, self._rev, self._r_en, self._l_en):
            d.close()


class RealMotorDriver(MotorDriver):
    """Drives the two rear wheels through two BTS7960 boards.

    Safety built in:
    - output is scaled by Config.max_duty
    - a watchdog stops the motors if apply() isn't called for command_timeout_s
    """
    def __init__(self, cfg):
        self._cfg = cfg
        self._left = BTS7960Channel(cfg.left_rpwm, cfg.left_lpwm, cfg.left_r_en, cfg.left_l_en, cfg.pwm_hz, cfg.invert_left)
        self._right = BTS7960Channel(cfg.right_rpwm, cfg.right_lpwm, cfg.right_r_en, cfg.right_l_en, cfg.pwm_hz, cfg.invert_right)
        self._lock = threading.Lock()
        self._last_cmd = time.monotonic()
        self._moving = False
        self._closed = False
        self._watchdog = threading.Thread(target=self._watch, daemon=True)
        self._watchdog.start()

    def apply(self, cmd: Command) -> None:
        left, right = mix(_clamp(cmd.throttle), _clamp(cmd.steering), self._cfg.steering_gain)
        cap = self._cfg.max_duty
        with self._lock:
            if self._closed:
                return
            self._left.set(left * cap)
            self._right.set(right * cap)
            self._last_cmd = time.monotonic()
            self._moving = True

    def stop(self) -> None:
        with self._lock:
            self._halt()

    def close(self) -> None:
        """Stop and release the GPIO pins."""
        with self._lock:
            self._halt()
            self._closed = True
            self._left.close()
            self._right.close()

    def _halt(self) -> None:
        self._left.stop()
        self._right.stop()
        self._moving = False

    def _watch(self) -> None:
        while not self._closed:
            time.sleep(0.05)
            with self._lock:
                if self._moving and time.monotonic() - self._last_cmd > self._cfg.command_timeout_s:
                    log.warning("Command timeout: stopping motors")
                    self._halt()
