"""Command line of main.py: which flags reach the real motors, and the debug tools."""
import pytest

import main as entry


def _args(*argv):
    return entry.build_parser().parse_args(list(argv))


def test_plain_run_is_dry_and_never_drives():
    assert entry.drive_flags(_args()) == {"dry_run": True, "enable_driving": False}


def test_drive_uses_real_motors():
    assert entry.drive_flags(_args("--drive")) == {"dry_run": False, "enable_driving": True}


def test_drive_dry_run_only_logs():
    assert entry.drive_flags(_args("--drive", "--dry-run")) == {"dry_run": True, "enable_driving": True}


def test_real_flag_is_gone():
    with pytest.raises(SystemExit):
        _args("--real")


def test_dry_run_without_drive_is_refused():
    with pytest.raises(SystemExit):
        entry.main(["--dry-run"])


@pytest.mark.parametrize("tool,module", [("wiring", "check_wiring"), ("pins", "check_pins"), ("bench", "bench_motors"), ("turn", "turn_test")])
def test_debug_tools_route_to_their_script(tool, module):
    extra = ["--only", "left"] if tool == "pins" else []
    a = _args("debug", tool, *extra)
    assert a.cli.__module__ == f"scripts.{module}"


def test_debug_tool_keeps_its_own_options():
    a = _args("debug", "turn", "--spin", "--steering", "0.3")
    assert a.spin and a.steering == 0.3
    with pytest.raises(SystemExit):
        _args("debug", "turn", "--hold", "5")      # a check_pins option, not turn's


def test_debug_needs_a_tool_and_ramp_is_not_one():
    for argv in (["debug"], ["debug", "ramp"]):
        with pytest.raises(SystemExit):
            _args(*argv)


def test_debug_refuses_drive_flags():
    with pytest.raises(SystemExit):
        entry.main(["--drive", "debug", "bench"])


def test_debug_bench_cancel_powers_nothing(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "no")
    entry.main(["debug", "bench", "--only", "left"])
    assert "Cancelled. Nothing was powered." in capsys.readouterr().out
