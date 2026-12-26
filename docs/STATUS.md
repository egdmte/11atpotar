# Project status and notes (as of 2026-12-26)

**Özet (TR):** Batarya iki karta lehimlenerek bölündü; iki motor da aynı bataryayla iki yöne dönüyor
(%30 güç). Yönler ayarlandı (`invert_left = True`, `invert_right = True`). `main.py --real --drive` %40 güçle
çalıştı; araç yerde kısa bir mesafe neredeyse düz gitti. 2026-12-26: sol kart `L_EN`'i içeriden
toprağa kısa devre yapıyordu, kart değiştirildi; sol GND pin 25'e taşındı. Dönüşler (`turn_test`) çalışıyor.
Komutlar değişti: `--real` kaldırıldı, artık `main.py --drive` gerçek motorlarla sürer;
testler `main.py debug pins|bench|turn`. Sıradaki adım Pi'yi araçtan beslemek.

## 1. Where we are

**Both motors turn in both directions** at 30% power, each on its own BTS7960 board, both powered
from the 3S pack at once. The battery split (`B+` / `B-` to both boards) was soldered on 2026-12-19
and the full bench test (`bench_motors --duty 0.3`, both sides) passed the same day.

| Confirmed | Still open |
|---|---|
| Pi, code, drivers, battery and both motors work together on the shared battery | Fuse still missing: the split is soldered without one |
| Stopping or killing a script releases the pins (not `kill -9` or power loss) | Longer floor run: needs untethered Pi power (to-do 5) and more space |
| First floor run at 40 %: short distance, mostly straight, Ctrl-C stops it (2026-12-19) | Whether it pulls to one side over a longer run |
| `main.py --real --drive` at 40 %: both wheels turn forward steadily, wheels up (2026-12-19, again 2026-12-26) | |
| Turns: right, left and spin in place both ways (`turn_test --spin`, wheels up, 2026-12-26) | Turns on the floor |
| `main.py --real` runs and the car stays still, Ctrl-C exits cleanly (2026-12-19) | |
| Forward and reverse both work on each side; "FORWARD" turns both wheels forward (`invert_left = True`, `invert_right = True`, 2026-12-19; again on the new left board, 2026-12-26) | Right board pins not read back since the rewire (it runs fine) |
| All signal wires redone 2026-12-26; left pins read back correctly with `pinctrl` while `check_pins` held them | |

**Next action:** `--drive` works on the floor too (short, tethered run on 2026-12-19, mostly straight).
For longer runs, power the Pi from the car (5 V, 5 A converter, to-do 5). Until then, keep runs short,
someone holding the kill switch and the charger cable:

```
python3 main.py --drive
```

(Since 2026-12-26 `--drive` alone means real motors; it used to be `--real --drive`.)

Driving power is `max_speed` x `max_duty` = 0.8 x 0.5 = **40 %** (raised on 2026-12-19 from
0.3 x 0.4 = 12 %, which was below the ~30 % the motors need to turn). Both wheels should now turn
in `--drive`. Keep the wheels up and a hand on the kill switch: the perception stubs always say
"clear", so the car would drive straight ahead and never stop by itself.

## 2. Hardware

| Part | Notes |
|---|---|
| Computer | Raspberry Pi 5, on a wall charger that negotiates only 3 A (the official supply is 5 A) |
| Motors | 2x JGB37-520, 12 V, 900 rpm. Rear wheels driven, front wheels free (steering by speed difference) |
| Drivers | 2x BTS7960 (IBT-2), one per motor |
| Battery | 3S 18650 pack (about 11-12.6 V). **One holder slot has a weak contact**: its cell needs a non-conductive spacer behind it (spring end), taped in place. Without it the pack reads about 0.4 V and nothing moves (2026-12-19). Replace the holder when possible. No BMS known |
| Buck converter | `HW-674`, set to 5.1 V. Probably LM2596-class (about 2 A). Not in use |
| Missing | Fuse (10 A inline), working multimeter (it worked again briefly, then broke on 2026-12-26) |
| Spare | The old left BTS7960 board: **faulty**, `L_EN` shorted to GND inside. Keep it marked, don't reuse |

Both boards and motors are wired, and the battery is split to both boards (soldered splices, see [`soldering.html`](soldering.html)).

## 3. Wiring

Diagram: [`wiring.html`](wiring.html). Numbers below are **GPIO (physical header pin)**.

| Board pin | Left | Right |
|---|---|---|
| `RPWM` (forward) | GPIO 12 (pin 32) | GPIO 18 (pin 12) |
| `LPWM` (reverse) | GPIO 13 (pin 33) | GPIO 19 (pin 35) |
| `R_EN` | GPIO 5 (pin 29) | GPIO 6 (pin 31) |
| `L_EN` | GPIO 16 (pin 36) | GPIO 26 (pin 37) |
| `VCC` | 3.3 V (pin 1 or 17) | 3.3 V (pin 1 or 17) |
| `GND` | GND (pin 25) | GND (pin 39) |

Power: battery `+` (through fuse and kill switch) to `B+`, battery `-` to `B-`, motor to `M+` / `M-`.
To power both boards, split `+` after the kill switch and chain `-` from board 1 to board 2.

### Wiring the second (left) board

The code already drives it (`left_*` pins in `otonom/config.py`); only the wires are missing.
The pins were checked on the Pi on 2026-12-19: none is claimed by an overlay or another device.

| Left board pin | Pi physical pin | GPIO | Neighbours on the header |
|---|---|---|---|
| `RPWM` | **32** | 12 | inner row, next to pin 34 (GND, unused) |
| `LPWM` | **33** | 13 | outer row, between 31 (right `R_EN`) and 35 (right `LPWM`) |
| `R_EN` | **29** | 5 | outer row, above 31 (right `R_EN`) |
| `L_EN` | **36** | 16 | inner row, next to 34 (GND, unused) |
| `VCC` | **17** (3.3 V) | - | pin 1 stays with the right board |
| `GND` | **25** | - | Moved from 34 on 2026-12-26: a GND jumper on 34 that slips off can touch pin 36 (`L_EN`). Keep GND wires away from signal pins |
| `R_IS`, `L_IS` | not connected | - | |

Pins 29 to 37 are crowded and shared with the right board (31, 35, 37): count from pin 1 and check
each wire twice. On 2026-12-12 a wire one pin off (on pin 14, a GND) cost a whole session.

Steps, with supervision and the motor battery **off**:

1. Wire the six signal pins above. Leave `B+` / `B-` / `M+` / `M-` for later.
2. `python3 main.py debug pins --only left`, measure at the board against board GND.
3. Battery off: connect `B+` / `B-` (thick wire, after the fuse and kill switch) and the left motor to `M+` / `M-`.
4. Wheels up, battery on: `python3 main.py debug bench --only left --duty 0.3`.
5. If "FORWARD" turns the left wheel backwards, set `invert_left = True` in `otonom/config.py`
   (or swap `M+` / `M-`), then run step 4 again.
6. Both wheels: `python3 main.py debug bench --duty 0.3`.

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
| `main.py` | Entry point: `--drive`, `--dry-run`, and `debug pins / bench / turn` (the hardware checks in `scripts/`) | Working; command line tested |
| `otonom/config.py` | All settings and pin numbers. Values, history and plans: [`CONFIG.md`](CONFIG.md) | `max_speed = 0.8`, `max_duty = 0.5` (40 % driving power) |
| `otonom/types.py` | Data passed between stages | Done |
| `otonom/hardware/camera.py` | `fake` / `usb` / `csi` switch | Not tested with a real camera; `usb` needs OpenCV |
| `otonom/hardware/motor_driver.py` | Dry-run and BTS7960 drivers, left/right mixing, watchdog | Tested on mock pins |
| `otonom/hardware/shutdown.py` | Makes `kill` run the motor cleanup | Tested |
| `otonom/perception/` | Lane and obstacle detection | **Stubs**, always "clear" |
| `otonom/planning/planner.py` | Stop or drive | Stops unless driving is enabled |
| `otonom/control/` | Steering PID | Untuned |
| `otonom/m3th.py` | Easy helper: `arm`, `drive`, `forward`, `turn`, `spin`, `stop`, `bench`, `check_wiring`, `camera`, `snapshot`, `status`. Dry run until `arm()`; over-limit calls refused unless `force=True, reason=...` (logged to `logs/m3th.log`) | Tested on mock pins; `check_wiring` run on the car (all ok, 2026-12-26); driving through it not tried on the car yet |

### Commands

| Command | What it does |
|---|---|
| `python3 main.py` | Dry run, only logs, car stopped |
| `python3 main.py --drive` | **Real motors and driving.** Wheels up |
| `python3 main.py --drive --dry-run` | Driving, but commands only logged (no hardware) |
| `python3 main.py debug wiring [--only left]` | Drives each motor pin high and low, one at a time, and reads it back. Finds shorts to GND / 3.3 V (like the `L_EN` fault). Motors can't move. Can't see a wire that is simply off |
| `python3 main.py debug pins --only right [--hold 15]` | Holds signals for a multimeter. **Motor battery off** |
| `python3 main.py debug bench --only right --duty 0.3` | Forward then reverse (default 35 %), capped by `max_duty`. `--reverse-only` also exists |
| `python3 main.py debug turn --spin` | Right turn, left turn, then spin both ways, through the real driver (mixing, cap, watchdog). Wheels up. `--steering` sets how sharp; above ~0.2 the inner wheel drops below 30 % and stops |
| `python3 -m scripts.ramp_test --only right` | Forward only, 50 to 100%. **Ignores the safety cap**, so it is kept out of `main.py debug` on purpose |
| `pinctrl get 5,12,13,16` | Reads the left pins on the Pi while `debug pins` holds them. `dh ... \| lo` = driven high but pulled low: a short to GND |

From Python: `from otonom import m3th`, then e.g. `m3th.arm(); m3th.turn("right", 1.5)`.
See the top of `otonom/m3th.py`.

`main.py --help` and `main.py debug <tool> --help` list every option. The old
`python3 -m scripts.check_pins` / `bench_motors` / `turn_test` forms still work. `--real` is gone.

## 6. What went wrong, and what we learned

| Symptom | What we found |
|---|---|
| L298N considered | Kept BTS7960 |
| 2S pack, nothing moved | About 7.4 V with 15% power is too weak |
| Holder powered nothing | It had short-circuited after soldering. Replaced with 3S |
| `R_EN` 1.4 V, `RPWM` 0 V on first setup | Bad jumper wires and a disconnected `RPWM` |
| Pi low-voltage warning | One event logged; 3 A charger |
| Whine, no movement | Turned after swapping boards, with `RPWM` on the right pin (it had been on pin 14, a ground pin) and the loose cell reseated. Exact cause not isolated |
| Odd voltage readings (0.45 V, 12 V on both motor terminals) | **Unreliable**: loose cell, then the multimeter broke |
| Jumper wires slipped off the header too easily | Replaced the whole set with new, tighter jumpers before the 2026-12-19 session. Old loose jumpers likely caused some of the early odd readings |
| Left motor silent, battery fine, right motor fine (2026-12-26) | `pinctrl` showed GPIO 16 (`L_EN`) **driven high but reading low**. Pi pin fine (high with nothing on it), jumper fine (high with its board end loose): the **left board shorted `L_EN` to GND inside**. With `L_EN` low the board never switches on, so no sound. Board replaced, works. The left GND jumper had also come off pin 34; GND moved to pin 25 |
| Both motors stopped mid-session, 12 V measured, then 0.4 V (2026-12-19) | One cell not pressed into its contact. Fixed with a non-conductive spacer. Note the 0.45 V of 2026-12-12 was probably the same slot |

The ramp test drives forward only, so its "no movement" says nothing about the battery.
"Forward" follows `invert_<side>`: with `invert_right = True` the right side uses `LPWM`.
`check_pins` ignores the invert flags and always tests `RPWM` first, then `LPWM`.

## 7. To do

1. ~~Turn one motor~~ done. `invert_right` set to `True`; confirm on the car.
2. Get a fuse and a multimeter.
3. ~~Wire the second board and motor~~ done 2026-12-19: signal wires, battery split soldered, both wheels turn.
4. ~~Run `main.py --real`, then `--real --drive` with the wheels up~~ done 2026-12-19, both wheels
   forward at 40 %. Before each session, check the spacer cell doesn't move and nothing gets warm.
5. Fix Pi power for untethered driving (5 V, 5 A converter).
6. ~~Install pytest and run the whole suite~~ done 2026-12-26: all 30 tests pass, `test_camera.py` included.
   pytest is still not installed on the Pi itself (it ran from a temporary venv): see README setup.
7. Lane detection, then obstacle detection.
8. ~~Make the first git commit~~ done.
9. Web config tool to replace `dymtal.avartech.net` (separate session). Requirements in [`CONFIG.md`](CONFIG.md) section 5.
