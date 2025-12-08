from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from .lights import Lights
from .vehicle import Vehicle

# La classe Intersection modélise un carrefour dans la simulation de trafic :
# • Gère la position et les dimensions du carrefour.
# • Gère les feux de circulation via la classe Lights.
# • Gère la position et le mouvement des véhicules (Vehicle).
# • Applique les règles de circulation : feux verts, stops, priorité bus, infractions au feu
# rouge.
# Dans la simulation : chaque node possède une intersection pour simuler son quartier.
@dataclass
class Intersection:
    width: int
    height: int
    lights: Lights = field(default_factory=Lights)
    center_x: float = field(init=False)
    center_y: float = field(init=False)
    road_width: int = 46
    road_height: int = 46
    queues_h: List[int] = field(default_factory=list)
    queues_v: List[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.center_x = self.width * 0.5
        self.center_y = self.height * 0.5

    def nearest_axes(self, x: float, y: float) -> Tuple[float, float]:
        h_lanes = [int(self.height * 0.25), int(self.height * 0.5), int(self.height * 0.75)]
        v_lanes = [int(self.width * 0.2), int(self.width * 0.5), int(self.width * 0.8)]
        nh = min(h_lanes, key=lambda cy: abs(cy - y))
        nv = min(v_lanes, key=lambda cx: abs(cx - x))
        return nh, nv

    def apply(self, vehicles: List[Vehicle], t: float, urgent: bool, bus_priority: bool, red_infraction_prob: float) -> None:
        axis, amber, remaining = self.lights.status(t)
        h_green = axis == "h" and not amber
        v_green = axis == "v" and not amber

        self.queues_h = []
        self.queues_v = []

        for v in vehicles:
            nh, nv = self.nearest_axes(v.x, v.y)
            dh = abs(nh - v.y)
            dv = abs(nv - v.x)
            horizontal = dh < dv

            if horizontal:
                v.y = nh - 6
            else:
                v.x = nv - 4

            if horizontal:
                if not h_green and not amber:
                    if v.kind != "bus" and red_infraction_prob > 0.0 and not urgent:
                        import random
                        if random.random() < red_infraction_prob:
                            pass
                        else:
                            self._stop_h(v, bus_priority)
                    else:
                        self._stop_h(v, bus_priority)
                else:
                    self._release(v)
            else:
                if not v_green and not amber:
                    if v.kind != "bus" and red_infraction_prob > 0.0 and not urgent:
                        import random
                        if random.random() < red_infraction_prob:
                            pass
                        else:
                            self._stop_v(v, bus_priority)
                    else:
                        self._stop_v(v, bus_priority)
                else:
                    self._release(v)

    def _stop_h(self, v: Vehicle, bus_priority: bool) -> None:
        v.stopped = True
        spacing = 16 if v.kind == "bus" and bus_priority else 20
        idx = 0
        if v.id is not None:
            idx = int(v.id) % 8
        v.x = self.center_x - self.road_width - (14 + idx * spacing)
        v.vx = 0.0
        v.vy = 0.0
        self.queues_h.append(v.id)

    def _stop_v(self, v: Vehicle, bus_priority: bool) -> None:
        v.stopped = True
        spacing = 16 if v.kind == "bus" and bus_priority else 20
        idx = 0
        if v.id is not None:
            idx = int(v.id) % 8
        v.y = self.center_y - self.road_height - (14 + idx * spacing)
        v.vx = 0.0
        v.vy = 0.0
        self.queues_v.append(v.id)

    def _release(self, v: Vehicle) -> None:
        if v.stopped:
            v.vx = v.base_vx
            v.vy = v.base_vy
        v.stopped = False

    def snapshot(self, t: float) -> Dict:
        axis, amber, remaining = self.lights.status(t)
        return {
            "x": self.center_x,
            "y": self.center_y,
            "h_green": axis == "h" and not amber,
            "v_green": axis == "v" and not amber,
            "amber": amber,
            "remaining": remaining,
            "queues": {"h": len(self.queues_h), "v": len(self.queues_v)},
        }
