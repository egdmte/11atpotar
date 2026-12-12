"""Turns a Plan + Perception into actuator Commands."""
from .pid import PID
from ..config import Config
from ..types import Perception, Plan, Command


def _clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


class Controller:
    def __init__(self, cfg: Config):
        self.steering_pid = PID(*cfg.steering_pid)

    def compute(self, plan: Plan, p: Perception, dt: float) -> Command:
        if plan.stop:
            self.steering_pid.reset()
            return Command(throttle=0.0, steering=0.0)
        error = plan.target_lane_offset - p.lane_offset
        steering = _clamp(self.steering_pid.update(error, dt))
        return Command(throttle=_clamp(plan.target_speed), steering=steering)
