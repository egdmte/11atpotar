"""Decides what the car should do given what it perceives."""
from ..config import Config
from ..types import Perception, Plan


class Planner:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def plan(self, p: Perception) -> Plan:
        """TODO: behaviors (lane keeping, stop at obstacle, signs, parking...)."""
        if not self.cfg.enable_driving:
            return Plan(stop=True)      # safe default: never move unless explicitly enabled
        if p.obstacle_detected and p.obstacle_distance_m < self.cfg.safe_distance_m:
            return Plan(stop=True)
        return Plan(target_speed=self.cfg.max_speed, target_lane_offset=0.0, stop=False)
