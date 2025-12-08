import os
import time
from typing import List

def now_ts() -> float:
    return time.time()

def ensure_dirs(base: str) -> None:
    os.makedirs(os.path.join(base, "src", "storage", "audio"), exist_ok=True)
    os.makedirs(os.path.join(base, "src", "storage", "logs"), exist_ok=True)

def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))

def traffic_density(vehicles: List[dict], area: float = 10000.0) -> float:
    return len(vehicles) / area

def avg_wait_time(queues: List[int], cycle_s: float) -> float:
    if not queues:
        return 0.0
    return sum(queues) / len(queues) * cycle_s