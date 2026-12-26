# Config record

Every setting lives in `otonom/config.py` (`Config` dataclass). This file records what each value is,
why it has that value, how it changed, and what is planned. It is also the input for the planned web
config tool (see section 5), which replaces the old tool at `dymtal.avartech.net`.

Keep it up to date: when a value in `config.py` changes, add a line to section 2.

## 1. Current values (2026-12-19, commit `d5ec3e2`)

| Setting | Value | Unit / range | Set by | Why this value |
|---|---|---|---|---|
| `loop_hz` | 20.0 | Hz | file | Control loop rate |
| `dry_run` | True | bool | **`main.py --drive`** sets False (unless `--dry-run`) | Safe default: motors untouched |
| `enable_driving` | False | bool | **`main.py --drive`** sets True | Safe default: planner always says STOP |
| `camera_type` | `"fake"` | `fake` / `usb` / `csi` | file | No real camera tested yet |
| `camera_index` | 0 | int | file | For `usb` |
| `frame_width` | 640 | px | file | |
| `frame_height` | 480 | px | file | |
| `max_speed` | 0.8 | 0..1 | file | Planner's target throttle. x `max_duty` = driving power (40 %) |
| `safe_distance_m` | 0.5 | m | file | Obstacle stop distance (detector is a stub) |
| `steering_pid` | (0.8, 0.0, 0.1) | Kp, Ki, Kd | file | **Untuned** |
| `left_rpwm` | 12 | BCM GPIO (pin 32) | file | Hardware-PWM capable pin |
| `left_lpwm` | 13 | BCM GPIO (pin 33) | file | Hardware-PWM capable pin |
| `left_r_en` | 5 | BCM GPIO (pin 29) | file | |
| `left_l_en` | 16 | BCM GPIO (pin 36) | file | |
| `right_rpwm` | 18 | BCM GPIO (pin 12) | file | Hardware-PWM capable pin |
| `right_lpwm` | 19 | BCM GPIO (pin 35) | file | Hardware-PWM capable pin |
| `right_r_en` | 6 | BCM GPIO (pin 31) | file | |
| `right_l_en` | 26 | BCM GPIO (pin 37) | file | |
| `invert_left` | True | bool | file | Left wheel ran backwards on "FORWARD" |
| `invert_right` | True | bool | file | Right wheel ran backwards on "FORWARD" |
| `pwm_hz` | 1000 | Hz | file | lgpio software PWM prefers low; BTS7960 allows ~25 kHz |
| `max_duty` | 0.5 | 0..1 | file | Hard cap on motor power. Raise in 0.1 steps |
| `steering_gain` | 1.0 | | file | Left/right difference when steering |
| `command_timeout_s` | 0.5 | s | file | Watchdog: no command this long, motors stop |

Values tested on the car: motors need about **30 %** power to turn (bench, 3S pack). Driving power
`max_speed` x `max_duty` must be above that or `--drive` does nothing.

## 2. Change history

| Date | Commit | Setting | Old | New | Reason |
|---|---|---|---|---|---|
| 2026-12-12 | `c444531` | (all) | - | see above | Initial scaffold. `max_speed` 0.3, `max_duty` 0.4, both inverts False |
| 2026-12-12 | `8d34bd3` | `invert_right` | False | True | Right wheel turned backwards |
| 2026-12-19 | `0c500cb` | `invert_left` | False | True | Left wheel turned backwards after wiring it |
| 2026-12-19 | `0c500cb` | `max_speed` | 0.3 | 0.8 | Driving power was 12 %, below the ~30 % needed; `--drive` didn't move |
| 2026-12-19 | `0c500cb` | `max_duty` | 0.4 | 0.5 | Same; driving power now 40 %. First floor run, mostly straight |

## 3. Planned and future settings

Not in `config.py` yet. Values are open unless stated.

| Setting (working name) | When | Notes |
|---|---|---|
| `max_duty` 0.6, 0.7 ... | After the fuse is fitted | Raise in 0.1 steps, wheels up first |
| `camera_type = "csi"` (or `usb`) | When the real camera is tested | `usb` needs OpenCV |
| Lane detection: frame / region of interest (crop) | With lane detection | Must be editable **together** with the perspective (see 5) |
| Lane detection: perspective transform (source and destination points) | With lane detection | Depends on frame size and camera mount |
| Lane detection: thresholds (colour / edge) | With lane detection | |
| `steering_pid` tuned values | After lane detection works | |
| Left/right trim (per-wheel speed correction) | If the car pulls to one side on longer runs | Not needed after the first short run |
| `pwm_hz` higher | If switching to hardware PWM | Pins 12/13/18/19 already support it |

## 4. Hardware facts the config depends on

| Fact | Affects |
|---|---|
| 2x BTS7960, wired as in [`wiring.html`](wiring.html) | All `*_rpwm`, `*_lpwm`, `*_en` pins |
| Motors need ~30 % power to turn | `max_speed` x `max_duty` |
| No fuse yet | Don't raise `max_duty` much |
| Battery has a weak holder slot (spacer needed) | A dead pack looks like a config fault: check it first |

## 5. Requirements for the web config tool

Lessons from the old tool (`dymtal.avartech.net`), which was too protective:

- It refused a perspective change because the frame was wrong, then refused the frame change because
  the perspective was wrong. Nothing could be fixed.
- Editing the JSON by hand was rejected because the file carried a SHA-256 check.

So the new tool should:

1. **Warn, don't block.** Show a validation problem next to the field, but let the user save anyway.
   Only true hardware dangers (for example a pin used twice, or `max_duty` above 1) may need a
   confirmation, never a hard lock.
2. **Save related settings together.** Frame and perspective (and any other pair that depends on
   each other) are changed and validated as one save, not one field at a time.
3. **Accept hand edits.** The file on disk is the source of truth. No hash or signature that rejects
   a file a person edited. If the file is broken, say exactly which line and why, and still open
   the rest.
4. **Keep history.** Each save records date, old value, new value and a reason, like section 2 here,
   so a bad change can be undone.
5. **Show units and the safe range** next to each field, from section 1.
6. **CLI flags still win.** `--drive` (and `--dry-run`) stay command-line only, so a saved config can never
   start the motors by itself.
