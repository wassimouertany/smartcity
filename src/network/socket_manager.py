# src/network/socket_manager.py
import socket
import threading
from typing import Callable, List, Tuple, Optional
from .message_protocol import encode, decode
# socket_manager.py implémente un mini serveur TCP pour chaque nœud et une fonction de
# broadcast pour envoyer des messages aux voisins.
# • Chaque nœud (quartier dans Smart Traffic) a son propre serveur TCP pour recevoir
# des messages.
# • Les messages sont codés avec message_protocol.encode() et décodés avec decode().
# • Threading est utilisé pour accepter les connexions et traiter chaque client sans
# bloquer le serveur.
# En pratique :
# • Node A veut informer Node B qu’un accident s’est produit → broadcast("event",
# payload) → Node B reçoit et traite via on_message
class SocketManager:
    def __init__(self, host: str, port: int, neighbors: List[Tuple[str, int]]):
        self.host = host
        self.port = port
        # normalize neighbors as list of tuples
        self.neighbors = neighbors or []
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.on_message: Callable[[dict], None] = lambda m: None
        self._running = False
        self._accept_thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self.server.bind((self.host, self.port))
        self.server.listen(8)
        self._running = True
        self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._accept_thread.start()

    def stop(self) -> None:
        self._running = False
        try:
            # closing server socket will break accept()
            self.server.close()
        except Exception:
            pass
# Accepte une connexion entrante.
# • Crée un thread pour chaque connexion afin de ne pas bloquer l’acceptation d’autres
# clients.
# • Timeout 2s → si le client ne répond pas, on ferme la connexion.

    def _accept_loop(self) -> None:
        while self._running:
            try:
                conn, addr = self.server.accept()
                conn.settimeout(2.0)
            except Exception:
                continue
            t = threading.Thread(target=self._handle_conn, args=(conn, addr), daemon=True)
            t.start()
#  Lit jusqu’à 64 KB de données.
# • Decode le message JSON en dictionnaire.
# • Appelle on_message → Node traite le message.
# • Ferme la connexion pour libérer la ressource.
# Exemple concret :
# • Node A envoie un message "accident" à Node B.
# • Node B _handle_conn reçoit → decode → Node _handle_message → UI montre
# notification.

    def _handle_conn(self, conn: socket.socket, addr) -> None:
        try:
            data = conn.recv(65536)
            if data:
                try:
                    msg = decode(data)
                    self.on_message(msg)
                except Exception:
                    pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
# • Encode le message avec encode(kind, payload) → JSON → bytes.
# • Parcourt tous les voisins et envoie le message via TCP.
# • Timeout 0.9s → si le voisin est hors ligne, on ignore (fail silently).
# Exemple :
# node.net.broadcast("density", {"from": "Node1", "density": 0.85, "ts": 1234567890})
# • Tous les voisins reçoivent ce message et peuvent ajuster les feux verts ou signaler
# densité élevée
    def broadcast(self, kind: str, payload: dict) -> None:
        data = encode(kind, payload)
        for host, port in list(self.neighbors):
            try:
                with socket.create_connection((host, port), timeout=0.9) as c:
                    c.sendall(data)
            except Exception:
                # fail silently; neighbor may be down
                continue

# ️⃣ Pourquoi utiliser socket + threads ici ?
# 1. Communication temps réel entre nœuds → chaque nœud peut recevoir des
# messages à tout moment.
# 2. Threads séparés → le serveur TCP n’empêche pas la simulation et Q-Learning de
# tourner.
# 3. Broadcast simple → chaque nœud envoie ses données à tous ses voisins.