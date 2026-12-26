from gpiozero import Device
from gpiozero.pins.mock import MockFactory, MockPWMPin

Device.pin_factory = MockFactory(pin_class=MockPWMPin)

from otonom.config import Config
from otonom.hardware.motor_driver import RealMotorDriver
from scripts.turn_test import phases, run, wheel_power


class Spy(RealMotorDriver):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.cmds = []

    def apply(self, cmd):
        self.cmds.append(cmd)
        super().apply(cmd)


def test_right_turn_runs_left_wheel_faster():
    cfg = Config(dry_run=False)
    right_turn, left_turn = phases(0.8, 0.4, spin=False)
    l, r = wheel_power(right_turn[1], cfg)
    assert l > r > 0
    l, r = wheel_power(left_turn[1], cfg)
    assert r > l > 0


def test_spin_turns_wheels_opposite_ways():
    cfg = Config(dry_run=False)
    spins = phases(0.8, 0.4, spin=True)[2:]
    for _, cmd in spins:
        l, r = wheel_power(cmd, cfg)
        assert l == -r and abs(l) == cfg.max_duty


def test_run_sends_every_phase_and_ends_stopped():
    cfg = Config(dry_run=False, invert_left=False, invert_right=False)
    d = Spy(cfg)
    plan = phases(0.8, 0.4, spin=True)
    run(d, plan, cfg, seconds=0.02, pause_s=0, tick_s=0.01)
    sent = {(c.throttle, c.steering) for c in d.cmds}
    assert sent == {(c.throttle, c.steering) for _, c in plan}
    for ch in (d._left, d._right):
        assert ch._fwd.value == 0 and ch._rev.value == 0
    d.close()
