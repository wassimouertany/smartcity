# src/network/socket_manager.py
import socket
import threading
from typing import Callable, List, Tuple, Optional
from .message_protocol import encode, decode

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

    def _accept_loop(self) -> None:
        while self._running:
            try:
                conn, addr = self.server.accept()
                conn.settimeout(2.0)
            except Exception:
                continue
            t = threading.Thread(target=self._handle_conn, args=(conn, addr), daemon=True)
            t.start()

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

    def broadcast(self, kind: str, payload: dict) -> None:
        data = encode(kind, payload)
        for host, port in list(self.neighbors):
            try:
                with socket.create_connection((host, port), timeout=0.9) as c:
                    c.sendall(data)
            except Exception:
                # fail silently; neighbor may be down
                continue
