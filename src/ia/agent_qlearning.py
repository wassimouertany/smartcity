from typing import Dict, Tuple
from ..utils import config, helpers

class QLearningAgent:
    def __init__(self):
        self.q: Dict[Tuple[int, int, int], Dict[str, float]] = {}
        self.last_state: Tuple[int, int, int] = (0, 0, 0)
        self.last_action: str = "noop"

    def discretize(self, density: float, parking_occ: int, buses: int) -> Tuple[int, int, int]:
        d = min(4, int(density * 100))
        p = min(4, int((parking_occ / config.simulation.parking_capacity) * 5))
        b = min(4, int(buses / max(1, config.simulation.buses_count)))
        return d, p, b

    def choose(self, s: Tuple[int, int, int]) -> str:
        actions = ["green_up", "green_down", "parking_open", "parking_close", "noop"]
        table = self.q.setdefault(s, {a: 0.0 for a in actions})
        import random
        if random.random() < config.ai.epsilon:
            a = random.choice(actions)
        else:
            a = max(table.items(), key=lambda kv: kv[1])[0]
        self.last_state = s
        self.last_action = a
        return a

    def update(self, reward: float, next_s: Tuple[int, int, int]) -> None:
        table = self.q.setdefault(self.last_state, {"green_up": 0.0, "green_down": 0.0, "parking_open": 0.0, "parking_close": 0.0, "noop": 0.0})
        max_next = max(self.q.setdefault(next_s, {k: 0.0 for k in table}).values())
        old = table[self.last_action]
        table[self.last_action] = old + config.ai.alpha * (reward + config.ai.gamma * max_next - old)

    def reward(self, avg_wait: float) -> float:
        return -avg_wait