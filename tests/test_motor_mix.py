from otonom.hardware.motor_driver import mix


def test_straight():
    assert mix(0.5, 0.0) == (0.5, 0.5)


def test_turn_right_left_wheel_faster():
    left, right = mix(0.5, 0.2)
    assert left > right


def test_spin_in_place():
    left, right = mix(0.0, 1.0)
    assert left == 1.0 and right == -1.0


def test_saturation_keeps_ratio():
    left, right = mix(1.0, 0.5)
    assert max(abs(left), abs(right)) == 1.0
    assert abs(left / right - 1.5 / 0.5) < 1e-9
