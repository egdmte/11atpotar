from otonom.car import Car
from otonom.config import Config
from otonom.hardware.base import MotorDriver


class RecordingMotor(MotorDriver):
    def __init__(self):
        self.cmds = []
    def apply(self, cmd): self.cmds.append(cmd)
    def stop(self): pass


def test_one_step_runs():
    motor = RecordingMotor()
    Car(Config(), motor=motor).step(0.05)
    assert len(motor.cmds) == 1
