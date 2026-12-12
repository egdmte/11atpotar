"""Entry point.

    python main.py                  dry run: commands are only logged
    python main.py --real           real motor driver, but the car still will NOT move
    python main.py --real --drive   real motors AND driving enabled (wheels off the ground first!)
"""
import argparse
import logging

from otonom.car import Car
from otonom.config import Config

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true", help="use the real motor driver (dry_run=False)")
    parser.add_argument("--drive", action="store_true", help="let the planner actually drive")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    cfg = Config(dry_run=not args.real, enable_driving=args.drive)
    Car(cfg).run()
