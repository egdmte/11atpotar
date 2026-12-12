from otonom.config import Config
from otonom.planning.planner import Planner
from otonom.types import Perception


def test_stops_by_default():
    assert Planner(Config()).plan(Perception()).stop is True


def test_drives_only_when_enabled():
    plan = Planner(Config(enable_driving=True)).plan(Perception())
    assert plan.stop is False and plan.target_speed > 0


def test_stops_for_close_obstacle_even_when_enabled():
    p = Perception(obstacle_detected=True, obstacle_distance_m=0.1)
    assert Planner(Config(enable_driving=True)).plan(p).stop is True
