"""m3th on mock pins and a fake pinctrl - no hardware touched."""
import pytest
from gpiozero import Device
from gpiozero.pins.mock import MockFactory, MockPWMPin

Device.pin_factory = MockFactory(pin_class=MockPWMPin)

from otonom import m3th


@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path):
    Device.pin_factory.reset()
    monkeypatch.setattr(m3th, "_s", m3th._State())
    monkeypatch.setattr(m3th, "LOG_FILE", tmp_path / "m3th.log")
    monkeypatch.setattr(m3th, "TICK_S", 0.005)
    monkeypatch.setattr("otonom.hardware.shutdown.stop_on_signals", lambda: None)
    yield
    m3th.disarm()


def _sent(monkeypatch):
    """Record every command the driver gets."""
    cmds = []
    real_apply = m3th._s.driver.apply
    monkeypatch.setattr(m3th._s.driver, "apply", lambda c: (cmds.append(c), real_apply(c)))
    return cmds


# --- arming and dry run ---

def test_not_armed_never_touches_motors(capsys):
    m3th.forward(1)
    assert m3th.status()["mode"] == "dry run"
    assert "arm the motors to apply" in capsys.readouterr().out


def test_armed_drive_runs_then_stops(monkeypatch):
    m3th.arm()
    cmds = _sent(monkeypatch)
    m3th.forward(0.03)
    assert cmds and all(c.throttle == m3th._s.cfg.max_speed for c in cmds)
    left = m3th._s.driver._left
    assert left._fwd.value == 0 and left._rev.value == 0      # stopped at the end


def test_disarm_goes_back_to_dry_run():
    m3th.arm()
    m3th.disarm()
    assert m3th.status()["mode"] == "dry run" and m3th._s.cfg.dry_run


# --- limits and the bypass ---

def test_too_long_is_refused_then_forced_with_reason_and_logged():
    with pytest.raises(m3th.Refused, match="max. time"):
        m3th.forward(9)
    with pytest.raises(m3th.Refused, match="reason"):
        m3th.forward(9, force=True)
    m3th.forward(9, force=True, reason="long hallway test")      # dry run: returns at once
    assert m3th.status()["forced"][0][2] == "long hallway test"
    assert "long hallway test" in m3th.LOG_FILE.read_text()


def test_out_of_range_is_never_forceable():
    with pytest.raises(m3th.Refused):
        m3th.drive(1.5, force=True, reason="x")
    with pytest.raises(m3th.Refused):
        m3th.turn("up")


def test_settings_cannot_be_changed():
    with pytest.raises(m3th.Refused, match="config.py"):
        m3th.configure(max_duty=1.0)
    copy = m3th.settings()
    copy.max_duty = 1.0
    assert m3th.settings().max_duty != 1.0


# --- turns and spins ---

def test_turn_and_spin_directions(monkeypatch):
    m3th.arm()
    cmds = _sent(monkeypatch)
    m3th.turn("right", 0.02)
    m3th.spin("left", 0.02)
    assert cmds[0].steering > 0 and cmds[0].throttle > 0
    assert cmds[-1].steering < 0 and cmds[-1].throttle == 0


def test_bench_needs_arm():
    with pytest.raises(m3th.Refused, match="arm"):
        m3th.bench("left")


# --- wiring check with a fake pinctrl ---

class FakePins:
    """Pretends to be pinctrl. Pins in `to_gnd` always read low, like a short."""
    def __init__(self, to_gnd=(), outputs=()):
        self.to_gnd, self.state = set(to_gnd), {}
        for p in outputs:
            self.state[p] = ("op", "dl")

    def __call__(self, *args):
        if args[0] == "get":
            p = int(args[1])
            func, drive = self.state.get(p, ("ip", None))
            level = "lo" if p in self.to_gnd or drive != "dh" else "hi"
            d = f"{drive} " if func == "op" else ""
            return f"{p:2}: {func} {d}pn | {level} // GPIO{p}\n"
        p = int(args[1])
        rest = args[2:]
        if rest[0] == "ip":
            self.state[p] = ("ip", None)
        elif rest[0] == "op":
            self.state[p] = ("op", rest[1])
        else:
            self.state[p] = ("op", rest[0])
        return ""


def test_wiring_ok(monkeypatch):
    fake = FakePins()
    monkeypatch.setattr(m3th, "_pinctrl", fake)
    assert m3th.check_wiring("both") is True
    assert all(v[0] == "ip" for v in fake.state.values())        # every pin released


def test_wiring_finds_the_l_en_short(monkeypatch, capsys):
    monkeypatch.setattr(m3th, "_pinctrl", FakePins(to_gnd={16}))
    assert m3th.check_wiring("left") is False
    out = capsys.readouterr().out
    assert "L_EN  GPIO 16: PULLED TO GND" in out and "R_EN  GPIO  5: ok" in out


def test_wiring_never_has_two_pins_high(monkeypatch):
    fake = FakePins()
    highest = []
    real = fake.__call__

    def watch(*args):
        out = real(*args)
        highest.append(sum(1 for f, d in fake.state.values() if d == "dh"))
        return out
    monkeypatch.setattr(m3th, "_pinctrl", watch)
    m3th.check_wiring("both")
    assert max(highest) == 1


def test_wiring_refuses_busy_pins_and_armed(monkeypatch):
    monkeypatch.setattr(m3th, "_pinctrl", FakePins(outputs={12}))
    with pytest.raises(RuntimeError, match="another program"):
        m3th.check_wiring("left")
    m3th.arm()
    with pytest.raises(m3th.Refused, match="disarm"):
        m3th.check_wiring("left")


def test_pinctrl_line_parsing():
    for line, want in ((" 5: ip    pn | lo // GPIO5 = input", ("ip", "lo")),
                       ("16: op dh pn | lo // GPIO16 = output", ("op", "lo")),
                       ("16: no    pd | -- // GPIO16 = none", ("no", "--"))):
        m = m3th._PIN_LINE.match(line)
        assert (m.group(2), m.group(4)) == want


# --- camera ---

def test_snapshot_with_fake_camera_explains(monkeypatch):
    with pytest.raises(RuntimeError, match="camera_type"):
        m3th.snapshot()


def test_snapshot_saves_a_picture(monkeypatch, tmp_path):
    import numpy as np
    from otonom.types import Frame

    class Cam:
        def read(self):
            return Frame(image=np.zeros((4, 6, 3), dtype=np.uint8))
        def close(self):
            pass
    m3th._s.cam = Cam()
    p = m3th.snapshot(tmp_path / "a.jpg")
    assert p.exists() and p.stat().st_size > 0
