import threading
from typing import Callable
    # La classe ReceiverThread est un thread dédié à la réception des messages réseau.

class ReceiverThread:
#     • on_message : fonction callback appelée quand un message est traité (ici, Node reçoit
# le message).
# • _running : drapeau pour arrêter le thread proprement.
# • _thread : thread daemon qui exécute _loop.
# • _queue : liste simple qui stocke les messages en attente.
# Exemple : chaque fois que SocketManager reçoit un message, il fait :
# receiver.push(decoded_msg)

    def __init__(self, on_message: Callable[[dict], None]):
        self.on_message = on_message
        self._running = False
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._queue = []

    def push(self, msg: dict) -> None:
        self._queue.append(msg)
# start() : le thread commence à consommer les messages.
# • stop() : le thread s’arrête proprement, le loop se termine au prochain cycle.
# C’est important pour éviter les threads zombies lors de la fermeture de l’application.
    def start(self) -> None:
        self._running = True
        self._thread.start()

    def stop(self) -> None:
        self._running = False
# Tant que _running est True, le thread :
# 1. Vérifie si la queue a des messages.
# 2. Si oui, récupère le premier (pop(0))
# 3. Appelle self.on_message(msg) → Node traite le message via
# _handle_message.
# Exemple concret :
# • Node reçoit message d’ambulance → _handle_message ajuste feux verts et envoie
# notification UI
    def _loop(self) -> None:
        while self._running:
            if self._queue:
                msg = self._queue.pop(0)
                self.on_message(msg)