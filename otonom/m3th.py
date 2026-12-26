"""m3th: the easy way to use the car from Python, with safety checks.

    from otonom import m3th

    m3th.check_wiring("left")        # find wiring faults; motors can't move
    m3th.arm()                       # real motors from here on (without it: dry run, only logged)
    m3th.forward(2)                  # drive 2 s, then stop by itself
    m3th.turn("right", 1.5)
    m3th.spin("left", 1)
    m3th.stop()
    m3th.snapshot()                  # save one camera picture to recordings/
    print(m3th.status())

Safety (accidents, not a lock):
- Nothing touches the motors until arm() is called. Without it every call is logged only.
- Every drive stops by itself after `seconds`, and on exit, Ctrl-C or kill.
  The driver's max_duty cap and its watchdog still apply underneath.
- Requests over the limits raise Refused, with the reason. Pass force=True and a
  reason to go ahead anyway; every forced call is logged to logs/m3th.log and in status().
- Settings (pins, invert, max_duty) can't be changed from here: use otonom/config.py.
The physical kill switch is still the last line of defence.
"""
import atexit
import dataclasses
import logging
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from .config import Config
from .hardware.motor_driver import DryRunMotorDriver, mix
from .types import Command

log = logging.getLogger(__name__)

MAX_SECONDS = 5.0       # longest single drive without force=True
START_POWER = 0.30      # motors need about this much power to turn
TICK_S = 0.05           # how often a running drive resends its command (watchdog is 0.5 s)
TURN_SHARP = 0.15       # default turn: inner wheel ~32 %, outer ~48 %
PROJECT = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT / "logs" / "m3th.log"
RECORDINGS = PROJECT / "recordings"

# Tawnt, the m3th guard bot. One face per mood.
SMUG, EYE_ROLL, SLEEPY, ARMED = "[ ¬‿¬ ]", "[ ◔_◔ ]", "[ -_- ]ᶻ", "[ ►_◄ ]"
_COLOR = {SMUG: "33;1", EYE_ROLL: "33;1", SLEEPY: "90", ARMED: "31;1"}


def _say(face: str, msg: str) -> None:
    """Print one m3th line with Tawnt's face (coloured on a terminal)."""
    shown = f"\033[{_COLOR[face]}m{face}\033[0m" if sys.stdout.isatty() else face
    print(f"{shown}  {msg}")


class Refused(ValueError):
    """A request m3th won't do without force=True (or at all, for settings)."""


class _State:
    def __init__(self):
        self.cfg = Config()
        self.driver = DryRunMotorDriver()
        self.armed = False
        self.cam = None
        self.last = None            # (label, Command, time)
        self.forced = []            # [(time, what, reason)]
        self.lock = threading.RLock()


_s = _State()


# --- arming ---------------------------------------------------------------

def arm() -> None:
    """Use the real motors from now on. Wheels up for the first try."""
    with _s.lock:
        if _s.armed:
            return
        from .hardware.motor_driver import RealMotorDriver
        from .hardware.shutdown import stop_on_signals
        try:
            stop_on_signals()
        except ValueError:          # not the main thread: atexit still covers normal exits
            pass
        cfg = dataclasses.replace(_s.cfg, dry_run=False)
        try:
            driver = RealMotorDriver(cfg)
        except Exception as e:
            raise RuntimeError(f"Could not claim the motor pins ({e}). "
                               "Is another program (main.py --drive, a debug tool) running?") from e
        _s.cfg, _s.driver, _s.armed = cfg, driver, True
        _say(ARMED, f"The car is now armed.  (power capped at {cfg.max_duty:.0%})")


def disarm() -> None:
    """Stop, release the motor pins, and go back to dry run."""
    with _s.lock:
        if not _s.armed:
            return
        _s.driver.close()
        _s.cfg = dataclasses.replace(_s.cfg, dry_run=True)
        _s.driver, _s.armed = DryRunMotorDriver(), False
        _say(SLEEPY, "See you then.")


def _cleanup() -> None:
    try:
        disarm()
    finally:
        if _s.cam is not None:
            _s.cam.close()
            _s.cam = None


atexit.register(_cleanup)


# --- limits and bypass ----------------------------------------------------

def _check(ok: bool, problem: str, force: bool, reason) -> None:
    """Refuse unless forced; a forced bypass needs a reason and is logged."""
    if ok:
        return
    if not force:
        raise Refused(f"{SMUG}  {problem} Add a reason.")
    if not reason or not str(reason).strip():
        raise Refused(f"{SMUG}  Trust is broken once and for all. Add a reason to force commands.")
    entry = (datetime.now().isoformat(timespec="seconds"), problem, str(reason))
    _s.forced.append(entry)
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a") as f:
        f.write(f"{entry[0]}  FORCED  {problem}  reason: {entry[2]}\n")
    log.warning("m3th FORCED: %s (reason: %s)", problem, reason)
    _say(EYE_ROLL, f'Fine. Logged: "{reason}".')


def _range(name: str, value: float, lo: float, hi: float) -> None:
    if not lo <= value <= hi:
        raise Refused(f"{name} must be {lo}..{hi}, got {value}")   # never forceable: the driver clips anyway


def wheel_power(throttle: float, steering: float = 0.0) -> tuple[float, float]:
    """Power (-1..1) each wheel would get, after mixing and the max_duty cap."""
    left, right = mix(throttle, steering, _s.cfg.steering_gain)
    return left * _s.cfg.max_duty, right * _s.cfg.max_duty


# --- driving --------------------------------------------------------------

def drive(throttle: float, steering: float = 0.0, seconds: float = 2.0, *,
          force: bool = False, reason: str | None = None, label: str = "drive") -> None:
    """Drive for `seconds`, then stop. throttle and steering are -1..1 (steering > 0 = right).

    Blocks until done. Ctrl-C stops the motors and is passed on.
    """
    _range("throttle", throttle, -1, 1)
    _range("steering", steering, -1, 1)
    if seconds <= 0:
        raise Refused(f"seconds must be above 0, got {seconds}")
    _check(seconds <= MAX_SECONDS,
           f"Configured max. time is {MAX_SECONDS:g} seconds, why do you need {seconds:g} seconds?",
           force, reason)

    left, right = wheel_power(throttle, steering)
    lr = f"{left:+.0%} to {right:+.0%} (L-R)"
    if _s.armed:
        _say(ARMED, f"The car is armed, {lr}")
    else:
        _say(SLEEPY, f"{lr} noted, arm the motors to apply")
    for side, p in (("left", left), ("right", right)):
        if 0 < abs(p) < START_POWER:
            print(f"      {side} wheel below {START_POWER:.0%}: it may not turn")

    cmd = Command(throttle=throttle, steering=steering)
    with _s.lock:
        _s.last = (label, cmd, time.time())
        driver = _s.driver
    try:
        if not _s.armed:
            driver.apply(cmd)          # one log line is enough in dry run
            return
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            driver.apply(cmd)
            time.sleep(TICK_S)
    finally:
        driver.stop()


def forward(seconds: float = 2.0, speed: float | None = None, **kw) -> None:
    """Straight ahead. speed 0..1 (default Config.max_speed)."""
    drive(_s.cfg.max_speed if speed is None else speed, 0.0, seconds, label="forward", **kw)


def backward(seconds: float = 2.0, speed: float | None = None, **kw) -> None:
    """Straight back. speed 0..1 (default Config.max_speed)."""
    drive(-(_s.cfg.max_speed if speed is None else speed), 0.0, seconds, label="backward", **kw)


def _side(direction: str) -> float:
    d = direction.lower()
    if d not in ("left", "right"):
        raise Refused(f"direction must be 'left' or 'right', got {direction!r}")
    return 1.0 if d == "right" else -1.0


def turn(direction: str, seconds: float = 2.0, sharp: float = TURN_SHARP, speed: float | None = None, **kw) -> None:
    """Turn while driving forward. sharp 0..1: above ~0.2 the inner wheel stalls and the car pivots."""
    _range("sharp", sharp, 0, 1)
    drive(_s.cfg.max_speed if speed is None else speed, _side(direction) * sharp, seconds,
          label=f"turn {direction}", **kw)


def spin(direction: str, seconds: float = 1.0, speed: float = 1.0, **kw) -> None:
    """Spin in place: wheels turn opposite ways. speed 0..1 of the power cap."""
    _range("speed", speed, 0, 1)
    drive(0.0, _side(direction) * speed, seconds, label=f"spin {direction}", **kw)


def stop() -> None:
    """Stop the motors now (they stay armed)."""
    with _s.lock:
        _s.driver.stop()


def bench(side: str | None = None, duty: float = 0.30) -> None:
    """Each wheel forward then reverse at `duty` (capped by max_duty). Needs arm(). Wheels up."""
    if not _s.armed:
        raise Refused("bench needs real motors: call m3th.arm() first (wheels up)")
    from scripts.bench_motors import bench as run_bench
    duty = min(duty, _s.cfg.max_duty)
    chans = {"LEFT": _s.driver._left, "RIGHT": _s.driver._right}
    if side is not None:
        _side(side)
        chans = {side.upper(): chans[side.upper()]}
    with _s.lock:
        try:
            run_bench(chans, duty)
        finally:
            _s.driver.stop()


# --- wiring check ---------------------------------------------------------

_PIN_LINE = re.compile(r"^\s*(\d+):\s+(\w+)\s+(?:(d[hl])\s+)?\w+\s*\|\s*(hi|lo|--)")


def _pinctrl(*args: str) -> str:
    try:
        return subprocess.run(["pinctrl", *args], capture_output=True, text=True, check=True).stdout
    except FileNotFoundError as e:
        raise RuntimeError("check_wiring needs pinctrl (Raspberry Pi OS)") from e


def _read(pin: int) -> tuple[str, str]:
    """(function, level) of one pin, e.g. ('op', 'hi')."""
    m = _PIN_LINE.match(_pinctrl("get", str(pin)))
    if not m:
        raise RuntimeError(f"could not read GPIO {pin} with pinctrl")
    return m.group(2), m.group(4)


def _pins(side: str) -> dict:
    c = _s.cfg
    return {n.upper(): getattr(c, f"{side}_{n}") for n in ("rpwm", "lpwm", "r_en", "l_en")}


def check_wiring(side: str = "both") -> bool:
    """Drive each motor pin high, then low, one at a time, and read it back on the Pi.

    Only one pin is ever high, so a motor can't move (enable alone brakes, PWM alone is off).
    It finds pins pulled to GND or 3.3 V (shorts, wrong header pin). It can NOT see a wire
    that is simply off: that pin reads back fine. Returns True if every pin is fine.
    """
    if _s.armed:
        raise Refused("disarm() first: check_wiring drives the pins itself")
    sides = ("left", "right") if side == "both" else (side.lower(),)
    for sd in sides:
        _side(sd)
    all_ok = True
    for sd in sides:
        pins = _pins(sd)
        busy = [f"{n} (GPIO {p})" for n, p in pins.items() if _read(p)[0] == "op"]
        if busy:
            raise RuntimeError(f"{sd} pins already outputs: {', '.join(busy)}. Is another program using the motors?")
        print(f"m3th: wiring check, {sd} board")
        try:
            for p in pins.values():
                _pinctrl("set", str(p), "op", "dl")
            for name, p in pins.items():
                _pinctrl("set", str(p), "dh")
                high = _read(p)[1]
                _pinctrl("set", str(p), "dl")
                low = _read(p)[1]
                if high == "hi" and low == "lo":
                    verdict = "ok"
                elif high == "lo":
                    verdict = "PULLED TO GND: driven high, reads low (short to ground on the wire or board)"
                elif low == "hi":
                    verdict = "PULLED TO 3.3 V: driven low, reads high (short to VCC or another pin)"
                else:
                    verdict = f"odd reading (high -> {high}, low -> {low})"
                all_ok &= verdict == "ok"
                print(f"  {name:5} GPIO {p:2}: {verdict}")
        finally:
            for p in pins.values():
                _pinctrl("set", str(p), "ip")
    print("m3th: all pins ok" if all_ok else "m3th: FAULT found, see above")
    print("      (a wire that is off reads ok too; if a board is silent and this is ok, check the wires by eye)")
    return all_ok


# --- camera ---------------------------------------------------------------

def camera():
    """The camera from Config.camera_type ('fake', 'usb', 'csi'), opened once and reused."""
    with _s.lock:
        if _s.cam is None:
            from .hardware.camera import make_camera
            _s.cam = make_camera(_s.cfg)
        return _s.cam


def snapshot(path: str | Path | None = None) -> Path:
    """Save one camera picture (default: recordings/snap-<time>.jpg). Returns the path."""
    frame = camera().read()
    if frame.image is None:
        raise RuntimeError(f"camera_type is {_s.cfg.camera_type!r}: it has no picture. "
                           "Set camera_type to 'csi' or 'usb' in otonom/config.py")
    path = Path(path) if path else RECORDINGS / f"snap-{datetime.now():%Y%m%d-%H%M%S}.jpg"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import cv2                                        # in requirements.txt; frames are BGR
        if not cv2.imwrite(str(path), frame.image):
            raise RuntimeError(f"could not write {path}")
    except ImportError:
        from PIL import Image                             # fallback: Pi OS ships python3-pil
        Image.fromarray(frame.image[..., ::-1]).save(path)   # BGR -> RGB
    print(f"m3th: saved {path}")
    return path


# --- status ---------------------------------------------------------------

def status() -> dict:
    """What m3th is doing: armed or dry run, power, last command, forced bypasses."""
    c = _s.cfg
    last = None
    if _s.last:
        label, cmd, t = _s.last
        last = f"{label} (throttle {cmd.throttle:+.2f}, steering {cmd.steering:+.2f}) at {datetime.fromtimestamp(t):%H:%M:%S}"
    return {
        "mode": "ARMED (real motors)" if _s.armed else "dry run",
        "max_duty": c.max_duty,
        "driving_power": round(c.max_speed * c.max_duty, 3),
        "max_seconds": MAX_SECONDS,
        "camera": c.camera_type,
        "last": last,
        "forced": list(_s.forced),
    }


def settings() -> Config:
    """A copy of the settings in use. Changing the copy changes nothing."""
    return dataclasses.replace(_s.cfg)


def configure(**changes) -> None:
    """Always refused: pins, invert and power limits belong in otonom/config.py."""
    raise Refused(f"{SMUG}  That's not possible here, use config.py.")
