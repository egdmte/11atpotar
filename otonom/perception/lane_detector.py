"""Lane detection from a camera frame."""
from ..types import Frame


class LaneDetector:
    def detect(self, frame: Frame) -> tuple[float, float]:
        """Return (lane_offset, curvature).

        TODO: preprocess (grayscale/blur/ROI), edge or color threshold,
        Hough/sliding-window, compute offset from lane center.
        """
        return 0.0, 0.0
