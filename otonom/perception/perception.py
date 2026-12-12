"""Combines all detectors into one Perception result."""
from .lane_detector import LaneDetector
from .obstacle_detector import ObstacleDetector
from ..types import Frame, Perception as PerceptionResult


class PerceptionModule:
    def __init__(self, lane: LaneDetector, obstacle: ObstacleDetector):
        self.lane = lane
        self.obstacle = obstacle

    def process(self, frame: Frame) -> PerceptionResult:
        offset, curvature = self.lane.detect(frame)
        detected, dist = self.obstacle.detect(frame)
        return PerceptionResult(
            lane_offset=offset,
            lane_curvature=curvature,
            obstacle_detected=detected,
            obstacle_distance_m=dist,
        )
