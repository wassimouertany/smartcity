from typing import List, Dict

class Consensus:
    def decide(self, local: Dict, neighbors: List[Dict]) -> Dict:
        urgent = any(n.get("urgent", False) for n in [local] + neighbors)
        if urgent:
            return {"mode": "urgent", "green_boost": 20}
        values = [n.get("green_duration", 30) for n in [local] + neighbors]
        avg = int(sum(values) / len(values))
        return {"mode": "avg", "green_duration": avg}