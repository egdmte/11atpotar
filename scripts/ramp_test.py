"""Step the power up on ONE motor to find where it starts turning.

    python3 -m scripts.ramp_test --only right      # wheels off the ground!

This deliberately ignores Config.max_duty, so it can go up to 100 %.
"Forward" means car-forward: it honours invert_<side>, so with invert_right = True
the right side is driven through LPWM, not RPWM.
"""
import argparse
import time

from otonom.config import Config
from otonom.hardware.motor_driver import BTS7960Channel
from otonom.hardware.shutdown import stop_on_signals

STEPS = (0.5, 0.6, 0.8, 1.0)
SPIN_SECONDS = 1.5
PAUSE_SECONDS = 2.0


def ramp(channel, steps=STEPS, spin_s=SPIN_SECONDS, pause_s=PAUSE_SECONDS) -> None:
    """Forward only, one burst per step, stopped in between."""
    for duty in steps:
        print(f"  {duty:.0%} ...")
        channel.set(duty)
        time.sleep(spin_s)
        channel.stop()
        time.sleep(pause_s)


def main() -> None:
    parser = argparse.ArgumentParser(description="Find the power at which a motor starts turning.")
    parser.add_argument("--only", choices=("left", "right"), required=True)
    side = parser.parse_args().only
    cfg = Config()
    print(f"RAMP TEST ({side}): {', '.join(f'{d:.0%}' for d in STEPS)}. Wheels must be off the ground.")
    if input("Type YES to start: ").strip() != "YES":
        print("Cancelled. Nothing was powered.")
        return

    stop_on_signals()
    ch = BTS7960Channel(
        getattr(cfg, f"{side}_rpwm"), getattr(cfg, f"{side}_lpwm"),
        getattr(cfg, f"{side}_r_en"), getattr(cfg, f"{side}_l_en"),
        cfg.pwm_hz, getattr(cfg, f"invert_{side}"),
    )
    try:
        ramp(ch)
        print("Done.")
    finally:
        ch.close()


if __name__ == "__main__":
    main()
