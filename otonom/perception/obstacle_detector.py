"""Obstacle detection (camera- or ultrasonic-based)."""
from ..types import Frame


class ObstacleDetector:
    def detect(self, frame: Frame) -> tuple[bool, float]:
        """Return (detected, distance_m).

        TODO: ultrasonic sensor and/or vision-based detection.
        """
        return False, float("inf")
