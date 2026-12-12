import pytest
from otonom.config import Config
from otonom.hardware.camera import FakeCamera, make_camera


def test_fake_camera_selected_by_default():
    assert isinstance(make_camera(Config()), FakeCamera)


def test_unknown_camera_type_rejected():
    with pytest.raises(ValueError):
        make_camera(Config(camera_type="nope"))
