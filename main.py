"""Entry point.

    python3 main.py                      dry run: commands are only logged, car stopped
    python3 main.py --drive              REAL motors AND driving (wheels off the ground first!)
    python3 main.py --drive --dry-run    driving, but commands are only logged (no hardware)

Hardware checks (pins, bench and turn ask for confirmation first):

    python3 main.py debug wiring              read back every motor pin, finds shorts. Motors can't move
    python3 main.py debug pins --only left    hold the signal pins for a meter. Motor battery OFF
    python3 main.py debug bench               each wheel forward then reverse. Wheels up
    python3 main.py debug turn --spin         right / left turns and spins. Wheels up

scripts/ramp_test.py ignores the power cap, so it is left out of here on purpose.
"""
import argparse
import logging

from scripts import bench_motors, check_pins, check_wiring, turn_test

DEBUG_TOOLS = {
    "wiring": check_wiring,
    "pins": check_pins,
    "bench": bench_motors,
    "turn": turn_test,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the car, or a hardware check (debug).")
    parser.add_argument("--drive", action="store_true",
                        help="drive with the REAL motors (add --dry-run to only log the commands)")
    parser.add_argument("--dry-run", action="store_true",
                        help="with --drive: only log the commands, never touch the motors")
    sub = parser.add_subparsers(dest="command", metavar="debug")
    debug = sub.add_parser("debug", help="hardware checks: wiring, pins, bench, turn")
    tools = debug.add_subparsers(dest="tool", metavar="TOOL", required=True)
    for name, module in DEBUG_TOOLS.items():
        p = tools.add_parser(name, help=module.DESCRIPTION, description=module.DESCRIPTION)
        module.add_args(p)
        p.set_defaults(cli=module.cli, tool_parser=p)
    return parser


def drive_flags(args: argparse.Namespace) -> dict:
    """Config overrides for a car run. Real motors only with --drive and without --dry-run."""
    return {"dry_run": args.dry_run or not args.drive, "enable_driving": args.drive}


def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "debug":
        if args.drive or args.dry_run:
            parser.error("--drive / --dry-run don't apply to debug tools")
        args.cli(args, args.tool_parser)
        return
    if args.dry_run and not args.drive:
        parser.error("--dry-run only makes sense with --drive (plain main.py is already a dry run)")

    from otonom.car import Car
    from otonom.config import Config
    logging.basicConfig(level=logging.INFO)
    Car(Config(**drive_flags(args))).run()


if __name__ == "__main__":
    main()
