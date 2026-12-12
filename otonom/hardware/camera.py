"""Camera implementations and the factory that switches between them.

Choose the camera with Config.camera_type:
    "fake" - empty frames, no hardware (development)
    "usb"  - USB webcam via OpenCV          (needs: pip install opencv-python)
    "csi"  - Pi ribbon-cable camera via picamera2

All cameras return Frame objects whose .image is a BGR numpy array
(or None for FakeCamera), so the rest of the pipeline doesn't care which is used.
"""
import time

from .base import Camera
from ..types import Frame


class FakeCamera(Camera):
    """Returns empty frames. Use for development without hardware."""
    def read(self) -> Frame:
        return Frame(image=None, timestamp=time.time())


class USBCamera(Camera):
    """USB webcam through OpenCV."""
    def __init__(self, index: int = 0, width: int = 640, height: int = 480):
        try:
            import cv2
        except ImportError as e:
            raise RuntimeError("USB camera needs OpenCV: pip install opencv-python") from e
        self._cap = cv2.VideoCapture(index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Could not open USB camera at index {index}")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read(self) -> Frame:
        ok, image = self._cap.read()
        if not ok:
            raise RuntimeError("USB camera failed to return a frame")
        return Frame(image=image, timestamp=time.time())

    def close(self) -> None:
        self._cap.release()


class PiCamera(Camera):
    """Pi ribbon-cable (CSI) camera through picamera2."""
    def __init__(self, index: int = 0, width: int = 640, height: int = 480):
        try:
            from picamera2 import Picamera2
        except ImportError as e:
            raise RuntimeError("CSI camera needs picamera2: sudo apt install python3-picamera2") from e
        self._cam = Picamera2(index)
        # "BGR888" gives a BGR array (OpenCV order) despite the confusing name.
        config = self._cam.create_video_configuration(
            main={"size": (width, height), "format": "BGR888"}
        )
        self._cam.configure(config)
        self._cam.start()

    def read(self) -> Frame:
        return Frame(image=self._cam.capture_array(), timestamp=time.time())

    def close(self) -> None:
        self._cam.stop()
        self._cam.close()


def make_camera(cfg) -> Camera:
    """Build the camera selected in the config."""
    kind = cfg.camera_type
    if kind == "fake":
        return FakeCamera()
    if kind == "usb":
        return USBCamera(cfg.camera_index, cfg.frame_width, cfg.frame_height)
    if kind == "csi":
        return PiCamera(cfg.camera_index, cfg.frame_width, cfg.frame_height)
    raise ValueError(f"Unknown camera_type {kind!r}; use 'fake', 'usb' or 'csi'")
