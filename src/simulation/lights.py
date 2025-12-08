from dataclasses import dataclass

# La classe Lights simule le fonctionnement cyclique d’un feu de circulation :
# • Cycle complet : durée totale d’un cycle (par défaut 120 secondes).
# • Feu vert horizontal : durée définie par green_duration (30s par défaut).
# • Feu ambre : durée définie par amber_duration (3s par défaut).
# • Après ça, le feu vertical devient vert pour le reste du cycle.
# Objectif : permettre à chaque Intersection de savoir à tout moment si un feu est vert ou
# rouge.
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
