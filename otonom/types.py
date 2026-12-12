"""Shared data types passed between pipeline stages.

Pipeline:  Camera -> Perception -> Planner -> Controller -> MotorDriver
"""
from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Frame:
    """One camera image (e.g. a numpy BGR array) plus timestamp."""
    image: Any = None
    timestamp: float = 0.0


@dataclass
class Perception:
    """What the car 'sees' in a frame."""
    lane_offset: float = 0.0        # -1 (far left) .. +1 (far right), 0 = centered
    lane_curvature: float = 0.0     # TODO: units/sign convention
    obstacle_detected: bool = False
    obstacle_distance_m: float = float("inf")
    notes: List[str] = field(default_factory=list)


@dataclass
class Plan:
    """High-level intent from the planner."""
    target_speed: float = 0.0       # 0..1 normalized
    target_lane_offset: float = 0.0
    stop: bool = True


@dataclass
class Command:
    """Low-level actuator command from the controller."""
    throttle: float = 0.0           # -1 (reverse) .. +1 (forward)
    steering: float = 0.0           # -1 (full left) .. +1 (full right)
