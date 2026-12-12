"""Abstract hardware interfaces so real and fake devices are swappable."""
from abc import ABC, abstractmethod
from ..types import Frame, Command


class Camera(ABC):
    @abstractmethod
    def read(self) -> Frame: ...
    def close(self) -> None: ...


class MotorDriver(ABC):
    @abstractmethod
    def apply(self, cmd: Command) -> None: ...
    @abstractmethod
    def stop(self) -> None: ...
    def close(self) -> None:
        """Release hardware. Default: just stop."""
        self.stop()
