import threading
from typing import Callable

class ReceiverThread:
    def __init__(self, on_message: Callable[[dict], None]):
        self.on_message = on_message
        self._running = False
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._queue = []

    def push(self, msg: dict) -> None:
        self._queue.append(msg)

    def start(self) -> None:
        self._running = True
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            if self._queue:
                msg = self._queue.pop(0)
                self.on_message(msg)