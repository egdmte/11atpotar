# Project status and notes (as of 2026-12-12)

**Özet (TR):** Yazılım iskeleti hazır, ancak araç henüz düzgün bir testte hareket etmedi. Sorunlar donanım
tarafında: yanlış pinler, gevşek jumper kabloları ve gevşek pil. Sıradaki adım tek motoru döndürmek.

## 1. Where we are

The code is scaffolded and the motor driver is written. **No motor has yet turned in a proper test.**
It did move once, by accident, during a signal check on the first setup.

| Working / confirmed | Not yet proven |
|---|---|
| The Pi drives the intended GPIOs at the intended levels | `RPWM` reading 3.3 V on the right board since it was moved to the correct pin |
| Stopping or killing a script releases the pins (not `kill -9` or power loss) | Whether either BTS7960 board is faulty |
| Right board: `VCC`, `R_EN`, `L_EN`, `LPWM` read correctly | Whether the battery holds up under load with the cells secured |
| First setup moved once, so Pi, board and motor can work together | Wheel direction and steering |

**Next action:** run the right motor at 30% with the wheel lifted:

```
python3 -m scripts.bench_motors --only right --duty 0.3
```

## 2. Hardware

| Part | Notes |
|---|---|
| Computer | Raspberry Pi 5, on a wall charger that negotiates only 3 A (the official supply is 5 A) |
| Motors | 2x JGB37-520, 12 V, 900 rpm. Rear wheels driven, front wheels free (steering by speed difference) |
| Drivers | 2x BTS7960 (IBT-2), one per motor |
| Battery | 3S 18650 pack (about 11-12.6 V). One cell was loose on 2026-12-12 |
| Buck converter | `HW-674`, set to 5.1 V. Probably LM2596-class (about 2 A). Not in use |
| Missing | Fuse (10 A inline), working multimeter |

Only one motor is wired at the moment (right side). The second one is to be connected later, with supervision.

## 3. Wiring

Diagram: [`wiring.html`](wiring.html). Numbers below are **GPIO (physical header pin)**.

| Board pin | Left | Right |
|---|---|---|
| `RPWM` (forward) | GPIO 12 (pin 32) | GPIO 18 (pin 12) |
| `LPWM` (reverse) | GPIO 13 (pin 33) | GPIO 19 (pin 35) |
| `R_EN` | GPIO 5 (pin 29) | GPIO 6 (pin 31) |
| `L_EN` | GPIO 16 (pin 36) | GPIO 26 (pin 37) |
| `VCC` | 3.3 V (pin 1 or 17) | 3.3 V (pin 1 or 17) |
| `GND` | any Pi GND | any Pi GND |

Power: battery `+` (through fuse and kill switch) to `B+`, battery `-` to `B-`, motor to `M+` / `M-`.
To power both boards, split `+` after the kill switch and chain `-` from board 1 to board 2.

## 4. Safety rules

- Wheels off the ground for every test.
- Without a fuse: connect the battery only while testing, and stay next to it.
- Never connect battery `+` to any Pi pin.
- `B+` / `B-` / `M+` / `M-` need thick wire, not jumper wires.
- Never short the battery leads. Do not fix loose cells with foil or wire.
- A holder that has short-circuited gets replaced, not repaired.
- The software cannot protect against a frozen Pi or a power cut. The kill switch does.

## 5. Software

Pipeline: `Camera -> Perception -> Planner -> Controller -> MotorDriver`, wired in `otonom/car.py`.

| File | What it does | State |
|---|---|---|
| `main.py` | Entry point, `--real` and `--drive` flags | Working in dry run |
| `otonom/config.py` | All settings and pin numbers | `max_duty = 0.4` |
| `otonom/types.py` | Data passed between stages | Done |
| `otonom/hardware/camera.py` | `fake` / `usb` / `csi` switch | Not tested with a real camera; `usb` needs OpenCV |
| `otonom/hardware/motor_driver.py` | Dry-run and BTS7960 drivers, left/right mixing, watchdog | Tested on mock pins |
| `otonom/hardware/shutdown.py` | Makes `kill` run the motor cleanup | Tested |
| `otonom/perception/` | Lane and obstacle detection | **Stubs**, always "clear" |
| `otonom/planning/planner.py` | Stop or drive | Stops unless driving is enabled |
| `otonom/control/` | Steering PID | Untuned |

### Commands

| Command | What it does |
|---|---|
| `python3 main.py` | Dry run, only logs |
| `python3 main.py --real` | Real driver, car stays still |
| `python3 main.py --real --drive` | Real motors and driving. Wheels up |
| `python3 -m scripts.bench_motors --only right --duty 0.3` | Forward then reverse, capped by `max_duty`. `--reverse-only` also exists |
| `python3 -m scripts.check_pins --only right` | Holds signals for a multimeter. **Motor battery off** |
| `python3 -m scripts.ramp_test --only right` | Forward only, 50 to 100%. **Ignores the safety cap** |

## 6. What went wrong, and what we learned

| Symptom | What we found |
|---|---|
| L298N considered | Kept BTS7960 |
| 2S pack, nothing moved | About 7.4 V with 15% power is too weak |
| Holder powered nothing | It had short-circuited after soldering. Replaced with 3S |
| `R_EN` 1.4 V, `RPWM` 0 V on first setup | Bad jumper wires and a disconnected `RPWM` |
| Pi low-voltage warning | One event logged; 3 A charger |
| Whine, no movement | Not fully explained. `RPWM` was on the wrong pin and a cell was loose |
| Odd voltage readings (0.45 V, 12 V on both motor terminals) | **Unreliable**: loose cell, then the multimeter broke |

The ramp test drives forward only, so its "no movement" says nothing about the battery.

## 7. To do

1. Turn one motor; set `invert_right` if it spins the wrong way.
2. Get a fuse and a multimeter.
3. Wire the second board and motor, with supervision.
4. Run `main.py --real`, then `--real --drive` with the wheels up.
5. Fix Pi power for untethered driving (5 V, 5 A converter).
6. Install pytest and run the whole suite. `tests/test_camera.py` has never run.
7. Lane detection, then obstacle detection.
8. Make the first git commit (there are **none yet**):

```
git config user.name "Your Name"
git config user.email "you@example.com"
git add -A && git commit -m "Scaffold, BTS7960 driver, bench tests"
```
