"""A killed script must still switch its pins off. Uses mock pins in a child process."""
import signal
import subprocess
import sys
from pathlib import Path

CHILD = """
import sys
sys.argv = ['check_pins', '--only', 'left', '--hold', '30']
from gpiozero import Device
from gpiozero.pins.mock import MockFactory, MockPWMPin
Device.pin_factory = MockFactory(pin_class=MockPWMPin)
from scripts.check_pins import main
main()
"""


def test_sigterm_runs_cleanup():
    proc = subprocess.Popen([sys.executable, "-u", "-c", CHILD], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, cwd=Path(__file__).parent.parent)
    proc.stdin.write("OFF\n")
    proc.stdin.flush()
    for line in proc.stdout:          # wait until the pins are being held
        if line.startswith("Holding"):
            break
    proc.send_signal(signal.SIGTERM)
    out, _ = proc.communicate(timeout=10)
    assert "All signals off" in out
    assert proc.returncode == 128 + signal.SIGTERM
