# otonom_arac_2026

Current state, wiring and open items: [`docs/STATUS.md`](docs/STATUS.md).
Config values, their history and plans: [`docs/CONFIG.md`](docs/CONFIG.md).

Pipeline: `Camera -> Perception -> Planner -> Controller -> MotorDriver` (wired in `otonom/car.py`).

| Area | File | Status |
|---|---|---|
| Config | `otonom/config.py` | tune values |
| Camera | `otonom/hardware/camera.py` | fake/usb/csi switch via `Config.camera_type` (usb needs opencv) |
| Motors | `otonom/hardware/motor_driver.py` | `RealMotorDriver` for 2x BTS7960 written, tested on mock pins; both motors turn both ways on real hardware (shared battery, 2026-12-19) |
| Lanes | `otonom/perception/lane_detector.py` | TODO |
| Obstacles | `otonom/perception/obstacle_detector.py` | TODO |
| Planning | `otonom/planning/planner.py` | basic stub |
| Control | `otonom/control/controller.py`, `pid.py` | basic stub, tune PID |

Run:
- `python3 main.py` - dry run, commands are only logged, car stopped
- `python3 main.py --drive` - **real motors and driving** (wheels off the ground!)
- `python3 main.py --drive --dry-run` - driving, commands only logged
- `python3 main.py debug wiring` - read back every motor pin to find shorts (motors can't move)
- `python3 main.py debug pins --only left` - hold the signal pins for a meter (motor battery off)
- `python3 main.py debug bench` - spin each wheel alone at 35% power by default, capped by `max_duty` (wheels up)
- `python3 main.py debug turn --spin` - right/left turns and spins (wheels up)

From Python, with safety checks (dry run until `arm()`):

```python
from otonom import m3th
m3th.check_wiring()        # finds shorted pins
m3th.arm()                 # real motors from here on - wheels up
m3th.forward(2)            # drives 2 s, then stops by itself
m3th.turn("right", 1.5)
m3th.spin("left", 1)
print(m3th.status())
```

Calls over the limits (e.g. more than 5 s) raise `m3th.Refused`; add `force=True, reason="..."`
to go ahead, and it is logged to `logs/m3th.log`. Settings can't be changed from m3th.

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
