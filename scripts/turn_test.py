"""Turn test: drive the car through right and left turns, through the real driver.

Run from the project folder, wheels off the ground first:

    python3 main.py debug turn                    # right turn, then left turn
    python3 main.py debug turn --spin             # also spin in place, right then left
    python3 main.py debug turn --steering 0.3     # sharper turns
    (python3 -m scripts.turn_test also works)

Commands go through RealMotorDriver, the same path as main.py --drive: left/right mixing,
the max_duty cap and the watchdog all apply. steering > 0 turns right (left wheel faster).

For each phase, check:
  - RIGHT turn: the LEFT wheel turns faster than the right one (both forward).
  - LEFT turn:  the RIGHT wheel turns faster than the left one.
  - SPIN:       the wheels turn in opposite directions.
A wheel below about 30 % power may not turn at all (the motors need ~30 % to start).
"""
import argparse
import time

from otonom.config import Config
from otonom.hardware.motor_driver import mix
from otonom.types import Command

THROTTLE = 0.8       # same as Config.max_speed: what --drive uses
STEERING = 0.15      # inner wheel 32 %, outer 48 %: both just above the ~30 % start power
SECONDS = 2.0
PAUSE_SECONDS = 1.0
TICK_S = 0.05        # resend the command well inside command_timeout_s
START_POWER = 0.30   # motors need about this much to turn


def phases(throttle: float, steering: float, spin: bool) -> list[tuple[str, Command]]:
    out = [("RIGHT turn", Command(throttle, steering)), ("LEFT turn", Command(throttle, -steering))]
    if spin:
        out += [("SPIN right", Command(0.0, 1.0)), ("SPIN left", Command(0.0, -1.0))]
    return out


def wheel_power(cmd: Command, cfg: Config) -> tuple[float, float]:
    """Power each wheel gets (-1..1, after mixing and the max_duty cap)."""
    left, right = mix(cmd.throttle, cmd.steering, cfg.steering_gain)
    return left * cfg.max_duty, right * cfg.max_duty


def run(driver, plan, cfg: Config, seconds: float = SECONDS, pause_s: float = PAUSE_SECONDS,
        tick_s: float = TICK_S) -> None:
    """Hold each command for `seconds`, stop in between, always end stopped."""
    try:
        for label, cmd in plan:
            left, right = wheel_power(cmd, cfg)
            print(f"  {label:10}: left {left:+.0%}, right {right:+.0%}")
            for name, p in (("left", left), ("right", right)):
                if 0 < abs(p) < START_POWER:
                    print(f"              ({name} below {START_POWER:.0%}: it may not turn)")
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                driver.apply(cmd)
                time.sleep(tick_s)
            driver.stop()
            time.sleep(pause_s)
    finally:
        driver.stop()


DESCRIPTION = "Drive right and left turns through the real driver. Wheels up."


def add_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--throttle", type=float, default=THROTTLE, help="forward speed 0..1 (x max_duty)")
    parser.add_argument("--steering", type=float, default=STEERING, help="turn strength 0..1")
    parser.add_argument("--seconds", type=float, default=SECONDS, help="seconds per phase")
    parser.add_argument("--spin", action="store_true", help="also spin in place, right then left")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    add_args(parser)
    cli(parser.parse_args(argv), parser)


def cli(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not 0 <= args.throttle <= 1:
        parser.error("--throttle must be 0..1")
    if not 0 < args.steering <= 1:
        parser.error("--steering must be above 0 and at most 1")
    if not 0 < args.seconds <= 10:
        parser.error("--seconds must be above 0 and at most 10")

    cfg = Config(dry_run=False)
    plan = phases(args.throttle, args.steering, args.spin)
    print("TURN TEST")
    print(f"- Phases: {', '.join(label for label, _ in plan)}, {args.seconds:.1f} s each. Power capped at {cfg.max_duty:.0%}.")
    print("- The car must be lifted so no wheel touches the ground.")
    print("- Keep your hand on the kill switch. Ctrl-C stops everything.")
    if input("Type YES to start: ").strip().upper() != "YES":
        print("Cancelled. Nothing was powered.")
        return

    from otonom.hardware.motor_driver import RealMotorDriver
    from otonom.hardware.shutdown import stop_on_signals
    stop_on_signals()
    driver = RealMotorDriver(cfg)
    try:
        run(driver, plan, cfg, args.seconds)
        print("Done.")
    except KeyboardInterrupt:
        print("\nInterrupted.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
