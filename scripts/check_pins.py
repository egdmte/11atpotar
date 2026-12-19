"""Hold the control pins steady so they can be measured with a multimeter.

TURN THE MOTOR BATTERY OFF (kill switch) before running this: it drives the
signals at 100 %, so a powered motor would run at full speed.

    python3 -m scripts.check_pins --only left     # or: --only right

It ignores invert_left / invert_right on purpose: it tests the raw pins, so the first
phase is always RPWM and the second always LPWM.
"""
import argparse
import time

from otonom.config import Config
from otonom.hardware.motor_driver import BTS7960Channel
from otonom.hardware.shutdown import stop_on_signals


def main() -> None:
    parser = argparse.ArgumentParser(description="Hold signal pins on for multimeter checks.")
    parser.add_argument("--only", choices=("left", "right"), required=True)
    parser.add_argument("--hold", type=float, help="seconds per phase (default: wait for Enter)")
    args = parser.parse_args()
    side = args.only
    cfg = Config()
    pins = {n: getattr(cfg, f"{side}_{n}") for n in ("rpwm", "lpwm", "r_en", "l_en")}

    print("SIGNAL CHECK - the MOTOR BATTERY MUST BE OFF.")
    if input("Type OFF to confirm the motor battery is switched off: ").strip() != "OFF":
        print("Cancelled.")
        return

    stop_on_signals()
    ch = BTS7960Channel(pins["rpwm"], pins["lpwm"], pins["r_en"], pins["l_en"], cfg.pwm_hz)
    try:
        for speed, high, low in ((1.0, "rpwm", "lpwm"), (-1.0, "lpwm", "rpwm")):
            ch.set(speed)
            print(f"\nMeasure at the BOARD pins, against board GND:")
            for name in ("r_en", "l_en", high):
                print(f"  {name.upper():5} (GPIO {pins[name]}): expect about 3.3 V")
            print(f"  {low.upper():5} (GPIO {pins[low]}): expect about 0 V")
            print("  VCC             : expect about 3.3 V")
            if args.hold:
                print(f"Holding for {args.hold:.0f} s...")
                time.sleep(args.hold)
            else:
                input("Press Enter to continue...")
    finally:
        ch.close()
        print("All signals off. Keep the battery off until you are ready for the bench test.")


if __name__ == "__main__":
    main()
