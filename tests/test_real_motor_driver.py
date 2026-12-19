"""Runs RealMotorDriver against gpiozero's mock pins - no hardware touched."""
import time
from gpiozero import Device
from gpiozero.pins.mock import MockFactory, MockPWMPin

Device.pin_factory = MockFactory(pin_class=MockPWMPin)  # mock pins with PWM, no hardware

from otonom.config import Config
from otonom.hardware.motor_driver import RealMotorDriver
from otonom.types import Command


def _make(**kw):
    kw.setdefault("invert_left", False)    # tests check raw RPWM/LPWM, independent of how the car is wired
    kw.setdefault("invert_right", False)
    return RealMotorDriver(Config(dry_run=False, **kw))


def test_forward_is_capped_and_one_direction_only():
    d = _make(max_duty=0.4)
    d.apply(Command(throttle=1.0, steering=0.0))
    assert d._left._fwd.value == 0.4 and d._left._rev.value == 0
    assert d._left._r_en.value and d._left._l_en.value
    d.close()


def test_reverse_uses_other_pin():
    d = _make(max_duty=0.4)
    d.apply(Command(throttle=-0.5, steering=0.0))
    assert d._left._fwd.value == 0 and d._left._rev.value > 0
    d.close()


def test_watchdog_stops_motors():
    d = _make(command_timeout_s=0.1)
    d.apply(Command(throttle=0.5, steering=0.0))
    time.sleep(0.4)
    assert d._left._fwd.value == 0 and not d._left._r_en.value and not d._left._l_en.value
    d.close()
