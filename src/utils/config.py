from dataclasses import dataclass
from typing import List

@dataclass
class NetworkConfig:
    host: str = "127.0.0.1"
    port: int = 9000
    neighbors: List[str] = None

@dataclass
class SimulationConfig:
    update_ms: int = 200
    vehicles_count: int = 60
    buses_count: int = 8
    max_speed: float = 2.5
    accident_prob: float = 0.01
    parking_capacity: int = 120
    ambulance_prob: float = 0.005
    urgent_duration_s: float = 8.0

@dataclass
class AIConfig:
    alpha: float = 0.3
    gamma: float = 0.95
    epsilon: float = 0.1
    green_min: int = 10
    green_max: int = 90

@dataclass
class MultimediaConfig:
    audio_duration_s: float = 2.0
    siren_min_hz: int = 1000
    siren_max_hz: int = 3000
    camera_index: int = 0

@dataclass
class AppConfig:
    dark_mode: bool = True

network = NetworkConfig(neighbors=[])
simulation = SimulationConfig()
ai = AIConfig()
media = MultimediaConfig()
app = AppConfig()
