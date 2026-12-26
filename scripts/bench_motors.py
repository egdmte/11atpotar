"""Bench test: spin each wheel on its own, forward then reverse, at low power.

Run from the project folder, with the car LIFTED so the wheels spin freely:

    python3 main.py debug bench                # both wheels
    python3 main.py debug bench --only left    # only one motor wired (or: --only right)
    (python3 -m scripts.bench_motors also works)

For each wheel, check:
  - Is it the wheel the script named (left / right)?   If not, swap the wiring or the pins in Config.
  - Does "FORWARD" turn the wheel forward?             If not, flip invert_left / invert_right in Config.
Press Ctrl-C at any time to stop. The motors are always stopped on exit.
"""
import argparse
import time

from otonom.config import Config
from otonom.hardware.motor_driver import BTS7960Channel
from otonom.hardware.shutdown import stop_on_signals

TEST_DUTY = 0.35     # 35 % power by default; always capped by Config.max_duty
SPIN_SECONDS = 1.5
PAUSE_SECONDS = 1.0


def bench(channels: dict, duty: float = TEST_DUTY, spin_s: float = SPIN_SECONDS, pause_s: float = PAUSE_SECONDS,
          directions: tuple = ("FORWARD", "REVERSE")) -> None:
    """Spin each channel forward then reverse, one at a time."""
    for name, ch in channels.items():
        for label in directions:
            speed = duty if label == "FORWARD" else -duty     # FORWARD = car forward; invert_<side> picks RPWM or LPWM
            print(f"  {name} wheel: {label} ...")
            ch.set(speed)
            time.sleep(spin_s)
            ch.stop()
            time.sleep(pause_s)


DESCRIPTION = "Spin the motors one at a time at low power. Wheels up."


def add_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--only", choices=("left", "right"), help="test just one motor")
    parser.add_argument("--duty", type=float, default=TEST_DUTY,
                        help="motor power 0..1 (limited by Config.max_duty)")
    parser.add_argument("--reverse-only", action="store_true", help="drive only in reverse (LPWM, or RPWM if inverted)")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    add_args(parser)
    cli(parser.parse_args(argv), parser)


def cli(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not 0 < args.duty <= 1:
        parser.error("--duty must be above 0 and at most 1")
    sides = [args.only] if args.only else ["left", "right"]

    cfg = Config(dry_run=False)
    duty = min(args.duty, cfg.max_duty)
    print("MOTOR BENCH TEST")
    print(f"- Testing: {', '.join(sides)}. Each wheel spins {'in reverse only' if args.reverse_only else 'forward then reverse'} at {duty:.0%} power for {SPIN_SECONDS}s.")
    print("- The car must be lifted so no wheel touches the ground.")
    print("- Keep your hand on the kill switch. Ctrl-C stops everything.")
    if input("Type YES to start: ").strip().upper() != "YES":   # yes / Yes / YES all accepted
        print("Cancelled. Nothing was powered.")
        return

    stop_on_signals()

    channels = {
        side.upper(): BTS7960Channel(
            getattr(cfg, f"{side}_rpwm"), getattr(cfg, f"{side}_lpwm"), getattr(cfg, f"{side}_r_en"), getattr(cfg, f"{side}_l_en"),
            cfg.pwm_hz, getattr(cfg, f"invert_{side}"),
        )
        for side in sides
    }
    try:
        bench(channels, duty, directions=("REVERSE",) if args.reverse_only else ("FORWARD", "REVERSE"))
        print("Done.")
    except KeyboardInterrupt:
        print("\nInterrupted.")
    finally:
        for ch in channels.values():
            ch.close()


if __name__ == "__main__":
    main()
