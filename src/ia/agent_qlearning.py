from typing import Dict, Tuple
from ..utils import config, helpers
# La classe QLearningAgent est l’agent intelligent local de chaque nœud :
# • Il apprend à optimiser le trafic en ajustant les feux verts et parkings.
# • Utilise Q-Learning discret, une technique de reinforcement learning (apprentissage
# par renforcement).
# • Chaque nœud peut apprendre de son propre trafic local et améliorer
# progressivement ses décisions.
#  Le but : réduire le temps d’attente moyen, augmenter le flux, et prioriser
# correctement urgences et parkings.
class QLearningAgent:
    def __init__(self):
        # q : table Q pour stocker les valeurs d’utilité de chaque action selon l’état.
        # Q-Learning.
        self.q: Dict[Tuple[int, int, int], Dict[str, float]] = {}
        # • last_state et last_action : mémorisent le dernier état et action pour la mise à jour de
        self.last_state: Tuple[int, int, int] = (0, 0, 0)
        # • noop : action “ne rien faire”, toujours possible.
        self.last_action: str = "noop"
# • Convertit les valeurs continues en états discrets pour Q-Learning.
    def discretize(self, density: float, parking_occ: int, buses: int) -> Tuple[int, int, int]:
        #  densité de trafic normalisée → 0 à 4
        d = min(4, int(density * 100))
        # occupation parking normalisée → 0 à 4
        p = min(4, int((parking_occ / config.simulation.parking_capacity) * 5))
        # nombre de bus normalisé → 0 à 4
        b = min(4, int(buses / max(1, config.simulation.buses_count)))
        return d, p, b
#         Pourquoi discretiser ?
# o Q-Learning classique fonctionne mieux avec états discrets.
# o Réduit la taille de la table Q et facilite l’apprentissage rapide.

    def choose(self, s: Tuple[int, int, int]) -> str:
        actions = ["green_up", "green_down", "parking_open", "parking_close", "noop"]
        table = self.q.setdefault(s, {a: 0.0 for a in actions})
        import random
#         Exemple : si epsilon=0.1 → 10% chance d’explorer, 90% chance de suivre la meilleure valeur
# connue.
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
        # • reward : récompense immédiate basée sur le temps d’attente.
        # • max_next : valeur maximale de Q pour l’état suivant (exploration future).
        # • alpha : taux d’apprentissage (0 < alpha ≤ 1).
        # • gamma : facteur de discount (0 ≤ gamma ≤ 1).

    def reward(self, avg_wait: float) -> float:
        return -avg_wait
        # • Plus le temps d’attente est faible → reward plus élevé (moins négatif)
        # • L’agent apprend donc à minimiser les temps d’attente sur la route.
        