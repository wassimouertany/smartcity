from dataclasses import dataclass


@dataclass
class Lights:
    cycle_total: int = 120
    green_duration: int = 30
    amber_duration: int = 3

    def status(self, t: float) -> tuple[str, bool, int]:
        m = int(t % self.cycle_total)
        if m < self.green_duration:
            remaining = self.green_duration - m
            return "h", False, remaining
        if m < self.green_duration + self.amber_duration:
            remaining = self.green_duration + self.amber_duration - m
            return "h", True, remaining
        remaining = self.cycle_total - m
        return "v", False, remaining
