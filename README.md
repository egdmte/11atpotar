# otonom_arac_2026

Current state, wiring and open items: [`docs/STATUS.md`](docs/STATUS.md).

Pipeline: `Camera -> Perception -> Planner -> Controller -> MotorDriver` (wired in `otonom/car.py`).

| Area | File | Status |
|---|---|---|
| Config | `otonom/config.py` | tune values |
| Camera | `otonom/hardware/camera.py` | fake/usb/csi switch via `Config.camera_type` (usb needs opencv) |
| Motors | `otonom/hardware/motor_driver.py` | `RealMotorDriver` for 2x BTS7960 written, tested on mock pins; right motor turns both ways on real hardware; left not wired yet |
| Lanes | `otonom/perception/lane_detector.py` | TODO |
| Obstacles | `otonom/perception/obstacle_detector.py` | TODO |
| Planning | `otonom/planning/planner.py` | basic stub |
| Control | `otonom/control/controller.py`, `pid.py` | basic stub, tune PID |

Run:
- `python main.py` - dry run, commands are only logged
- `python -m scripts.bench_motors` - spin each wheel alone at 15% power by default (wheels off the ground!)
- `python main.py --real` - real motor driver, but the car still stays still
- `python main.py --real --drive` - real motors and driving enabled

Test: `python -m pytest`

## Setup on the Raspberry Pi

Some libraries come from the system (apt), not pip. They are already on Raspberry Pi OS,
or install with: `sudo apt install python3-picamera2 python3-gpiozero python3-lgpio`

```
python3 -m venv --system-site-packages .venv   # keeps access to the apt packages
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
```
