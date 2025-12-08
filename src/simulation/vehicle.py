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
    rvx: float = 0.0
    rvy: float = 0.0

    def step(self, max_x: int, max_y: int, dt: float = 0.016) -> None:
        alpha = min(1.0, 4.0 * dt)
        self.rvx = (1.0 - alpha) * self.rvx + alpha * self.vx
        self.rvy = (1.0 - alpha) * self.rvy + alpha * self.vy
        self.x = (self.x + self.rvx) % max_x
        self.y = (self.y + self.rvy) % max_y

    def pos(self) -> Tuple[float, float]:
        return self.x, self.y
# Les véhicules sont générés par TrafficSimulation.generate()
# • Chaque tick (TrafficSimulation.step()) :
# 1. Les véhicules bougent via v.step()
# 2. L’intersection décide de les stopper ou de les libérer selon le feu vert, priorité
# bus et infractions
# • Les positions et vitesses sont utilisées pour :
# o Calculer densité du trafic
# o Détecter collisions / accidents
# o Visualisation dans l’UI
