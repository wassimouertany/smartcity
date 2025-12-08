import random
from typing import Dict, List
from .vehicle import Vehicle
from .intersection import Intersection
from .lights import Lights
from ..utils import config
# a classe TrafficSimulation gère :
# • Tous les véhicules (voitures et bus)
# • L’état de la parking (ouvert/occupé)
# • Les accidents et les urgences (ambulance)
# • La logique des intersections via Intersection et Lights
# • Les probabilités d’infractions et d’accidents
# • Le temps de simulation t
# C’est le moteur principal que le Node va appeler à chaque tick ou dans la boucle principale
# pour mettre à jour l’état du trafic.
class TrafficSimulation:
    def __init__(self, width: int = 800, height: int = 600):
        self.width = width
        self.height = height
        self.vehicles: List[Vehicle] = []
        self.parkings_open = True
        self.parking_occupied = 0
        self.accidents: List[Dict] = []
        self.green_duration = 30
        self.bus_count = config.simulation.buses_count
        self.t: float = 0.0
        self.urgent: bool = False
        self._urgent_until: float = 0.0
        self.bus_priority: bool = True
        self.red_infraction_prob: float = 0.02
        self.intersection = Intersection(self.width, self.height)
        self.generate()

    def generate(self) -> None:
        self.vehicles = []
        for i in range(config.simulation.vehicles_count):
            v = Vehicle(
                id=i,
                kind="car",
                x=random.uniform(0, self.width),
                y=random.uniform(0, self.height),
                vx=random.uniform(-config.simulation.max_speed, config.simulation.max_speed),
                vy=random.uniform(-config.simulation.max_speed, config.simulation.max_speed),
                base_vx=0.0,
                base_vy=0.0,
            )
            v.base_vx = v.vx
            v.base_vy = v.vy
            self.vehicles.append(v)
        for j in range(self.bus_count):
            v = Vehicle(
                id=1000 + j,
                kind="bus",
                x=random.uniform(0, self.width),
                y=random.uniform(0, self.height),
                vx=random.uniform(-config.simulation.max_speed / 2, config.simulation.max_speed / 2),
                vy=random.uniform(-config.simulation.max_speed / 2, config.simulation.max_speed / 2),
                base_vx=0.0,
                base_vy=0.0,
            )
            v.base_vx = v.vx
            v.base_vy = v.vy
            self.vehicles.append(v)

    def step(self) -> Dict:
        dt = max(10, config.simulation.update_ms) / 1000.0
        self.t += dt
        # décroissance de l'état urgent après durée fixée
        if self.urgent and self.t >= self._urgent_until:
            self.urgent = False
        self.intersection.lights.green_duration = self.green_duration
        for v in self.vehicles:
            v.step(self.width, self.height, dt)
        self.intersection.apply(self.vehicles, self.t, self.urgent, self.bus_priority, 0.0 if self.urgent else self.red_infraction_prob)
        # arrivée ambulance simulée
        if not self.urgent and random.random() < config.simulation.ambulance_prob:
            self.set_urgent_for(config.simulation.urgent_duration_s)
        if random.random() < config.simulation.accident_prob:
            self.accidents.append({"x": random.uniform(0, self.width), "y": random.uniform(0, self.height)})
        self.parking_occupied = min(
            config.simulation.parking_capacity,
            max(0, self.parking_occupied + random.randint(-3, 5))
        )
        return self.state()

    def state(self) -> Dict:
        return {
            "vehicles": [{"id": v.id, "k": v.kind, "x": v.x, "y": v.y, "s": (abs(v.vx) + abs(v.vy))} for v in self.vehicles],
            "accidents": self.accidents[-5:],
            "parking": {"capacity": config.simulation.parking_capacity, "occupied": self.parking_occupied, "open": self.parkings_open},
            "lights": {"green_duration": self.green_duration},
            "intersections": [self.intersection.snapshot(self.t)],
            "buses": self.bus_count,
            "urgent": self.urgent,
        }

    def set_green_duration(self, duration: int) -> None:
        self.green_duration = max(config.ai.green_min, min(config.ai.green_max, duration))

    def set_parking_open(self, open_flag: bool) -> None:
        self.parkings_open = open_flag

    def set_bus_priority(self, enabled: bool) -> None:
        self.bus_priority = bool(enabled)

    def set_red_infraction_prob(self, p: float) -> None:
        self.red_infraction_prob = max(0.0, min(0.2, float(p)))

    def set_urgent_for(self, duration_s: float) -> None:
        self.urgent = True
        try:
            d = float(duration_s)
        except Exception:
            d = float(config.simulation.urgent_duration_s)
        self._urgent_until = self.t + max(0.1, d)
