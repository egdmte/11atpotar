"""Make "kill" behave like Ctrl-C, so cleanup code runs and the motors stop.

By default SIGTERM/SIGHUP (task stopped, `kill`, `timeout`, closed terminal)
end Python without running `finally` blocks, which can leave the GPIO pins on.
This cannot help with `kill -9`, a crash of the whole Pi or power problems:
only a physical kill switch covers those.
"""
import signal

_SIGNALS = (signal.SIGTERM, signal.SIGHUP)


def _exit(signum, frame):
    for s in _SIGNALS:
        signal.signal(s, signal.SIG_IGN)   # don't let a second signal cut cleanup short
    raise SystemExit(128 + signum)


def stop_on_signals() -> None:
    """Call once, from the main thread, before touching any motor pin."""
    for s in _SIGNALS:
        signal.signal(s, _exit)
