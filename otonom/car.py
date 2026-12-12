"""Wires every component together and runs the control loop."""
import logging
import time

from .config import Config
from .hardware.base import Camera, MotorDriver
from .hardware.camera import make_camera
from .hardware.shutdown import stop_on_signals
from .hardware.motor_driver import DryRunMotorDriver, RealMotorDriver
from .perception.lane_detector import LaneDetector
from .perception.obstacle_detector import ObstacleDetector
from .perception.perception import PerceptionModule
from .planning.planner import Planner
from .control.controller import Controller

log = logging.getLogger(__name__)


class Car:
    def __init__(self, cfg: Config, camera: Camera | None = None, motor: MotorDriver | None = None):
        self.cfg = cfg
        self.camera = camera or make_camera(cfg)
        self.motor = motor or (DryRunMotorDriver() if cfg.dry_run else RealMotorDriver(cfg))
        self.perception = PerceptionModule(LaneDetector(), ObstacleDetector())
        self.planner = Planner(cfg)
        self.controller = Controller(cfg)

    def step(self, dt: float) -> None:
        """One iteration: sense -> think -> act."""
        frame = self.camera.read()
        seen = self.perception.process(frame)
        plan = self.planner.plan(seen)
        cmd = self.controller.compute(plan, seen, dt)
        self.motor.apply(cmd)

    def run(self) -> None:
        stop_on_signals()
        period = 1.0 / self.cfg.loop_hz
        last = time.monotonic()
        try:
            while True:
                now = time.monotonic()
                self.step(now - last)
                last = now
                time.sleep(max(0.0, period - (time.monotonic() - now)))
        except KeyboardInterrupt:
            pass
        finally:
            self.motor.close()
            self.camera.close()
