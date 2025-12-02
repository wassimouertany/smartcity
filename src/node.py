# src/node.py
import threading
import time
from typing import List, Tuple, Dict
from queue import Queue, Empty

from .simulation.sim_traffic import TrafficSimulation
from .network.socket_manager import SocketManager
from .network.receiver_thread import ReceiverThread
from .consensus.consensus import Consensus
from .ia.agent_qlearning import QLearningAgent
from .multimedia.camera_handler import CameraHandler
from .utils import helpers, config
from .network.message_protocol import encode, decode

# Note: adapte les imports relatifs suivant ton arborescence exacte.


class Node:
    """
    Orchestrateur central d'un nœud SmartCity.
    - gère simulation, IA, consensus, communications, et callbacks UI.
    """

    def __init__(self, host: str, port: int, neighbors: List[Tuple[str, int]]):
        # réseau
        self.net = SocketManager(host, port, neighbors)
        # queue de messages entrants (thread-safe)
        self.in_queue: Queue = Queue()
        self.receiver = ReceiverThread(self.in_queue.put)  # receiver.push -> queue.put

        # simulation & IA & consensus
        self.sim = TrafficSimulation()
        self.consensus = Consensus()
        self.agent = QLearningAgent()

        # multimédia (camera)
        self.camera = CameraHandler(on_density=self._on_camera_density)

        # état interne
        self._running = False
        self._loop_thread = None
        self._lock = threading.Lock()  # protège l'accès aux variables partagées

        # metrics exposés pour UI
        self.last_density = 0.0
        self.last_reward = 0.0

        # callbacks (assignés par UI)
        self.on_remote_chat = lambda who, text: None
        self.on_ambulance = lambda: None

        # binding réseau -> mettre la réception dans la queue
        self.net.on_message = lambda msg: self.in_queue.put(msg)

    # ----------------- démarrage / arrêt ----------------- #

    def start(self) -> None:
        """Démarre le node : réseau, receiver, caméra, boucle principale."""
        self.net.start()
        self.receiver.start()
        try:
            self.camera.start()
        except Exception:
            # si pas de caméra disponible, on ignore proprement
            pass

        self._running = True
        self._loop_thread = threading.Thread(target=self._main_loop, daemon=True)
        self._loop_thread.start()

    def stop(self) -> None:
        """Arrête proprement tous les composants."""
        self._running = False
        try:
            self.camera.stop()
        except Exception:
            pass
        self.receiver.stop()
        try:
            self.net.stop()
        except Exception:
            pass

    # ----------------- callbacks multimédia ----------------- #

    def _on_camera_density(self, density: float) -> None:
        # appelé par CameraHandler dans un thread séparé
        with self._lock:
            self.last_density = density

    # ----------------- API exposée à l'UI ----------------- #

    def ui_tick(self) -> Tuple[Dict, float, float]:
        """
        Appelé par l'UI (QTimer). Doit renvoyer (state, density, reward)
        State = dict formaté pour l'affichage.
        """
        with self._lock:
            state = self.sim.state()
            density = self.last_density
            reward = self.last_reward
        return state, density, reward

    def send_chat(self, text: str) -> None:
        """Envoie un message chat à tous les voisins (broadcast)."""
        payload = {"from": f"{self.net.host}:{self.net.port}", "text": text, "ts": helpers.now_ts()}
        try:
            self.net.broadcast("chat", payload)
        except Exception:
            pass
        # callback local pour afficher dans UI immédiatement
        self.on_remote_chat("me", text)

    def send_media_status(self, mic: bool | None, cam: bool | None) -> None:
        """
        Partage l'état audio/vidéo de ce nœud à travers le réseau.
        mic / cam peuvent être None si seul l'un des deux change.
        """
        payload = {
            "from": f"{self.net.host}:{self.net.port}",
            "mic": mic,
            "cam": cam,
            "ts": helpers.now_ts(),
        }
        try:
            self.net.broadcast("media_status", payload)
        except Exception:
            pass
        # message système local dans le chat
        parts = []
        if mic is not None:
            parts.append(f"micro {'ON' if mic else 'OFF'}")
        if cam is not None:
            parts.append(f"caméra {'ON' if cam else 'OFF'}")
        if parts:
            self.on_remote_chat("me", "[État média] " + ", ".join(parts))

    def set_green(self, v: int) -> None:
        """Interface UI pour régler manuellement la durée du feu."""
        self.sim.set_green_duration(int(v))

    def set_parking(self, open_flag: bool) -> None:
        self.sim.set_parking_open(bool(open_flag))

    def set_bus_priority(self, enabled: bool) -> None:
        self.sim.set_bus_priority(bool(enabled))

    def set_red_infraction_prob(self, p: float) -> None:
        self.sim.set_red_infraction_prob(float(p))

    def trigger_accident(self) -> None:
        """Intentional trigger d'un accident (UI)."""
        with self._lock:
            self.sim.accidents.append({"x": 10, "y": 10, "ts": helpers.now_ts()})
        # broadcast event
        self.net.broadcast("event", {"type": "accident", "x": 10, "y": 10})

    def trigger_ambulance(self) -> None:
        """Signal d'urgence local -> broadcast + callback UI."""
        with self._lock:
            # marque urgent localement pour prise de décision immédiate
            self.sim.urgent = True if hasattr(self.sim, "urgent") else True
        self.net.broadcast("event", {"type": "ambulance"})
        # prévenir l'UI
        self.on_ambulance()

    # ----------------- boucle principale ----------------- #

    def _main_loop(self) -> None:
        """
        Boucle principale (s'exécute toutes les config.simulation.update_ms millisecondes)
        - lit messages entrants
        - fait step() simulation
        - exécute IA local + consensus + broadcast
        """
        interval = max(10, config.simulation.update_ms) / 1000.0

        while self._running:
            t0 = time.time()
            # 1) consommer tous les messages en attente
            self._drain_messages()

            # 2) simulation step
            with self._lock:
                state = self.sim.step()

            # 3) metrics locaux
            density = self._estimate_density(state)
            avg_wait = self._estimate_avg_wait(state)  # approximatif si tu as files/queues
            reward = self.agent.reward(avg_wait)

            # 4) Q-Learning: choix d'action local
            s_disc = self.agent.discretize(density, state["parking"]["occupied"], state.get("buses", 0))
            action = self.agent.choose(s_disc)
            # applique action locale (simple mapping)
            self._apply_action(action)

            # 5) Construire proposition locale pour consensus
            local_prop = {
                "node": f"{self.net.host}:{self.net.port}",
                "green_duration": state["lights"].get("green_duration", 30),
                "urgent": state.get("urgent", False),
                "density": density,
                "ts": helpers.now_ts()
            }

            # 6) broadcast proposition aux voisins
            try:
                self.net.broadcast("proposal", local_prop)
            except Exception:
                pass

            # 7) exécuter un tour de consensus si on a propositions récentes
            proposals = self._collect_recent_proposals()
            if proposals:
                decision = self.consensus.decide(local_prop, proposals)
                # appliquer décision
                if decision.get("mode") == "urgent":
                    self.sim.set_green_duration(self.sim.green_duration + decision.get("green_boost", 0))
                elif decision.get("mode") == "avg":
                    self.sim.set_green_duration(decision.get("green_duration", self.sim.green_duration))

            # 8) update agent (apprentissage)
            # simuler next state discretisé
            next_s = self.agent.discretize(density, state["parking"]["occupied"], state.get("buses", 0))
            self.agent.update(reward, next_s)

            # 9) exposer metrics pour UI
            with self._lock:
                self.last_density = density
                self.last_reward = reward

            # 10) sleep jusqu'à prochaine itération
            elapsed = time.time() - t0
            to_sleep = max(0.0, interval - elapsed)
            time.sleep(to_sleep)

    # ----------------- helpers internes ----------------- #

    def _drain_messages(self) -> None:
        """Lit messages de la queue et les traite."""
        while True:
            try:
                msg = self.in_queue.get_nowait()
            except Empty:
                break
            try:
                self._handle_message(msg)
            finally:
                self.in_queue.task_done()

    def _handle_message(self, msg: Dict) -> None:
        """
        Traite un message reçu du réseau.
        Attendu : { "kind": "...", "payload": {...} } si tu utilises encode/decode.
        SocketManager dans ton code appelle decode() déjà et envoie dict.
        """
        try:
            kind = msg.get("kind")
            payload = msg.get("payload", {}) if "payload" in msg else msg
        except Exception:
            return

        if kind == "chat":
            who = payload.get("from", "peer")
            text = payload.get("text", "")
            self.on_remote_chat(who, text)
            return

        if kind == "media_status":
            who = payload.get("from", "peer")
            mic = payload.get("mic")
            cam = payload.get("cam")
            parts = []
            if mic is not None:
                parts.append(f"micro {'ON' if mic else 'OFF'}")
            if cam is not None:
                parts.append(f"caméra {'ON' if cam else 'OFF'}")
            if parts:
                self.on_remote_chat(who, "[État média] " + ", ".join(parts))
            return

        if kind == "event":
            t = payload.get("type")
            if t == "ambulance":
                # priorité : vert pour tout le voisinage (local decision)
                with self._lock:
                    self.sim.set_green_duration(self.sim.green_duration + 20)
                self.on_ambulance()
            elif t == "accident":
                x = payload.get("x", 0)
                y = payload.get("y", 0)
                with self._lock:
                    self.sim.accidents.append({"x": x, "y": y, "ts": helpers.now_ts()})
            return

        if kind == "proposal":
            # stocker la proposition pour le tour de consensus
            # on garde les payloads dans une liste temporelle
            self._store_proposal(payload)
            return

        # autres kinds ignorés pour l'instant

    # stockage simple des propositions reçues
    _proposals_lock = threading.Lock()
    _proposals: List[Dict] = []

    def _store_proposal(self, payload: Dict) -> None:
        with self._proposals_lock:
            self._proposals.append(payload)
            # garder uniquement dernières N
            if len(self._proposals) > 50:
                self._proposals = self._proposals[-50:]

    def _collect_recent_proposals(self) -> List[Dict]:
        with self._proposals_lock:
            # retourne une copie
            return list(self._proposals)

    # estimation utiles (peu précises mais suffisantes pour l'UI/IA)
    def _estimate_density(self, state: Dict) -> float:
        # densité normalisée 0..1
        vehicles = state.get("vehicles", [])
        area = float(self.sim.width * self.sim.height)
        return helpers.clamp(len(vehicles) / max(1.0, area), 0.0, 1.0)

    def _estimate_avg_wait(self, state: Dict) -> float:
        # approximation : utiliser parking occ / capacity comme proxy
        occ = state["parking"].get("occupied", 0)
        cap = state["parking"].get("capacity", 1)
        ratio = float(occ) / max(1.0, cap)
        # multiplier par cycle duration (approx)
        return ratio * self.sim.green_duration

    def run_local_step(self) -> Tuple[dict, float, float]:
        """
        Effectue un seul pas de simulation local sans démarrer la boucle principale.
        Utilisé par la UI en mode DEMO pour avancer la simulation manuellement / périodiquement.
        Retourne (state, density, reward).
        """
        with self._lock:
            state = self.sim.step()
            density = self._estimate_density(state)
            avg_wait = self._estimate_avg_wait(state)
            reward = self.agent.reward(avg_wait)
            # mettre à jour métriques exposées
            self.last_density = density
            self.last_reward = reward
        return state, density, reward

    def _apply_action(self, action: str) -> None:
        """
        Applique l'action choisie par l'agent de Q-Learning
        sur la durée du feu vert et l'état du parking.
        """
        with self._lock:
            if action == "green_up":
                self.sim.set_green_duration(self.sim.green_duration + 5)
            elif action == "green_down":
                self.sim.set_green_duration(self.sim.green_duration - 5)
            elif action == "parking_open":
                self.sim.set_parking_open(True)
            elif action == "parking_close":
                self.sim.set_parking_open(False)
            # "noop" ou action inconnue -> rien
