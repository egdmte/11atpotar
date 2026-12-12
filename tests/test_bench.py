from gpiozero import Device
from gpiozero.pins.mock import MockFactory, MockPWMPin

Device.pin_factory = MockFactory(pin_class=MockPWMPin)

from otonom.hardware.motor_driver import BTS7960Channel
from scripts.bench_motors import bench


class Spy(BTS7960Channel):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.speeds = []

    def set(self, speed):
        self.speeds.append(speed)
        super().set(speed)


def test_bench_spins_each_wheel_forward_then_reverse_and_ends_stopped():
    left, right = Spy(12, 13, 5, 16, 1000), Spy(18, 19, 6, 26, 1000)
    bench({"LEFT": left, "RIGHT": right}, duty=0.15, spin_s=0, pause_s=0)
    assert left.speeds == [0.15, -0.15] and right.speeds == [0.15, -0.15]
    assert left._fwd.value == 0 and left._rev.value == 0
    for c in (left, right):
        c.close()
