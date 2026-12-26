"""Automatic wiring check: drive each motor pin high and low and read it back on the Pi.

    python3 main.py debug wiring                # both boards
    python3 main.py debug wiring --only left

Only one pin is high at a time, so the motors can't move. Finds pins shorted to GND or
3.3 V (like the left L_EN short of 2026-12-26). A wire that is simply off reads fine.
"""
import argparse
import sys

from otonom import m3th

DESCRIPTION = "Read back every motor pin to find shorts. Motors can't move."


def add_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--only", choices=("left", "right"), help="check one board (default: both)")


def cli(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not m3th.check_wiring(args.only or "both"):
        sys.exit(1)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    add_args(parser)
    cli(parser.parse_args(argv), parser)


if __name__ == "__main__":
    main()
