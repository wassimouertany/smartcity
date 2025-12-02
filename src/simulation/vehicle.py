from dataclasses import dataclass
from typing import Tuple

@dataclass
class Vehicle:
    id: int
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    base_vx: float = 0.0
    base_vy: float = 0.0
    stopped: bool = False

    def step(self, max_x: int, max_y: int) -> None:
        self.x = (self.x + self.vx) % max_x
        self.y = (self.y + self.vy) % max_y

    def pos(self) -> Tuple[float, float]:
        return self.x, self.y
