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
        self._last_acc_count = 0
        self._last_density_broadcast_ts = 0.0
        self._ui_msgs: List[Tuple[str, str]] = []
        self._ui_ambulance_pending: bool = False
        self._ui_accident_pending: Tuple[float, float] | None = None
        self._dense_alert_active: bool = False
        self._last_dense_event_ts: float = 0.0
        self._last_urgent: bool = False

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
        self._queue_ui_chat("me", text)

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
            self._queue_ui_chat("me", "[État média] " + ", ".join(parts))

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
        try:
            loc = "(10,10)"
            self.net.broadcast("event", {"type": "accident", "priority": "medium", "location": loc, "from": f"{self.net.host}:{self.net.port}", "x": 10, "y": 10})
        except Exception:
            pass

    def trigger_ambulance(self) -> None:
        """Signal d'urgence local -> broadcast + callback UI."""
        with self._lock:
            # marque urgent localement pour prise de décision immédiate
            try:
                self.sim.set_urgent_for(config.simulation.urgent_duration_s)
            except Exception:
                self.sim.urgent = True
        try:
            loc = f"Node {self.net.host}:{self.net.port}"
            self.net.broadcast("event", {"type": "ambulance", "priority": "high", "location": loc, "from": f"{self.net.host}:{self.net.port}"})
        except Exception:
            pass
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
                accidents_count = len(state.get("accidents", []))
                # détection automatique ambulance via simulation
                if bool(state.get("urgent", False)) and not self._last_urgent:
                    try:
                        loc = f"Node {self.net.host}:{self.net.port}"
                        self.net.broadcast("event", {"type": "ambulance", "priority": "high", "location": loc, "from": f"{self.net.host}:{self.net.port}"})
                        try:
                            import json
                            self._queue_ui_chat("me", json.dumps({"type": "ambulance", "priority": "high", "location": loc}))
                        except Exception:
                            pass
                    except Exception:
                        pass
                self._last_urgent = bool(state.get("urgent", False))
                if accidents_count > self._last_acc_count:
                    try:
                        a = state.get("accidents", [])[-1]
                        loc = f"({int(a.get('x', 0))},{int(a.get('y', 0))})"
                        self.net.broadcast("event", {"type": "accident", "priority": "medium", "location": loc, "from": f"{self.net.host}:{self.net.port}", "x": a.get("x", 0), "y": a.get("y", 0)})
                        try:
                            import json
                            self._queue_ui_chat("me", json.dumps({"type": "accident", "priority": "medium", "location": loc}))
                        except Exception:
                            pass
                    except Exception:
                        pass
                    self._last_acc_count = accidents_count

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

            # 6bis) broadcast périodique de densité
            try:
                now = helpers.now_ts()
                if now - self._last_density_broadcast_ts >= 1.0:
                    self.net.broadcast("density", {"from": f"{self.net.host}:{self.net.port}", "density": density, "ts": now})
                    self._last_density_broadcast_ts = now
            except Exception:
                pass

            # 6ter) événement trafic dense automatique
            try:
                now = helpers.now_ts()
                hi = density >= 0.9
                med = density >= 0.8
                if not self._dense_alert_active and med:
                    pr = "high" if hi else "medium"
                    loc = f"Node {self.net.host}:{self.net.port}"
                    self.net.broadcast("event", {"type": "traffic_dense", "priority": pr, "location": loc, "from": f"{self.net.host}:{self.net.port}"})
                    try:
                        import json
                        self._queue_ui_chat("me", json.dumps({"type": "traffic_dense", "priority": pr, "location": loc}))
                    except Exception:
                        pass
                    self._dense_alert_active = True
                    self._last_dense_event_ts = now
                elif self._dense_alert_active and density <= 0.6:
                    self._dense_alert_active = False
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

            # ==================================================================================
            # INTEGRATION MULTIPROCESSING (POUR SOUTENANCE)
            # ==================================================================================
            # Objectif : Décharger le calcul statistique lourd vers un processus enfant.
            # Avantage : La simulation (Thread Principal) n'est JAMAIS bloquée par ce calcul.
            # ==================================================================================
            try:
                if self._stats_process and self._stats_process.is_alive():
                    # CAS A : Processus en cours...
                    # On vérifie s'il a fini SANS bloquer (empty check)
                    if self._stats_queue and not self._stats_queue.empty():
                        stats_result = self._stats_queue.get()
                        
                        # --- C'est ici qu'on récupérerait le résultat pour l'afficher ou le stocker ---
                        # print(f"[Worker] Stats reçues du processus enfant : {stats_result}") 
                        
                        # Nettoyage propre
                        self._stats_process.join()
                        self._stats_process = None
                        self._stats_queue = None
                else:
                    # CAS B : Pas de processus en cours.
                    # On en lance un périodiquement (ex: ~ toutes les 2 secondes)
                    # Note : On passe une COPIE des données pour ne pas avoir de conflit d'accès mémoire
                    import random
                    if random.random() < 0.1: # 10% de chance par itération (200ms)
                        vehicles_data = state.get("vehicles", [])
                        self._stats_process, self._stats_queue = start_stats_process(vehicles_data)
            except Exception:
                pass
            # ==================================================================================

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
            self._queue_ui_chat(who, text)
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
                self._queue_ui_chat(who, "[État média] " + ", ".join(parts))
            return

        if kind == "event":
            t = payload.get("type")
            if t == "ambulance":
                # activer état urgent côté voisin et prioriser localement
                with self._lock:
                    try:
                        self.sim.set_urgent_for(config.simulation.urgent_duration_s)
                    except Exception:
                        self.sim.urgent = True
                    self.sim.set_green_duration(self.sim.green_duration + 20)
                with self._lock:
                    self._ui_ambulance_pending = True
                try:
                    import json
                    who = payload.get("from", f"{self.net.host}:{self.net.port}")
                    loc = payload.get("location", who)
                    pr = payload.get("priority", "high")
                    self._queue_ui_chat(who, json.dumps({"type": "ambulance", "priority": pr, "location": loc}))
                except Exception:
                    pass
            elif t == "accident":
                x = payload.get("x", 0)
                y = payload.get("y", 0)
                with self._lock:
                    self.sim.accidents.append({"x": x, "y": y, "ts": helpers.now_ts()})
                    self._ui_accident_pending = (float(x), float(y))
                try:
                    import json
                    loc = payload.get("location", f"({int(x)},{int(y)})")
                    pr = payload.get("priority", "medium")
                    who = payload.get("from", "peer")
                    self._queue_ui_chat(who, json.dumps({"type": "accident", "priority": pr, "location": loc}))
                except Exception:
                    pass
            elif t == "traffic_dense":
                with self._lock:
                    self.sim.set_green_duration(self.sim.green_duration + 10)
                try:
                    import json
                    pr = payload.get("priority", "medium")
                    loc = payload.get("location", payload.get("from", "peer"))
                    who = payload.get("from", "peer")
                    self._queue_ui_chat(who, json.dumps({"type": "traffic_dense", "priority": pr, "location": loc}))
                except Exception:
                    pass
            return

        if kind == "proposal":
            
            self._store_proposal(payload)
            return

        if kind == "density":
            who = payload.get("from", "peer")
            dens = float(payload.get("density", 0.0))
            try:
                pct = int(max(0.0, min(1.0, dens)) * 100)
            except Exception:
                pct = 0
            self._queue_ui_chat(who, f"[Densité] {pct}%")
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

    def _queue_ui_chat(self, who: str, text: str) -> None:
        with self._lock:
            self._ui_msgs.append((who, text))

    def pop_ui_msgs(self) -> List[Tuple[str, str]]:
        with self._lock:
            msgs = list(self._ui_msgs)
            self._ui_msgs.clear()
            return msgs

    def pop_ambulance_pending(self) -> bool:
        with self._lock:
            flag = bool(self._ui_ambulance_pending)
            self._ui_ambulance_pending = False
            return flag

    def pop_accident_pending(self) -> Tuple[float, float] | None:
        with self._lock:
            val = self._ui_accident_pending
            self._ui_accident_pending = None
            return val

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
